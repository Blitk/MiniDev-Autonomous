from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import main


@pytest.fixture
def agent_workspace(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "workspace_path", tmp_path)
    monkeypatch.setattr(main, "gemini_client", None)

    return tmp_path


def make_model_response(function_calls=None, text=""):
    """
    Simula uma resposta do Gemini.
    """
    function_calls = function_calls or []

    parts = []

    for call in function_calls:
        parts.append(
            main.types.Part.from_function_call(
                name=call["name"],
                args=call["args"],
            )
        )

    if text:
        parts.append(main.types.Part.from_text(text=text))

    content = main.types.Content(
        role="model",
        parts=parts,
    )

    return SimpleNamespace(
        candidates=[
            SimpleNamespace(content=content)
        ],
        function_calls=[
            SimpleNamespace(
                name=call["name"],
                args=call["args"],
            )
            for call in function_calls
        ],
        text=text,
    )


def test_execute_agent_tool_success(agent_workspace):
    result = main.execute_agent_tool(
        "tool_write_file",
        {
            "path": "example.py",
            "content": "print('MiniDev')",
        },
    )

    assert result["success"] is True
    assert (agent_workspace / "example.py").exists()


def test_execute_agent_tool_unknown_tool():
    result = main.execute_agent_tool(
        "tool_unknown",
        {},
    )

    assert result["success"] is False
    assert "error" in result


def test_execute_agent_tool_invalid_arguments():
    result = main.execute_agent_tool(
        "tool_write_file",
        [],
    )

    assert result["success"] is False


def test_agent_executes_gemini_function_call(
    agent_workspace,
    monkeypatch,
):
    responses = [
        make_model_response(
            function_calls=[
                {
                    "name": "tool_write_file",
                    "args": {
                        "path": "generated.py",
                        "content": "print('Created by MiniDev')",
                    },
                }
            ]
        ),
        make_model_response(text="Arquivo criado com sucesso."),
    ]

    fake_client = SimpleNamespace(
        models=SimpleNamespace(
            generate_content=Mock(side_effect=responses)
        )
    )

    monkeypatch.setattr(main, "gemini_client", fake_client)

    monkeypatch.setattr(
        main,
        "review_workspace",
        lambda task, agent_message, operations: main.ReviewResult(
            approved=True,
            summary="Arquivo criado corretamente.",
        ),
    )

    result = main.run_agent("Crie generated.py com uma mensagem.")

    generated_file = agent_workspace / "generated.py"

    assert generated_file.exists()
    assert generated_file.read_text(encoding="utf-8") == (
        "print('Created by MiniDev')"
    )

    assert result is not None
    fake_client.models.generate_content.assert_called()


def test_agent_respects_operation_limit(
    agent_workspace,
    monkeypatch,
):
    monkeypatch.setattr(main, "MAX_AGENT_OPERATIONS", 1)

    responses = [
        make_model_response(
            function_calls=[
                {
                    "name": "tool_write_file",
                    "args": {
                        "path": "first.py",
                        "content": "first",
                    },
                },
                {
                    "name": "tool_write_file",
                    "args": {
                        "path": "second.py",
                        "content": "second",
                    },
                },
            ]
        ),
        make_model_response(text="Execução encerrada."),
    ]

    fake_client = SimpleNamespace(
        models=SimpleNamespace(
            generate_content=Mock(side_effect=responses)
        )
    )

    monkeypatch.setattr(main, "gemini_client", fake_client)

    monkeypatch.setattr(
        main,
        "review_workspace",
        lambda task, agent_message, operations: main.ReviewResult(
            approved=True,
            summary="Revisão concluída.",
        ),
    )

    main.run_agent("Crie dois arquivos Python.")

    assert (agent_workspace / "first.py").exists()
    assert not (agent_workspace / "second.py").exists()


def test_review_workspace_uses_parsed_response(monkeypatch):
    expected = main.ReviewResult(
        approved=True,
        summary="Implementação aprovada.",
        issues=[],
        corrections=[],
    )

    fake_client = SimpleNamespace(
        models=SimpleNamespace(
            generate_content=Mock(
                return_value=SimpleNamespace(
                    parsed=expected,
                    text="",
                )
            )
        )
    )

    monkeypatch.setattr(main, "gemini_client", fake_client)

    result = main.review_workspace(
        task="Crie um arquivo Python.",
        agent_message="Arquivo criado.",
        operations=[
            {
                "action": "write_file",
                "path": "example.py",
                "success": True,
                "error": None,
            }
        ],
    )

    assert result.approved is True
    assert result.summary == "Implementação aprovada."


def test_review_workspace_handles_unparsed_response(monkeypatch):
    fake_client = SimpleNamespace(
        models=SimpleNamespace(
            generate_content=Mock(
                return_value=SimpleNamespace(
                    parsed=None,
                    text=(
                        '{"approved": false, '
                        '"summary": "Arquivo incompleto.", '
                        '"issues": ["Falta uma função."], '
                        '"corrections": ["Adicionar a função principal."]}'
                    ),
                )
            )
        )
    )

    monkeypatch.setattr(main, "gemini_client", fake_client)

    result = main.review_workspace(
        task="Crie um programa.",
        agent_message="Programa criado.",
        operations=[],
    )

    assert isinstance(result, main.ReviewResult)
    assert result.approved is False
    assert "Falta uma função." in result.issues

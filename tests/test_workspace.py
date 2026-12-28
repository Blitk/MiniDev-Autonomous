import pytest
import main
# ============================================================
# FIXTURES
# ============================================================
@pytest.fixture
def workspace(tmp_path, monkeypatch):
    """
    Cria um workspace temporário isolado para cada teste.
    """
    monkeypatch.setattr(
        main,
        "workspace_path",
        tmp_path,
    )
    return tmp_path
# ============================================================
# WORKSPACE VALIDATION
# ============================================================
def test_get_workspace_without_selection(monkeypatch):
    monkeypatch.setattr(
        main,
        "workspace_path",
        None,
    )
    with pytest.raises(main.HTTPException) as error:
        main.get_workspace()
    assert error.value.status_code == 400
def test_get_workspace_returns_selected_directory(workspace):
    result = main.get_workspace()
    assert result == workspace
def test_validate_workspace_accepts_external_directory(
    tmp_path,
):
    result = main.validate_workspace(tmp_path)
    assert result == tmp_path.resolve()
def test_validate_workspace_rejects_file(tmp_path):
    file_path = tmp_path / "file.txt"
    file_path.write_text("content")
    with pytest.raises(main.HTTPException):
        main.validate_workspace(file_path)
def test_validate_workspace_rejects_application_directory():
    with pytest.raises(main.HTTPException) as error:
        main.validate_workspace(main.BASE_DIR)
    assert error.value.status_code == 403
# ============================================================
# PATH SECURITY
# ============================================================
@pytest.mark.parametrize(
    "path",
    [
        "../outside.txt",
        "../../outside.txt",
        "folder/../outside.txt",
        "/etc/passwd",
        "C:/Windows/System32",
        "C:\\Windows\\System32",
        "D:outside.txt",
    ],
)
def test_resolve_workspace_path_rejects_unsafe_paths(
    workspace,
    path,
):
    with pytest.raises(main.HTTPException):
        main.resolve_workspace_path(path)
def test_resolve_workspace_path_accepts_relative_path(
    workspace,
):
    result = main.resolve_workspace_path(
        "src/main.py"
    )
    assert result == workspace / "src" / "main.py"
def test_resolve_workspace_path_accepts_root(workspace):
    result = main.resolve_workspace_path(".")
    assert result == workspace
def test_resolve_workspace_path_rejects_null_byte(workspace):
    with pytest.raises(main.HTTPException):
        main.resolve_workspace_path("file\x00.txt")
def test_resolve_workspace_path_rejects_symlink(
    workspace,
    tmp_path,
):
    outside_file = tmp_path.parent / "outside.txt"
    outside_file.write_text("secret")
    link = workspace / "outside-link.txt"
    try:
        link.symlink_to(outside_file)
    except (OSError, NotImplementedError):
        pytest.skip("Symlinks are unavailable in this environment.")
    with pytest.raises(main.HTTPException) as error:
        main.resolve_workspace_path("outside-link.txt")
    assert error.value.status_code == 403
# ============================================================
# FILE CREATION
# ============================================================
def test_create_directory(workspace):
    result = main.create_directory("src")
    assert (workspace / "src").is_dir()
    assert result["success"] is True
def test_create_directory_inside_existing_directory(workspace):
    main.create_directory("src")
    result = main.create_directory("src/modules")
    assert (workspace / "src" / "modules").is_dir()
    assert result["success"] is True
def test_create_existing_directory(workspace):
    main.create_directory("src")
    result = main.create_directory("src")
    assert result["success"] is True
    assert (workspace / "src").is_dir()
def test_create_directory_without_parent_fails(workspace):
    with pytest.raises(main.HTTPException):
        main.create_directory("src/modules")
def test_write_file(workspace):
    main.create_directory("src")
    result = main.write_file(
        "src/main.py",
        "print('Hello MiniDev')",
    )
    assert result["success"] is True
    assert (
        workspace / "src" / "main.py"
    ).read_text(encoding="utf-8") == "print('Hello MiniDev')"
def test_write_file_overwrites_existing_file(workspace):
    file_path = workspace / "example.txt"
    file_path.write_text("old content")
    main.write_file(
        "example.txt",
        "new content",
    )
    assert file_path.read_text() == "new content"
def test_write_file_rejects_oversized_content(
    workspace,
    monkeypatch,
):
    monkeypatch.setattr(
        main,
        "MAX_FILE_SIZE",
        10,
    )
    with pytest.raises(main.HTTPException) as error:
        main.write_file(
            "large.txt",
            "A" * 20,
        )
    assert error.value.status_code == 413
def test_write_file_rejects_workspace_root(workspace):
    with pytest.raises(main.HTTPException):
        main.write_file(".", "invalid")
# ============================================================
# FILE READING
# ============================================================
def test_read_file(workspace):
    file_path = workspace / "example.txt"
    file_path.write_text("MiniDev test")
    result = main.read_file("example.txt")
    assert result["content"] == "MiniDev test"
    assert result["path"] == "example.txt"
def test_read_file_rejects_missing_file(workspace):
    with pytest.raises(main.HTTPException):
        main.read_file("missing.txt")
def test_read_file_rejects_directory(workspace):
    (workspace / "src").mkdir()
    with pytest.raises(main.HTTPException):
        main.read_file("src")
def test_read_file_rejects_oversized_file(
    workspace,
    monkeypatch,
):
    monkeypatch.setattr(
        main,
        "MAX_FILE_SIZE",
        5,
    )
    (workspace / "large.txt").write_text(
        "A" * 10
    )
    with pytest.raises(main.HTTPException) as error:
        main.read_file("large.txt")
    assert error.value.status_code == 413
# ============================================================
# FILE DELETION
# ============================================================
def test_delete_file(workspace):
    file_path = workspace / "delete.txt"
    file_path.write_text("content")
    result = main.delete_file("delete.txt")
    assert result["success"] is True
    assert not file_path.exists()
def test_delete_file_rejects_missing_file(workspace):
    with pytest.raises(main.HTTPException):
        main.delete_file("missing.txt")
def test_delete_file_rejects_workspace_root(workspace):
    with pytest.raises(main.HTTPException):
        main.delete_file(".")
def test_delete_directory(workspace):
    directory = workspace / "src"
    directory.mkdir()
    (directory / "main.py").write_text("print('test')")
    result = main.delete_directory("src")
    assert result["success"] is True
    assert not directory.exists()
def test_delete_directory_rejects_workspace_root(workspace):
    with pytest.raises(main.HTTPException):
        main.delete_directory(".")
def test_delete_directory_rejects_symlink(
    workspace,
    tmp_path,
):
    directory = workspace / "src"
    directory.mkdir()
    outside_file = tmp_path.parent / "outside.txt"
    outside_file.write_text("secret")
    link = directory / "outside-link.txt"
    try:
        link.symlink_to(outside_file)
    except (OSError, NotImplementedError):
        pytest.skip("Symlinks are unavailable in this environment.")
    with pytest.raises(main.HTTPException):
        main.delete_directory("src")
def test_delete_directory_rejects_excessive_scan(
    workspace,
    monkeypatch,
):
    directory = workspace / "src"
    directory.mkdir()
    for index in range(3):
        (directory / f"{index}.txt").write_text("content")
    monkeypatch.setattr(
        main,
        "MAX_DIRECTORY_SCAN",
        2,
    )
    with pytest.raises(main.HTTPException):
        main.delete_directory("src")
# ============================================================
# FILE RENAMING
# ============================================================
def test_rename_file(workspace):
    source = workspace / "old.txt"
    source.write_text("content")
    result = main.rename_file(
        "old.txt",
        "new.txt",
    )
    assert result["success"] is True
    assert not source.exists()
    assert (workspace / "new.txt").exists()
def test_rename_directory(workspace):
    source = workspace / "old"
    source.mkdir()
    (source / "file.txt").write_text("content")
    result = main.rename_file(
        "old",
        "new",
    )
    assert result["success"] is True
    assert not source.exists()
    assert (workspace / "new" / "file.txt").exists()
def test_rename_rejects_existing_destination(workspace):
    (workspace / "old.txt").write_text("old")
    (workspace / "new.txt").write_text("new")
    with pytest.raises(main.HTTPException) as error:
        main.rename_file(
            "old.txt",
            "new.txt",
        )
    assert error.value.status_code == 409
def test_rename_rejects_workspace_root(workspace):
    with pytest.raises(main.HTTPException):
        main.rename_file(".", "new")
# ============================================================
# DIRECTORY LISTING
# ============================================================
def test_list_files(workspace):
    (workspace / "file.txt").write_text("content")
    (workspace / "src").mkdir()
    result = main.list_files(".")
    names = {
        item["name"]
        for item in result["items"]
    }
    assert "file.txt" in names
    assert "src" in names
def test_list_files_returns_correct_types(workspace):
    (workspace / "file.txt").write_text("content")
    (workspace / "src").mkdir()
    result = main.list_files(".")
    items = {
        item["name"]: item["type"]
        for item in result["items"]
    }
    assert items["file.txt"] == "file"
    assert items["src"] == "directory"
def test_list_files_respects_limit(
    workspace,
    monkeypatch,
):
    monkeypatch.setattr(
        main,
        "MAX_DIRECTORY_ITEMS",
        3,
    )
    for index in range(5):
        (workspace / f"file{index}.txt").write_text("x")
    result = main.list_files(".")
    assert len(result["items"]) == 3
    assert result["truncated"] is True
# ============================================================
# WORKSPACE SNAPSHOT
# ============================================================
def test_collect_workspace_snapshot(workspace):
    (workspace / "main.py").write_text(
        "print('Hello')"
    )
    result = main.collect_workspace_snapshot()
    assert result["file_count"] == 1
    assert "main.py" in result["files"][0]
def test_collect_snapshot_respects_file_limit(
    workspace,
    monkeypatch,
):
    monkeypatch.setattr(
        main,
        "MAX_REVIEW_FILES",
        2,
    )
    for index in range(5):
        (workspace / f"file{index}.py").write_text(
            f"print({index})"
        )
    result = main.collect_workspace_snapshot()
    assert result["file_count"] == 2
    assert result["truncated"] is True
def test_collect_snapshot_respects_context_limit(
    workspace,
    monkeypatch,
):
    monkeypatch.setattr(
        main,
        "MAX_REVIEW_CONTEXT",
        30,
    )
    (workspace / "large.py").write_text(
        "A" * 100
    )
    result = main.collect_workspace_snapshot()
    assert result["truncated"] is True
    assert len("\n".join(result["files"])) <= 30
# ============================================================
# AGENT TOOLS
# ============================================================
def test_execute_agent_tool_success(workspace):
    result = main.execute_agent_tool(
        "tool_write_file",
        {
            "path": "hello.txt",
            "content": "Hello",
        },
    )
    assert result["success"] is True
    assert (workspace / "hello.txt").exists()
def test_execute_agent_tool_rejects_unknown_tool(workspace):
    result = main.execute_agent_tool(
        "unknown_tool",
        {},
    )
    assert result["success"] is False
def test_execute_agent_tool_captures_path_error(workspace):
    result = main.execute_agent_tool(
        "tool_read_file",
        {
            "path": "../outside.txt",
        },
    )
    assert result["success"] is False
    assert "error" in result
# ============================================================
# MANUAL OPERATION LOCK
# ============================================================
def test_manual_operation_acquires_lock(workspace):
    result = main.run_manual_workspace_operation(
        main.create_directory,
        "src",
    )
    assert result["success"] is True
    assert not main.AGENT_LOCK.locked()
def test_manual_operation_rejects_busy_agent(workspace):
    acquired = main.AGENT_LOCK.acquire(blocking=False)
    assert acquired is True
    try:
        with pytest.raises(main.HTTPException) as error:
            main.run_manual_workspace_operation(
                main.create_directory,
                "src",
            )
        assert error.value.status_code == 409
    finally:
        main.AGENT_LOCK.release()

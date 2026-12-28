
import os
from pathlib import Path

import tkinter as tk
from tkinter import filedialog

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

app = FastAPI(
    title="MiniDev Autonomous",
    description="Autonomous AI development assistant",
    version="0.1.0",
)

# Workspace autorizado durante a execução do servidor.
workspace_path: Path | None = None


# --------------------------------------------------
# SECURITY
# --------------------------------------------------

def ensure_local_request(request: Request) -> None:
    """
    Permite requisições somente da própria máquina.
    O servidor também deverá ser iniciado em 127.0.0.1.
    """

    if request.client is None:
        raise HTTPException(
            status_code=403,
            detail="Request origin could not be verified.",
        )

    allowed_hosts = {"127.0.0.1", "::1", "localhost"}

    if request.client.host not in allowed_hosts:
        raise HTTPException(
            status_code=403,
            detail="MiniDev only accepts local connections.",
        )


def validate_workspace(path: Path) -> Path:
    """
    Valida a pasta selecionada e impede que o workspace
    inclua ou esteja dentro da pasta da aplicação.
    """

    try:
        resolved_path = path.resolve(strict=True)
    except (OSError, RuntimeError):
        raise HTTPException(
            status_code=400,
            detail="Invalid workspace directory.",
        )

    if not resolved_path.is_dir():
        raise HTTPException(
            status_code=400,
            detail="The selected path is not a directory.",
        )

    # Não permite selecionar a pasta do MiniDev,
    # uma subpasta dela ou uma pasta que a contenha.
    if (
        resolved_path == BASE_DIR
        or BASE_DIR in resolved_path.parents
        or resolved_path in BASE_DIR.parents
    ):
        raise HTTPException(
            status_code=403,
            detail="The MiniDev application directory cannot be used as a workspace.",
        )

    return resolved_path


# --------------------------------------------------
# API
# --------------------------------------------------

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    ensure_local_request(request)

    return """
    <html>
        <head>
            <title>MiniDev Autonomous</title>
        </head>
        <body>
            <h1>MiniDev Autonomous</h1>
            <p>Backend is running.</p>
            <p>API documentation: <a href="/docs">/docs</a></p>
        </body>
    </html>
    """


@app.get("/api/status")
async def get_status(request: Request):
    ensure_local_request(request)

    return {
        "application": "MiniDev Autonomous",
        "status": "running",
        "gemini_configured": bool(GEMINI_API_KEY),
        "workspace_selected": workspace_path is not None,
        "workspace": str(workspace_path) if workspace_path else None,
    }


@app.post("/api/workspace/select")
def select_workspace(request: Request):
    ensure_local_request(request)

    global workspace_path

    # Abre a janela nativa de seleção de diretório.
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)

    try:
        selected_directory = filedialog.askdirectory(
            parent=root,
            title="Select MiniDev workspace",
            mustexist=True,
        )
    finally:
        root.destroy()

    if not selected_directory:
        raise HTTPException(
            status_code=400,
            detail="Workspace selection cancelled.",
        )

    workspace_path = validate_workspace(Path(selected_directory))

    return {
        "success": True,
        "workspace": str(workspace_path),
        "message": "Workspace selected successfully.",
    }

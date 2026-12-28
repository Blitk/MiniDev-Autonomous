import shutil

from pydantic import BaseModel, Field
from pathlib import PureWindowsPath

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
# FILE SYSTEM CONFIGURATION
# --------------------------------------------------

MAX_FILE_SIZE = 1_000_000  # 1 MB


class PathRequest(BaseModel):
    path: str = "."


class WriteFileRequest(BaseModel):
    path: str = Field(min_length=1, max_length=500)
    content: str


class RenameRequest(BaseModel):
    source: str = Field(min_length=1, max_length=500)
    destination: str = Field(min_length=1, max_length=500)


def get_workspace() -> Path:
    """
    Returns the selected workspace.
    """

    if workspace_path is None:
        raise HTTPException(
            status_code=400,
            detail="No workspace selected.",
        )

    return workspace_path



def resolve_workspace_path(relative_path: str) -> Path:
    """
    Resolves a relative path and guarantees that it
    stays inside the authorized workspace.
    """

    root = get_workspace()

    if not relative_path or "\x00" in relative_path:
        raise HTTPException(
            status_code=400,
            detail="Invalid path.",
        )

    # Reject absolute, drive-specific and UNC paths.
    windows_path = PureWindowsPath(relative_path)

    if (
        Path(relative_path).is_absolute()
        or windows_path.is_absolute()
        or windows_path.drive
        or ":" in relative_path
    ):
        raise HTTPException(
            status_code=403,
            detail="Absolute or drive-specific paths are not allowed.",
        )

    # Normalize Windows and Unix separators.
    normalized = relative_path.replace("\\", "/")

    # Reject path traversal.
    if ".." in normalized.split("/"):
        raise HTTPException(
            status_code=403,
            detail="Path traversal is not allowed.",
        )

    try:
        target = (root / relative_path).resolve(strict=False)

        # Ensure the resolved path remains inside workspace.
        target.relative_to(root)

    except (ValueError, OSError, RuntimeError):
        raise HTTPException(
            status_code=403,
            detail="Access outside the workspace is not allowed.",
        )

    return target


def validate_file_size(content: str) -> None:
    """
    Prevents excessively large file operations.
    """

    if len(content.encode("utf-8")) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File exceeds the 1 MB size limit.",
        )


def ensure_not_workspace_root(target: Path) -> None:
    """
    Prevents destructive operations on the workspace root.
    """

    if target == get_workspace():
        raise HTTPException(
            status_code=403,
            detail="The workspace root cannot be deleted or renamed.",
        )


# --------------------------------------------------
# FILE SYSTEM TOOLS
# --------------------------------------------------

def list_files(path: str = ".") -> list[dict]:
    """
    Lists immediate children of a directory.
    Symbolic links are intentionally excluded.
    """

    directory = resolve_workspace_path(path)

    if not directory.is_dir():
        raise HTTPException(
            status_code=400,
            detail="The specified path is not a directory.",
        )

    results = []

    try:
        for item in sorted(directory.iterdir(), key=lambda p: p.name.lower()):

            # Do not follow symbolic links.
            if item.is_symlink():
                continue

            results.append({
                "name": item.name,
                "path": item.relative_to(get_workspace()).as_posix(),
                "type": "directory" if item.is_dir() else "file",
                "size": item.stat().st_size if item.is_file() else None,
            })

    except OSError:
        raise HTTPException(
            status_code=400,
            detail="Unable to list directory.",
        )

    return results


def read_file(path: str) -> str:
    """
    Reads a UTF-8 text file.
    """

    target = resolve_workspace_path(path)

    if not target.is_file():
        raise HTTPException(
            status_code=404,
            detail="File not found.",
        )

    if target.stat().st_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File exceeds the 1 MB read limit.",
        )

    try:
        return target.read_text(encoding="utf-8")

    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="Only UTF-8 text files are supported.",
        )

    except OSError:
        raise HTTPException(
            status_code=400,
            detail="Unable to read file.",
        )


def write_file(path: str, content: str) -> None:
    """
    Creates or overwrites a UTF-8 text file.
    """

    target = resolve_workspace_path(path)

    validate_file_size(content)

    if target.exists() and target.is_dir():
        raise HTTPException(
            status_code=400,
            detail="The target is a directory.",
        )

    if not target.parent.is_dir():
        raise HTTPException(
            status_code=400,
            detail="Parent directory does not exist.",
        )

    try:
        target.write_text(content, encoding="utf-8")

    except OSError:
        raise HTTPException(
            status_code=400,
            detail="Unable to write file.",
        )


def delete_file(path: str) -> None:
    """
    Deletes a file without allowing directory deletion.
    """

    target = resolve_workspace_path(path)

    ensure_not_workspace_root(target)

    if not target.is_file():
        raise HTTPException(
            status_code=404,
            detail="File not found.",
        )

    try:
        target.unlink()

    except OSError:
        raise HTTPException(
            status_code=400,
            detail="Unable to delete file.",
        )


def delete_directory(path: str) -> None:
    """
    Deletes a directory and its contents.
    """

    target = resolve_workspace_path(path)

    ensure_not_workspace_root(target)

    if not target.is_dir():
        raise HTTPException(
            status_code=404,
            detail="Directory not found.",
        )

    try:
        shutil.rmtree(target)

    except OSError:
        raise HTTPException(
            status_code=400,
            detail="Unable to delete directory.",
        )


def create_directory(path: str) -> None:
    """
    Creates a directory and its missing parent directories.
    """

    target = resolve_workspace_path(path)

    if target.exists():
        raise HTTPException(
            status_code=409,
            detail="Path already exists.",
        )

    try:
        target.mkdir(parents=True, exist_ok=False)

    except OSError:
        raise HTTPException(
            status_code=400,
            detail="Unable to create directory.",
        )


def rename_file(source: str, destination: str) -> None:
    """
    Renames or moves a file/directory inside the workspace.
    """

    original = resolve_workspace_path(source)
    target = resolve_workspace_path(destination)

    ensure_not_workspace_root(original)
    ensure_not_workspace_root(target)

    if not original.exists():
        raise HTTPException(
            status_code=404,
            detail="Source path not found.",
        )

    if target.exists():
        raise HTTPException(
            status_code=409,
            detail="Destination already exists.",
        )

    if not target.parent.is_dir():
        raise HTTPException(
            status_code=400,
            detail="Destination directory does not exist.",
        )

    # Prevent moving a directory into itself.
    if original.is_dir() and original in target.parents:
        raise HTTPException(
            status_code=400,
            detail="A directory cannot be moved into itself.",
        )

    try:
        original.rename(target)

    except OSError:
        raise HTTPException(
            status_code=400,
            detail="Unable to rename path.",
        )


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


# --------------------------------------------------
# FILE SYSTEM API
# --------------------------------------------------

@app.post("/api/files/list")
def api_list_files(data: PathRequest, request: Request):
    ensure_local_request(request)

    return {
        "files": list_files(data.path)
    }


@app.post("/api/files/read")
def api_read_file(data: PathRequest, request: Request):
    ensure_local_request(request)

    return {
        "path": data.path,
        "content": read_file(data.path)
    }


@app.post("/api/files/write")
def api_write_file(data: WriteFileRequest, request: Request):
    ensure_local_request(request)

    write_file(data.path, data.content)

    return {
        "success": True,
        "message": "File written successfully.",
        "path": data.path
    }


@app.post("/api/files/delete")
def api_delete_file(data: PathRequest, request: Request):
    ensure_local_request(request)

    delete_file(data.path)

    return {
        "success": True,
        "message": "File deleted successfully.",
        "path": data.path
    }


@app.post("/api/files/delete-directory")
def api_delete_directory(data: PathRequest, request: Request):
    ensure_local_request(request)

    delete_directory(data.path)

    return {
        "success": True,
        "message": "Directory deleted successfully.",
        "path": data.path
    }


@app.post("/api/files/create-directory")
def api_create_directory(data: PathRequest, request: Request):
    ensure_local_request(request)

    create_directory(data.path)

    return {
        "success": True,
        "message": "Directory created successfully.",
        "path": data.path
    }


@app.post("/api/files/rename")
def api_rename_file(data: RenameRequest, request: Request):
    ensure_local_request(request)

    rename_file(data.source, data.destination)

    return {
        "success": True,
        "message": "Path renamed successfully.",
        "source": data.source,
        "destination": data.destination
    }

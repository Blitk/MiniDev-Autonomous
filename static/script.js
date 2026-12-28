"use strict";

// ============================================================
// ELEMENTS
// ============================================================

const elements = {
    statusIndicator: document.getElementById("statusIndicator"),
    systemStatus: document.getElementById("systemStatus"),

    selectWorkspaceBtn: document.getElementById("selectWorkspaceBtn"),
    workspaceName: document.getElementById("workspaceName"),
    workspacePath: document.getElementById("workspacePath"),

    taskInput: document.getElementById("taskInput"),
    taskCounter: document.getElementById("taskCounter"),
    runAgentBtn: document.getElementById("runAgentBtn"),
    runButtonText: document.getElementById("runButtonText"),

    activityStatus: document.getElementById("activityStatus"),
    emptyActivity: document.getElementById("emptyActivity"),
    activityContent: document.getElementById("activityContent"),
    executionSummary: document.getElementById("executionSummary"),
    operationList: document.getElementById("operationList"),

    reviewBox: document.getElementById("reviewBox"),
    reviewStatus: document.getElementById("reviewStatus"),
    reviewSummary: document.getElementById("reviewSummary"),
    reviewIssues: document.getElementById("reviewIssues"),

    resultBox: document.getElementById("resultBox"),
    agentMessage: document.getElementById("agentMessage"),

    refreshFilesBtn: document.getElementById("refreshFilesBtn"),
    breadcrumb: document.getElementById("breadcrumb"),
    fileList: document.getElementById("fileList"),

    filePreview: document.getElementById("filePreview"),
    previewFilename: document.getElementById("previewFilename"),
    previewContent: document.getElementById("previewContent"),
    closePreviewBtn: document.getElementById("closePreviewBtn"),

    toast: document.getElementById("toast"),
};


// ============================================================
// STATE
// ============================================================

const state = {
    workspace: null,
    currentPath: ".",
    agentRunning: false,
    toastTimeout: null,
};


// ============================================================
// API
// ============================================================

async function apiRequest(endpoint, options = {}) {
    const response = await fetch(endpoint, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...options.headers,
        },
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
        throw new Error(
            data.detail || `Erro HTTP ${response.status}.`
        );
    }

    return data;
}


async function post(endpoint, body = {}) {
    return apiRequest(endpoint, {
        method: "POST",
        body: JSON.stringify(body),
    });
}


// ============================================================
// NOTIFICATIONS
// ============================================================

function showToast(message) {
    elements.toast.textContent = message;
    elements.toast.classList.add("visible");

    clearTimeout(state.toastTimeout);

    state.toastTimeout = setTimeout(() => {
        elements.toast.classList.remove("visible");
    }, 3000);
}


// ============================================================
// SYSTEM STATUS
// ============================================================

async function loadStatus() {
    try {
        const data = await apiRequest("/api/status");

        elements.statusIndicator.className = "status-indicator online";
        elements.systemStatus.textContent = "Sistema online";

        state.workspace = data.workspace;

        if (data.workspace_selected && data.workspace) {
            updateWorkspace(data.workspace);
        } else {
            updateWorkspace(null);
        }

        elements.runAgentBtn.disabled = (
            !data.workspace_selected ||
            !data.gemini_configured ||
            state.agentRunning
        );

    } catch (error) {
        elements.statusIndicator.className = "status-indicator offline";
        elements.systemStatus.textContent = "Sistema offline";

        elements.runAgentBtn.disabled = true;

        console.error("Falha ao consultar status:", error);
    }
}


function updateWorkspace(path) {
    state.workspace = path;

    if (!path) {
        elements.workspaceName.textContent =
            "Nenhum workspace selecionado";

        elements.workspacePath.textContent =
            "Escolha uma pasta para começar.";

        elements.refreshFilesBtn.disabled = true;
        elements.runAgentBtn.disabled = true;

        return;
    }

    const parts = path.replace(/\\/g, "/").split("/");
    const name = parts.filter(Boolean).pop() || path;

    elements.workspaceName.textContent = name;
    elements.workspacePath.textContent = path;

    elements.refreshFilesBtn.disabled = false;

    if (!state.agentRunning) {
        elements.runAgentBtn.disabled = false;
    }
}


// ============================================================
// WORKSPACE SELECTION
// ============================================================

async function selectWorkspace() {
    elements.selectWorkspaceBtn.disabled = true;

    try {
        const data = await apiRequest("/api/workspace/select", {
            method: "POST",
        });

        if (!data.success) {
            showToast(data.message || "Seleção cancelada.");
            return;
        }

        state.currentPath = ".";
        closeFilePreview();

        updateWorkspace(data.workspace);

        await loadFiles();

        showToast("Workspace selecionado com sucesso.");

    } catch (error) {
        showToast(error.message);

    } finally {
        elements.selectWorkspaceBtn.disabled = false;
        await loadStatus();
    }
}


// ============================================================
// FILE EXPLORER
// ============================================================

function renderBreadcrumb() {
    elements.breadcrumb.replaceChildren();

    const rootButton = document.createElement("button");
    rootButton.textContent = "workspace";

    rootButton.addEventListener("click", () => {
        navigateTo(".");
    });

    elements.breadcrumb.appendChild(rootButton);

    if (state.currentPath === ".") {
        return;
    }

    const parts = state.currentPath.split("/");
    let accumulatedPath = "";

    for (const part of parts) {
        if (!part) {
            continue;
        }

        const separator = document.createElement("span");
        separator.textContent = "/";
        separator.setAttribute("aria-hidden", "true");

        elements.breadcrumb.appendChild(separator);

        accumulatedPath = accumulatedPath
            ? `${accumulatedPath}/${part}`
            : part;

        const button = document.createElement("button");
        button.textContent = part;

        const targetPath = accumulatedPath;

        button.addEventListener("click", () => {
            navigateTo(targetPath);
        });

        elements.breadcrumb.appendChild(button);
    }
}


async function loadFiles() {
    if (!state.workspace) {
        return;
    }

    elements.fileList.replaceChildren();

    const loading = document.createElement("div");
    loading.className = "empty-state compact";
    loading.textContent = "Carregando arquivos...";

    elements.fileList.appendChild(loading);

    try {
        const data = await post("/api/files/list", {
            path: state.currentPath,
        });

        renderBreadcrumb();
        renderFiles(data.items || []);

    } catch (error) {
        elements.fileList.replaceChildren();

        const message = document.createElement("div");
        message.className = "empty-state compact";
        message.textContent = error.message;

        elements.fileList.appendChild(message);
    }
}


function renderFiles(items) {
    elements.fileList.replaceChildren();

    if (items.length === 0) {
        const empty = document.createElement("div");
        empty.className = "empty-state compact";
        empty.textContent = "Esta pasta está vazia.";

        elements.fileList.appendChild(empty);
        return;
    }

    const sortedItems = [...items].sort((a, b) => {
        if (a.type !== b.type) {
            return a.type === "directory" ? -1 : 1;
        }

        return a.name.localeCompare(b.name);
    });

    for (const item of sortedItems) {
        const button = document.createElement("button");
        button.className = "file-item";

        const icon = document.createElement("span");
        icon.className = "file-item-icon";
        icon.textContent = item.type === "directory" ? "▰" : "▤";

        const name = document.createElement("span");
        name.className = "file-item-name";
        name.textContent = item.name;

        const type = document.createElement("span");
        type.className = "file-item-type";
        type.textContent = item.type === "directory"
            ? "Pasta"
            : formatFileSize(item.size);

        button.append(icon, name, type);

        button.addEventListener("click", () => {
            if (item.type === "directory") {
                navigateTo(item.path);
            } else {
                openFile(item.path);
            }
        });

        elements.fileList.appendChild(button);
    }
}


function formatFileSize(size) {
    if (size === null || size === undefined) {
        return "Arquivo";
    }

    if (size < 1024) {
        return `${size} B`;
    }

    if (size < 1024 * 1024) {
        return `${(size / 1024).toFixed(1)} KB`;
    }

    return `${(size / (1024 * 1024)).toFixed(1)} MB`;
}


async function navigateTo(path) {
    state.currentPath = path;
    closeFilePreview();

    await loadFiles();
}


async function openFile(path) {
    try {
        const data = await post("/api/files/read", {
            path,
        });

        elements.previewFilename.textContent = path;
        elements.previewContent.textContent = data.content;

        elements.filePreview.classList.remove("hidden");

        elements.filePreview.scrollIntoView({
            behavior: "smooth",
            block: "nearest",
        });

    } catch (error) {
        showToast(error.message);
    }
}


function closeFilePreview() {
    elements.filePreview.classList.add("hidden");
    elements.previewFilename.textContent = "";
    elements.previewContent.textContent = "";
}


// ============================================================
// AGENT INTERFACE
// ============================================================

function updateTaskCounter() {
    const length = elements.taskInput.value.length;

    elements.taskCounter.textContent = `${length} / 5000`;

    if (!state.agentRunning) {
        elements.runAgentBtn.disabled = (
            !state.workspace ||
            length < 5
        );
    }
}


function setAgentRunning(running) {
    state.agentRunning = running;

    elements.runAgentBtn.disabled = (
        running ||
        !state.workspace ||
        elements.taskInput.value.trim().length < 5
    );

    elements.runButtonText.textContent = running
        ? "Executando..."
        : "Executar tarefa";

    elements.activityStatus.textContent = running
        ? "Em execução"
        : "Finalizado";

    elements.selectWorkspaceBtn.disabled = running;

    elements.refreshFilesBtn.disabled = (
        running || !state.workspace
    );
}


function resetActivity() {
    elements.emptyActivity.classList.add("hidden");
    elements.activityContent.classList.remove("hidden");

    elements.executionSummary.textContent = "";
    elements.operationList.replaceChildren();

    elements.reviewBox.classList.add("hidden");
    elements.resultBox.classList.add("hidden");

    elements.reviewIssues.replaceChildren();
}

async function loadAgentProgress() {
    try {
        const data = await apiRequest("/api/agent/progress");

        if (!data.running) {
            return;
        }

        elements.emptyActivity.classList.add("hidden");
        elements.activityContent.classList.remove("hidden");

        elements.activityStatus.textContent = "Em execução";

        elements.executionSummary.textContent = [
            data.stage || "Trabalhando",
            `Turnos: ${data.turns ?? 0}`,
            `Operações: ${data.operations_count ?? 0}`,
        ].join(" · ");

        renderOperations(data.operations || []);

        if (data.review) {
            renderReview(data.review);
        }

    } catch (error) {
        console.error("Falha ao consultar progresso:", error);
    }
}

async function runAgent() {
    const task = elements.taskInput.value.trim();

    if (task.length < 5) {
        showToast("Descreva uma tarefa com pelo menos 5 caracteres.");
        return;
    }

    if (!state.workspace) {
        showToast("Selecione um workspace primeiro.");
        return;
    }

    resetActivity();
    setAgentRunning(true);

    elements.activityStatus.textContent = "Iniciando";
    elements.executionSummary.textContent =
        "Preparando o agente...";

    await loadAgentProgress();

    const progressInterval = setInterval(
        loadAgentProgress,
        1000
    );

    try {
        const data = await post("/api/agent/run", {
            task,
        });

        renderAgentResult(data);

        if (data.success) {
            showToast("Tarefa concluída e aprovada na revisão.");
        } else {
            showToast("A tarefa terminou com pendências.");
        }

    } catch (error) {
        elements.executionSummary.textContent = error.message;
        elements.activityStatus.textContent = "Erro";

        showToast(error.message);

    } finally {
        clearInterval(progressInterval);

        setAgentRunning(false);

        await loadFiles();
        await loadStatus();
    }
}


// ============================================================
// AGENT RESULT
// ============================================================

function renderAgentResult(data) {
    const statusLabels = {
        completed: "Concluído",
        limit_reached: "Limite atingido",
        error: "Erro",
        needs_attention: "Requer atenção",
    };

    elements.activityStatus.textContent =
        statusLabels[data.status] || "Finalizado";

    elements.executionSummary.textContent = [
        `Status: ${statusLabels[data.status] || data.status}`,
        `Turnos: ${data.turns ?? 0}`,
        `Operações: ${data.operations_count ?? 0}`,
    ].join(" · ");

    renderOperations(data.operations || []);
    renderReview(data.review);

    if (data.message || data.error) {
        elements.resultBox.classList.remove("hidden");

        elements.agentMessage.textContent = [
            data.message || "",
            data.error ? `\nErro: ${data.error}` : "",
        ].join("");
    }
}


function renderOperations(operations) {
    elements.operationList.replaceChildren();

    if (operations.length === 0) {
        const empty = document.createElement("p");
        empty.className = "helper-text";
        empty.textContent = "Nenhuma operação registrada.";

        elements.operationList.appendChild(empty);
        return;
    }

    for (const operation of operations) {
        const item = document.createElement("div");
        item.className = "operation-item";

        const icon = document.createElement("span");
        icon.className = operation.success
            ? "operation-icon"
            : "operation-icon failed";

        icon.textContent = operation.success ? "✓" : "✕";

        const details = document.createElement("div");
        details.className = "operation-details";

        const action = document.createElement("strong");
        action.textContent = getOperationLabel(operation.action);

        const path = document.createElement("span");
        path.textContent = operation.path || "Workspace";

        details.append(action, path);

        if (operation.error) {
            const error = document.createElement("span");
            error.textContent = operation.error;
            details.appendChild(error);
        }

        item.append(icon, details);
        elements.operationList.appendChild(item);
    }
}


function getOperationLabel(action) {
    const labels = {
        tool_list_files: "Listou diretório",
        tool_read_file: "Leu arquivo",
        tool_write_file: "Escreveu arquivo",
        tool_create_directory: "Criou diretório",
        tool_delete_file: "Excluiu arquivo",
        tool_delete_directory: "Excluiu diretório",
        tool_rename_file: "Renomeou item",
    };

    return labels[action] || action;
}


function renderReview(review) {
    if (!review) {
        return;
    }

    elements.reviewBox.classList.remove("hidden");

    elements.reviewStatus.textContent = review.approved
        ? "Aprovado"
        : "Não aprovado";

    elements.reviewStatus.style.color = review.approved
        ? "var(--green)"
        : "var(--yellow)";

    elements.reviewSummary.textContent = review.summary || "";

    elements.reviewIssues.replaceChildren();

    const issues = review.issues || [];

    for (const issue of issues) {
        const item = document.createElement("li");
        item.textContent = issue;

        elements.reviewIssues.appendChild(item);
    }
}


// ============================================================
// EVENT LISTENERS
// ============================================================

elements.selectWorkspaceBtn.addEventListener(
    "click",
    selectWorkspace
);

elements.refreshFilesBtn.addEventListener(
    "click",
    loadFiles
);

elements.runAgentBtn.addEventListener(
    "click",
    runAgent
);

elements.taskInput.addEventListener(
    "input",
    updateTaskCounter
);

elements.closePreviewBtn.addEventListener(
    "click",
    closeFilePreview
);


// ============================================================
// INITIALIZATION
// ============================================================

async function initialize() {
    updateTaskCounter();

    await loadStatus();

    if (state.workspace) {
        await loadFiles();
    }
}

initialize();

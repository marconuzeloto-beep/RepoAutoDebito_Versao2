window.AppState = {
    selectedFile: null,
    jobId: null,
    progressTimer: null,
};

async function checkHealth() {
    const statusEl = document.getElementById("status-value");
    try {
        const response = await fetch("/api/health");
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        const data = await response.json();
        if (data.status === "ok") {
            statusEl.textContent = "ONLINE";
            statusEl.className = "status-value status-ok";
        } else {
            statusEl.textContent = "INDISPONÍVEL";
            statusEl.className = "status-value status-error";
        }
    } catch (err) {
        statusEl.textContent = "ERRO DE CONEXÃO";
        statusEl.className = "status-value status-error";
        console.error("Falha ao consultar /api/health:", err);
    }
}

function setupExcelUpload() {
    const input = document.getElementById("excel-input");
    const selectedFileEl = document.getElementById("selected-file");
    const validateBtn = document.getElementById("validate-btn");
    const resultBox = document.getElementById("validation-result");
    const summaryList = document.getElementById("validation-summary");
    const missingBox = document.getElementById("missing-columns-box");
    const missingList = document.getElementById("missing-columns-list");
    const warningsBox = document.getElementById("warnings-box");
    const warningsList = document.getElementById("warnings-list");
    const errorBox = document.getElementById("error-box");
    const startAnalysisBtn = document.getElementById("start-analysis-btn");

    if (!input) return;

    input.addEventListener("change", () => {
        window.AppState.selectedFile = input.files && input.files[0] ? input.files[0] : null;
        selectedFileEl.textContent = window.AppState.selectedFile
            ? `Arquivo selecionado: ${window.AppState.selectedFile.name}`
            : "Nenhum arquivo selecionado.";
        validateBtn.disabled = !window.AppState.selectedFile;
        resultBox.hidden = true;
    });

    validateBtn.addEventListener("click", async () => {
        const selectedFile = window.AppState.selectedFile;
        if (!selectedFile) return;

        validateBtn.disabled = true;
        validateBtn.textContent = "Validando...";
        resultBox.hidden = true;
        errorBox.hidden = true;
        missingBox.hidden = true;
        warningsBox.hidden = true;
        startAnalysisBtn.hidden = true;

        const formData = new FormData();
        formData.append("file", selectedFile);

        try {
            const response = await fetch("/api/excel/validate", {
                method: "POST",
                body: formData,
            });
            const data = await response.json();

            if (!response.ok) {
                errorBox.textContent = data.detail || "Falha ao validar o arquivo.";
                errorBox.hidden = false;
                resultBox.hidden = false;
                return;
            }

            renderValidationResult(data);
        } catch (err) {
            errorBox.textContent = "Erro de comunicação com o servidor.";
            errorBox.hidden = false;
            resultBox.hidden = false;
            console.error("Falha ao validar Excel:", err);
        } finally {
            validateBtn.disabled = false;
            validateBtn.textContent = "Validar arquivo";
        }
    });

    function renderValidationResult(data) {
        summaryList.innerHTML = "";

        const items = [
            `Arquivo: ${data.filename}`,
            `Registros encontrados: ${data.total_records}`,
            `Status: ${data.is_valid ? "Válido" : "Inválido"}`,
        ];
        for (const item of items) {
            const li = document.createElement("li");
            li.textContent = item;
            summaryList.appendChild(li);
        }

        const foundColumns = data.columns.filter((c) => c.found);
        const foundLi = document.createElement("li");
        foundLi.textContent = `Colunas encontradas: ${foundColumns
            .map((c) => c.label)
            .join(", ") || "nenhuma"}`;
        summaryList.appendChild(foundLi);

        if (data.missing_required_columns && data.missing_required_columns.length > 0) {
            missingList.innerHTML = "";
            for (const col of data.missing_required_columns) {
                const li = document.createElement("li");
                li.textContent = col;
                missingList.appendChild(li);
            }
            missingBox.hidden = false;
        }

        if (data.warnings && data.warnings.length > 0) {
            warningsList.innerHTML = "";
            for (const warning of data.warnings) {
                const li = document.createElement("li");
                li.textContent = warning;
                warningsList.appendChild(li);
            }
            warningsBox.hidden = false;
        }

        startAnalysisBtn.hidden = !data.is_valid;
        resultBox.hidden = false;
    }
}

function setupAnalysisFlow() {
    const startAnalysisBtn = document.getElementById("start-analysis-btn");
    const progressSection = document.getElementById("progress-section");
    const resultsSection = document.getElementById("results-section");
    const cancelBtn = document.getElementById("cancel-analysis-btn");
    const statusMsg = document.getElementById("progress-status-msg");

    if (!startAnalysisBtn) return;

    startAnalysisBtn.addEventListener("click", async () => {
        const selectedFile = window.AppState.selectedFile;
        if (!selectedFile) return;

        resultsSection.hidden = true;
        progressSection.hidden = false;
        statusMsg.textContent = "";
        startAnalysisBtn.disabled = true;

        const formData = new FormData();
        formData.append("file", selectedFile);

        try {
            const response = await fetch("/api/analysis/start", {
                method: "POST",
                body: formData,
            });
            const data = await response.json();

            if (!response.ok) {
                statusMsg.textContent = data.detail || "Falha ao iniciar a análise.";
                return;
            }

            window.AppState.jobId = data.job_id;
            pollProgress(data.job_id);
        } catch (err) {
            statusMsg.textContent = "Erro de comunicação com o servidor.";
            console.error("Falha ao iniciar análise:", err);
        } finally {
            startAnalysisBtn.disabled = false;
        }
    });

    cancelBtn.addEventListener("click", async () => {
        if (!window.AppState.jobId) return;
        cancelBtn.disabled = true;
        try {
            await fetch(`/api/analysis/${window.AppState.jobId}/cancel`, { method: "POST" });
        } catch (err) {
            console.error("Falha ao cancelar análise:", err);
        }
    });

    function pollProgress(jobId) {
        if (window.AppState.progressTimer) {
            clearInterval(window.AppState.progressTimer);
        }
        cancelBtn.disabled = false;
        cancelBtn.hidden = false;

        window.AppState.progressTimer = setInterval(async () => {
            try {
                const response = await fetch(`/api/analysis/${jobId}/progress`);
                const data = await response.json();
                renderProgress(data);

                if (["completed", "cancelled", "error"].includes(data.status)) {
                    clearInterval(window.AppState.progressTimer);
                    window.AppState.progressTimer = null;
                    cancelBtn.hidden = true;
                    onAnalysisFinished(jobId, data);
                }
            } catch (err) {
                console.error("Falha ao consultar progresso:", err);
            }
        }, 500);
    }

    function renderProgress(data) {
        document.getElementById("stat-total-records").textContent = data.total_records;
        document.getElementById("stat-total-pairs").textContent = data.total_candidate_pairs;
        document.getElementById("stat-processed").textContent = data.processed_pairs;
        document.getElementById("stat-duplicates").textContent = data.duplicates_found;
        document.getElementById("progress-percent").textContent = data.progress_percent;
        document.getElementById("progress-bar-fill").style.width = `${data.progress_percent}%`;

        const labels = {
            pending: "Aguardando início...",
            validating: "Validando planilha...",
            running: "",
            completed: "Análise concluída.",
            cancelled: "Análise cancelada pelo usuário.",
            error: data.error_message || "Ocorreu um erro durante a análise.",
        };
        statusMsg.textContent = labels[data.status] || "";
    }

    function onAnalysisFinished(jobId, progressData) {
        if (progressData.status === "completed" && window.ResultsModule) {
            resultsSection.hidden = false;
            window.ResultsModule.loadResults(jobId);
        }
    }
}

document.addEventListener("DOMContentLoaded", () => {
    checkHealth();
    setupExcelUpload();
    setupAnalysisFlow();
});

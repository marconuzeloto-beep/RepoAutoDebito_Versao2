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

    if (!input) return;

    let selectedFile = null;

    input.addEventListener("change", () => {
        selectedFile = input.files && input.files[0] ? input.files[0] : null;
        selectedFileEl.textContent = selectedFile
            ? `Arquivo selecionado: ${selectedFile.name}`
            : "Nenhum arquivo selecionado.";
        validateBtn.disabled = !selectedFile;
        resultBox.hidden = true;
    });

    validateBtn.addEventListener("click", async () => {
        if (!selectedFile) return;

        validateBtn.disabled = true;
        validateBtn.textContent = "Validando...";
        resultBox.hidden = true;
        errorBox.hidden = true;
        missingBox.hidden = true;
        warningsBox.hidden = true;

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

        resultBox.hidden = false;
    }
}

document.addEventListener("DOMContentLoaded", () => {
    checkHealth();
    setupExcelUpload();
});

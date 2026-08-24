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

document.addEventListener("DOMContentLoaded", checkHealth);

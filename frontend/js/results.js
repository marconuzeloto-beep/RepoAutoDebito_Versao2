(function () {
    let allResults = [];
    let currentSort = { field: "score", direction: "desc" };
    let currentJobId = null;

    function scoreBandClass(score) {
        if (score >= 95) return "band-very-high";
        if (score >= 90) return "band-high";
        if (score >= 85) return "band-medium";
        return "band-low";
    }

    function applyFiltersAndSort() {
        const searchTerm = (document.getElementById("search-material").value || "").trim().toUpperCase();
        const classificationFilter = document.getElementById("filter-classification").value;

        let filtered = allResults.filter((r) => {
            const matchesSearch =
                !searchTerm ||
                r.material_a.toUpperCase().includes(searchTerm) ||
                r.material_b.toUpperCase().includes(searchTerm);
            const matchesClassification = !classificationFilter || r.classification === classificationFilter;
            return matchesSearch && matchesClassification;
        });

        filtered.sort((a, b) => {
            const field = currentSort.field;
            const dir = currentSort.direction === "asc" ? 1 : -1;
            if (a[field] < b[field]) return -1 * dir;
            if (a[field] > b[field]) return 1 * dir;
            return 0;
        });

        renderTable(filtered);
    }

    function renderTable(rows) {
        const tbody = document.getElementById("results-tbody");
        tbody.innerHTML = "";

        for (const row of rows) {
            const tr = document.createElement("tr");
            tr.addEventListener("click", () => openDetail(row.index));

            const scoreTd = document.createElement("td");
            const badge = document.createElement("span");
            badge.className = `score-badge ${scoreBandClass(row.score)}`;
            badge.textContent = `${row.score.toFixed(1)}%`;
            scoreTd.appendChild(badge);

            const aTd = document.createElement("td");
            aTd.textContent = row.material_a;

            const bTd = document.createElement("td");
            bTd.textContent = row.material_b;

            const classTd = document.createElement("td");
            classTd.textContent = row.classification;

            tr.append(scoreTd, aTd, bTd, classTd);
            tbody.appendChild(tr);
        }

        if (rows.length === 0) {
            const tr = document.createElement("tr");
            const td = document.createElement("td");
            td.colSpan = 4;
            td.textContent = "Nenhum resultado encontrado para os filtros aplicados.";
            td.style.color = "var(--muted)";
            tr.appendChild(td);
            tbody.appendChild(tr);
        }
    }

    function setupToolbar() {
        document.getElementById("search-material").addEventListener("input", applyFiltersAndSort);
        document.getElementById("filter-classification").addEventListener("change", applyFiltersAndSort);

        document.querySelectorAll("#results-table th[data-sort]").forEach((th) => {
            th.addEventListener("click", () => {
                const field = th.dataset.sort;
                if (currentSort.field === field) {
                    currentSort.direction = currentSort.direction === "asc" ? "desc" : "asc";
                } else {
                    currentSort = { field, direction: "desc" };
                }
                applyFiltersAndSort();
            });
        });

        document.getElementById("export-btn").addEventListener("click", () => {
            if (currentJobId) {
                window.location.href = `/api/analysis/${currentJobId}/export`;
            }
        });
    }

    function setupTabs() {
        document.querySelectorAll(".tab-btn").forEach((btn) => {
            btn.addEventListener("click", () => {
                document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
                btn.classList.add("active");
                const tab = btn.dataset.tab;
                document.getElementById("pairs-tab").hidden = tab !== "pairs";
                document.getElementById("groups-tab").hidden = tab !== "groups";
            });
        });
    }

    async function loadResults(jobId) {
        currentJobId = jobId;
        try {
            const response = await fetch(`/api/analysis/${jobId}/results`);
            const data = await response.json();
            allResults = data.results;
            applyFiltersAndSort();
        } catch (err) {
            console.error("Falha ao carregar resultados:", err);
        }

        try {
            const groupsResponse = await fetch(`/api/analysis/${jobId}/groups`);
            const groupsData = await groupsResponse.json();
            renderGroups(groupsData.groups);
        } catch (err) {
            console.error("Falha ao carregar grupos:", err);
        }
    }

    function renderGroups(groups) {
        const container = document.getElementById("groups-list");
        container.innerHTML = "";

        if (!groups || groups.length === 0) {
            const p = document.createElement("p");
            p.style.color = "var(--muted)";
            p.textContent = "Nenhum grupo de 3 ou mais materiais foi identificado.";
            container.appendChild(p);
            return;
        }

        for (const group of groups) {
            const card = document.createElement("div");
            card.className = "group-card";

            const title = document.createElement("h3");
            title.textContent = group.group_id;

            const qty = document.createElement("p");
            qty.textContent = `Quantidade: ${group.size} materiais`;

            const avg = document.createElement("p");
            avg.textContent = `Score médio: ${group.average_score.toFixed(1)}%`;

            const materials = document.createElement("p");
            materials.textContent = `Materiais: ${group.material_ids.join(", ")}`;

            card.append(title, qty, avg, materials);
            container.appendChild(card);
        }
    }

    async function openDetail(index) {
        if (!currentJobId) return;
        try {
            const response = await fetch(`/api/analysis/${currentJobId}/results/${index}`);
            const data = await response.json();
            renderDetail(data);
        } catch (err) {
            console.error("Falha ao carregar detalhes:", err);
        }
    }

    function renderDetail(data) {
        document.getElementById("detail-title").textContent =
            `${data.material_a} ↔ ${data.material_b} — ${data.score.toFixed(1)}% (${data.classification})`;
        document.getElementById("detail-material-a").textContent = data.material_a;
        document.getElementById("detail-material-b").textContent = data.material_b;
        document.getElementById("detail-texto-a").textContent = data.texto_a || "(vazio)";
        document.getElementById("detail-texto-b").textContent = data.texto_b || "(vazio)";

        const matchesList = document.getElementById("detail-matches");
        matchesList.innerHTML = "";
        for (const item of data.matching_characteristics) {
            const li = document.createElement("li");
            li.textContent = item;
            matchesList.appendChild(li);
        }
        if (data.matching_characteristics.length === 0) {
            const li = document.createElement("li");
            li.textContent = "Nenhuma coincidência estrutural identificada.";
            matchesList.appendChild(li);
        }

        const diffList = document.getElementById("detail-differences");
        diffList.innerHTML = "";
        for (const item of data.differing_characteristics) {
            const li = document.createElement("li");
            li.textContent = item;
            diffList.appendChild(li);
        }
        if (data.differing_characteristics.length === 0) {
            const li = document.createElement("li");
            li.textContent = "Nenhuma divergência estrutural identificada.";
            diffList.appendChild(li);
        }

        document.getElementById("detail-conclusion").textContent = data.explanation;
        document.getElementById("detail-panel").hidden = false;
        document.getElementById("detail-panel").scrollIntoView({ behavior: "smooth" });
    }

    document.addEventListener("DOMContentLoaded", () => {
        setupToolbar();
        setupTabs();
        const closeBtn = document.getElementById("close-detail-btn");
        if (closeBtn) {
            closeBtn.addEventListener("click", () => {
                document.getElementById("detail-panel").hidden = true;
            });
        }
    });

    window.ResultsModule = { loadResults };
})();

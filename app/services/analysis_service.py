"""Orquestração da análise completa: leitura -> validação -> normalização
(implícita na extração) -> agrupamento de candidatos -> score -> grupos.

Executa em uma thread de background por job, reportando progresso e
suportando cancelamento cooperativo (o loop verifica a flag de
cancelamento periodicamente entre um par e outro).
"""

from __future__ import annotations

import threading
import time
import uuid
from dataclasses import dataclass, field

from app.config.logging_config import get_logger
from app.config.settings import scoring_config
from app.excel.reader import read_excel, ExcelReadError
from app.excel.validator import validate, build_material_records, ValidationResult
from app.models.material import MaterialRecord
from app.analysis.grouping import find_candidate_pairs, build_duplicate_groups, DuplicateGroup
from app.analysis.scoring import calculate_score, build_explanation, ScoreBreakdown

logger = get_logger(__name__)


@dataclass
class PairResult:
    material_a: str
    material_b: str
    descricao_a: str | None
    descricao_b: str | None
    texto_a: str | None
    texto_b: str | None
    score: float
    classification: str
    matching_characteristics: list[str]
    differing_characteristics: list[str]
    explanation: str


@dataclass
class AnalysisProgress:
    status: str = "pending"  # pending | validating | running | completed | cancelled | error
    total_records: int = 0
    total_candidate_pairs: int = 0
    processed_pairs: int = 0
    duplicates_found: int = 0
    progress_percent: float = 0.0
    error_message: str | None = None
    elapsed_seconds: float = 0.0


@dataclass
class AnalysisJob:
    job_id: str
    filename: str
    file_bytes: bytes

    progress: AnalysisProgress = field(default_factory=AnalysisProgress)
    validation: ValidationResult | None = None
    records: list[MaterialRecord] = field(default_factory=list)
    results: list[PairResult] = field(default_factory=list)
    groups: list[DuplicateGroup] = field(default_factory=list)

    _cancel_event: threading.Event = field(default_factory=threading.Event, repr=False)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def cancel(self) -> None:
        self._cancel_event.set()

    def run(self) -> None:
        start_time = time.perf_counter()
        try:
            self.progress.status = "validating"
            df = read_excel(self.file_bytes)
            self.validation = validate(df)

            if not self.validation.is_valid:
                self.progress.status = "error"
                self.progress.error_message = (
                    "Planilha inválida: "
                    + "; ".join(self.validation.missing_required or ["nenhum registro encontrado"])
                )
                logger.error("Job %s: %s", self.job_id, self.progress.error_message)
                return

            self.records = build_material_records(df)
            self.progress.total_records = len(self.records)
            self.progress.status = "running"

            candidate_pairs = sorted(find_candidate_pairs(self.records))
            self.progress.total_candidate_pairs = len(candidate_pairs)
            logger.info(
                "Job %s: %d registros, %d pares candidatos",
                self.job_id, len(self.records), len(candidate_pairs),
            )

            if self._cancel_event.is_set():
                self.progress.status = "cancelled"
                logger.info("Job %s cancelado antes do início da comparação de pares.", self.job_id)
                return

            pair_scores: dict[tuple[int, int], float] = {}

            for count, (i, j) in enumerate(candidate_pairs, start=1):
                if self._cancel_event.is_set():
                    self.progress.status = "cancelled"
                    logger.info("Job %s cancelado pelo usuário.", self.job_id)
                    return

                breakdown: ScoreBreakdown = calculate_score(self.records[i], self.records[j])
                pair_scores[(i, j)] = breakdown.final_score

                if breakdown.is_candidate:
                    matches, differences, explanation = build_explanation(breakdown)
                    self.results.append(
                        PairResult(
                            material_a=self.records[i].material_id,
                            material_b=self.records[j].material_id,
                            descricao_a=self.records[i].descricao_curta,
                            descricao_b=self.records[j].descricao_curta,
                            texto_a=self.records[i].texto_dados_basicos,
                            texto_b=self.records[j].texto_dados_basicos,
                            score=breakdown.final_score,
                            classification=breakdown.classification or "",
                            matching_characteristics=matches,
                            differing_characteristics=differences,
                            explanation=explanation,
                        )
                    )

                with self._lock:
                    self.progress.processed_pairs = count
                    self.progress.duplicates_found = len(self.results)
                    total = max(1, len(candidate_pairs))
                    self.progress.progress_percent = round(100.0 * count / total, 1)
                    self.progress.elapsed_seconds = round(time.perf_counter() - start_time, 2)

            self.results.sort(key=lambda r: r.score, reverse=True)
            self.groups = build_duplicate_groups(self.records, pair_scores)

            self.progress.status = "completed"
            self.progress.progress_percent = 100.0
            self.progress.elapsed_seconds = round(time.perf_counter() - start_time, 2)
            logger.info(
                "Job %s concluído: %d duplicidades, %d grupos, %.2fs",
                self.job_id, len(self.results), len(self.groups), self.progress.elapsed_seconds,
            )

        except ExcelReadError as exc:
            self.progress.status = "error"
            self.progress.error_message = str(exc)
            logger.error("Job %s falhou na leitura do Excel: %s", self.job_id, exc)
        except Exception as exc:  # noqa: BLE001
            self.progress.status = "error"
            self.progress.error_message = f"Erro inesperado durante a análise: {exc}"
            logger.exception("Job %s falhou de forma inesperada.", self.job_id)


class AnalysisJobRegistry:
    """Registro em memória dos jobs de análise (processo único local)."""

    def __init__(self) -> None:
        self._jobs: dict[str, AnalysisJob] = {}
        self._lock = threading.Lock()

    def create(self, filename: str, file_bytes: bytes) -> AnalysisJob:
        job_id = uuid.uuid4().hex
        job = AnalysisJob(job_id=job_id, filename=filename, file_bytes=file_bytes)
        with self._lock:
            self._jobs[job_id] = job
        thread = threading.Thread(target=job.run, daemon=True)
        thread.start()
        return job

    def get(self, job_id: str) -> AnalysisJob | None:
        with self._lock:
            return self._jobs.get(job_id)


job_registry = AnalysisJobRegistry()

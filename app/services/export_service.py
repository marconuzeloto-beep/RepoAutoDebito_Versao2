"""Orquestra a exportação de um `AnalysisJob` concluído para um arquivo
Excel (Resumo, Resultados, Grupos, Estatísticas)."""

from __future__ import annotations

from app.excel.exporter import build_export_workbook
from app.services.analysis_service import AnalysisJob


def export_job_to_excel(job: AnalysisJob) -> bytes:
    summary_values = [
        job.filename,
        job.progress.total_records,
        job.progress.total_candidate_pairs,
        len(job.results),
        len(job.groups),
        job.progress.elapsed_seconds,
    ]

    results = [
        {
            "score": r.score,
            "classification": r.classification,
            "material_a": r.material_a,
            "material_b": r.material_b,
            "descricao_a": r.descricao_a,
            "descricao_b": r.descricao_b,
            "texto_a": r.texto_a,
            "texto_b": r.texto_b,
            "matching_characteristics": r.matching_characteristics,
            "differing_characteristics": r.differing_characteristics,
            "explanation": r.explanation,
        }
        for r in job.results
    ]

    groups = [
        {
            "group_id": g.group_id,
            "size": g.size,
            "average_score": g.average_score,
            "material_ids": g.material_ids,
        }
        for g in job.groups
    ]

    statistics = {
        "Total de registros lidos": job.progress.total_records,
        "Pares candidatos gerados pelo agrupamento": job.progress.total_candidate_pairs,
        "Pares efetivamente avaliados": job.progress.processed_pairs,
        "Duplicidades encontradas (score ≥ limiar)": len(job.results),
        "Grupos de duplicidade (3+ materiais)": len(job.groups),
        "Tempo total de processamento (s)": job.progress.elapsed_seconds,
    }

    return build_export_workbook(summary_values, results, groups, statistics)

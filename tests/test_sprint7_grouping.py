"""Testes da Sprint 7: agrupamento e busca de candidatos + performance."""

import time

from app.models.material import MaterialRecord
from app.analysis.grouping import build_signature_keys, find_candidate_pairs
from app.analysis.scoring import calculate_score


def _record(material_id: str, texto: str) -> MaterialRecord:
    return MaterialRecord(material_id=material_id, texto_dados_basicos=texto)


def test_build_signature_keys_includes_type_and_material():
    record = _record("A", "CABO ELETRICO 1 CONDUTOR 35MM2 COBRE PVC PRETA")
    keys = build_signature_keys(record)
    assert "TIPO:CABO" in keys
    assert "MAT:COBRE" in keys
    assert "SECAO:35" in keys


def test_candidates_found_for_similar_records():
    records = [
        _record("A", "CABO ELETRICO 1 CONDUTOR 35MM2 COBRE PVC PRETA"),
        _record("B", "CABO ELETRICO 1 CONDUTOR 35MM2 COBRE PVC PRETO"),
        _record("C", "ROLAMENTO RIGIDO 1 CARREIRA DE ESFERAS DIAM. INT. 70,0"),
    ]
    pairs = find_candidate_pairs(records)
    assert (0, 1) in pairs
    assert (0, 2) not in pairs
    assert (1, 2) not in pairs


def test_candidates_not_eliminated_by_missing_type_match_alone():
    """Dois registros sem tipo identificado, mas com token textual em
    comum relevante, ainda devem virar candidatos (agrupamento não é
    rígido)."""
    records = [
        _record("A", "XYZTECH COMPONENTE ESPECIAL MODELO ABC123"),
        _record("B", "XYZTECH COMPONENTE ESPECIAL MODELO ABC124"),
    ]
    pairs = find_candidate_pairs(records)
    assert (0, 1) in pairs


def test_unrelated_records_produce_no_candidates():
    records = [
        _record("A", "PARAFUSO SEXTAVADO ACO INOX M8"),
        _record("B", "REATOR ELETRONICO 40W BIVOLT"),
    ]
    pairs = find_candidate_pairs(records)
    assert (0, 1) not in pairs


def test_generic_token_bucket_does_not_explode_candidates():
    """Um token muito genérico presente em centenas de registros não deve
    virar uma chave de blocking válida (evita O(n^2))."""
    records = [
        _record(str(i), f"COMPONENTE GENERICO {i} MODELO {i}")
        for i in range(500)
    ]
    pairs = find_candidate_pairs(records)
    # "COMPONENTE" e "GENERICO" aparecem em todos os 500 registros, então
    # o bucket delas deve ser descartado por exceder MAX_BUCKET_SIZE.
    assert len(pairs) < 500 * 499 / 2


# ---------------------------------------------------------------------------
# Performance (volume)
# ---------------------------------------------------------------------------

def _build_large_dataset(num_records: int) -> list[MaterialRecord]:
    types = ["CABO ELETRICO", "ROLAMENTO RIGIDO", "RETENTOR", "PARAFUSO SEXTAVADO"]
    materials = ["COBRE", "ALUMINIO", "ACO INOX", "BORRACHA NITRILICA"]
    records = []
    for i in range(num_records):
        tipo = types[i % len(types)]
        material = materials[i % len(materials)]
        secao = 10 + (i % 20)
        records.append(
            _record(
                str(i),
                f"{tipo} {secao}MM2 {material} REFERENCIA REF{i % 50}",
            )
        )
    return records


def test_grouping_performance_with_thousands_of_records():
    num_records = 3000
    records = _build_large_dataset(num_records)

    start = time.perf_counter()
    pairs = find_candidate_pairs(records)
    elapsed = time.perf_counter() - start

    brute_force_pairs = num_records * (num_records - 1) / 2

    print(
        f"\n[perf] {num_records} registros | candidatos={len(pairs)} | "
        f"forca_bruta={int(brute_force_pairs)} | tempo_agrupamento={elapsed:.2f}s"
    )

    assert len(pairs) < brute_force_pairs
    assert elapsed < 30.0


def test_end_to_end_scoring_only_runs_on_candidates_not_all_pairs():
    num_records = 200
    records = _build_large_dataset(num_records)

    start = time.perf_counter()
    pairs = find_candidate_pairs(records)
    results = []
    for i, j in pairs:
        score = calculate_score(records[i], records[j])
        if score.is_candidate:
            results.append((records[i].material_id, records[j].material_id, score.final_score))
    elapsed = time.perf_counter() - start

    print(
        f"\n[perf] {num_records} registros | candidatos={len(pairs)} | "
        f"duplicidades>=80={len(results)} | tempo_total={elapsed:.2f}s"
    )

    assert elapsed < 30.0

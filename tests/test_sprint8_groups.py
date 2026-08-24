"""Testes da Sprint 8: grupos de duplicidades (3+ materiais)."""

from app.models.material import MaterialRecord
from app.analysis.grouping import build_duplicate_groups


def _record(material_id: str) -> MaterialRecord:
    return MaterialRecord(material_id=material_id, texto_dados_basicos="X")


def test_three_highly_similar_records_form_a_group():
    records = [_record("500000223"), _record("500001234"), _record("500007891")]
    pair_scores = {
        (0, 1): 96.0,
        (0, 2): 97.0,
        (1, 2): 95.5,
    }
    groups = build_duplicate_groups(records, pair_scores)
    assert len(groups) == 1
    group = groups[0]
    assert group.group_id == "Grupo de duplicidade #001"
    assert set(group.material_ids) == {"500000223", "500001234", "500007891"}
    assert group.size == 3
    assert 95 <= group.average_score <= 97


def test_pair_alone_does_not_form_a_group():
    records = [_record("A"), _record("B")]
    pair_scores = {(0, 1): 99.0}
    groups = build_duplicate_groups(records, pair_scores)
    assert groups == []


def test_low_score_pairs_do_not_form_a_group():
    records = [_record("A"), _record("B"), _record("C")]
    pair_scores = {
        (0, 1): 60.0,
        (0, 2): 55.0,
        (1, 2): 50.0,
    }
    groups = build_duplicate_groups(records, pair_scores)
    assert groups == []


def test_multiple_independent_groups_are_numbered_sequentially():
    records = [_record(str(i)) for i in range(6)]
    pair_scores = {
        (0, 1): 96.0, (0, 2): 95.0, (1, 2): 97.0,
        (3, 4): 92.0, (3, 5): 93.0, (4, 5): 91.0,
    }
    groups = build_duplicate_groups(records, pair_scores)
    assert len(groups) == 2
    assert {g.group_id for g in groups} == {"Grupo de duplicidade #001", "Grupo de duplicidade #002"}


def test_transitive_chain_forms_a_single_group():
    records = [_record("A"), _record("B"), _record("C")]
    pair_scores = {
        (0, 1): 96.0,
        (1, 2): 95.0,
        # (0, 2) não avaliado diretamente, mas A-B-C ficam conectados via B
    }
    groups = build_duplicate_groups(records, pair_scores)
    assert len(groups) == 1
    assert set(groups[0].material_ids) == {"A", "B", "C"}


def test_two_separate_pairs_below_three_do_not_merge_into_group():
    records = [_record("A"), _record("B"), _record("C"), _record("D")]
    pair_scores = {
        (0, 1): 96.0,
        (2, 3): 96.0,
    }
    groups = build_duplicate_groups(records, pair_scores)
    assert groups == []

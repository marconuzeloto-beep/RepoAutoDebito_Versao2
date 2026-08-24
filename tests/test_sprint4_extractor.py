"""Testes da Sprint 4: extração de características técnicas."""

from app.analysis.extractor import extract_features


def test_retentor_dimensions_and_material():
    text = (
        "RETENTOR DIMENSAO: DIAM. INT. 60,00 X DIAM. EXT. 80,00 X ALT. 10,00 "
        "MATERIAL: BORRACHA NITRILICA"
    )
    f = extract_features(text)
    assert f.tipo == "RETENTOR"
    assert f.diametro_interno == 60.0
    assert f.diametro_externo == 80.0
    assert f.altura == 10.0
    assert f.material == "BORRACHA NITRILICA"


def test_cabo_eletrico_full_features():
    text = "CABO ELETRICO 0,6-1KV 1 CONDUTOR 35MM2 COBRE PVC PRETA"
    f = extract_features(text)
    assert f.tipo == "CABO"
    assert f.tensao == "0,6-1KV"
    assert f.numero_condutores == 1
    assert f.secao == 35.0
    assert f.material == "COBRE"
    assert f.isolacao == "PVC"
    assert f.cor == "PRETA"


def test_cabo_secao_variation_is_captured_correctly():
    a = extract_features("CABO ELETRICO 1 CONDUTOR 35MM2 COBRE PVC PRETA")
    b = extract_features("CABO ELETRICO 1 CONDUTOR 50MM2 COBRE PVC PRETA")
    assert a.secao == 35.0
    assert b.secao == 50.0
    assert a.secao != b.secao


def test_rolamento_dimensions():
    text = "ROLAMENTO RIGIDO 1 CARREIRA DE ESFERAS DIAMETRO INTERNO 70,0 X DIAMETRO EXTERNO 150,0 X LARGURA 35,0MM"
    f = extract_features(text)
    assert f.tipo == "ROLAMENTO"
    assert f.diametro_interno == 70.0
    assert f.diametro_externo == 150.0
    assert f.largura == 35.0


def test_rolamento_dimension_difference_detected():
    a = extract_features(
        "ROLAMENTO RIGIDO 1 CARREIRA DE ESFERAS DIAM. INT. 70,0 X DIAM. EXT. 150,0 X LARG. 35,0MM"
    )
    b = extract_features(
        "ROLAMENTO RIGIDO 1 CARREIRA DE ESFERAS DIAM. INT. 70,0 X DIAM. EXT. 170,0 X LARG. 39,0MM"
    )
    assert a.diametro_externo == 150.0
    assert b.diametro_externo == 170.0
    assert a.largura == 35.0
    assert b.largura == 39.0


def test_fita_adesiva_type_detection():
    f = extract_features("FITA ADESIVA DUPLA FACE 50MM X 10M")
    assert f.tipo == "FITA ADESIVA"


def test_adesivo_type_detection():
    f = extract_features("ADESIVO INSTANTANEO A BASE DE CIANOACRILATO 20G")
    assert f.tipo == "ADESIVO"


def test_material_without_dimensions_still_extracts_type():
    f = extract_features("PARAFUSO SEXTAVADO ACO INOX")
    assert f.tipo == "PARAFUSO"
    assert f.material == "ACO INOX"
    assert f.diametro is None
    assert f.altura is None


def test_confusing_text_does_not_crash_and_returns_partial_features():
    text = "XPTO 123 ??? SEM SENTIDO ALGUM @@@ ---"
    f = extract_features(text)
    assert f.tipo is None
    assert f.material is None


def test_generic_diameter_when_no_internal_external_context():
    f = extract_features("ANEL DE VEDACAO DIAMETRO 25,4 MATERIAL: BORRACHA")
    assert f.diametro == 25.4
    assert f.diametro_interno is None
    assert f.diametro_externo is None


def test_empty_and_none_text_return_empty_features():
    empty = extract_features("")
    none_text = extract_features(None)
    assert empty.to_dict() == {}
    assert none_text.to_dict() == {}


def test_voltage_simple_form():
    f = extract_features("DISJUNTOR BIPOLAR 220V 20A 60HZ")
    assert f.tensao == "220V"
    assert f.corrente == 20.0
    assert f.frequencia == 60.0


def test_power_in_watts_and_kilowatts():
    a = extract_features("MOTOR ELETRICO 500W")
    b = extract_features("MOTOR ELETRICO 5KW")
    assert a.potencia == 500.0
    assert b.potencia == 5.0


def test_connector_number_of_vias():
    f = extract_features("CONECTOR ELETRICO 4 VIAS 10A")
    assert f.numero_vias == 4
    assert f.corrente == 10.0


def test_to_dict_omits_none_values():
    f = extract_features("CABO 35MM2")
    d = f.to_dict()
    assert "secao" in d
    assert "cor" not in d
    assert "altura" not in d

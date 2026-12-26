import pytest

from photo2object.size import Evidence, Source, fit, parse_length

CHAIR = {"width": 1.0, "height": 2.0, "depth": 1.0}


def test_parse_length():
    assert parse_length("75 cm") == pytest.approx(0.75)
    assert parse_length("0,75 m") == pytest.approx(0.75)
    assert parse_length("10in") == pytest.approx(0.254)


@pytest.mark.parametrize("text", ["75", "", "0 cm", "-3 cm", "tall"])
def test_parse_length_refuses(text):
    with pytest.raises(ValueError):
        parse_length(text)


def test_measured_wins_and_agreeing_evidence_is_quiet():
    measured = Evidence("height", 0.9, 0.9, 0.9, Source.MEASURED)
    typical = Evidence("width", 0.5, 0.4, 0.6, Source.TYPICAL)
    size = fit(CHAIR, [typical, measured])
    assert size.scale == pytest.approx(0.45)
    assert size.used is measured
    assert size.conflicts == ()


def test_conflict_is_reported():
    toy = Evidence("height", 0.09, 0.09, 0.09, Source.MEASURED)
    typical = Evidence("height", 0.9, 0.7, 1.1, Source.TYPICAL)
    assert fit(CHAIR, [toy, typical]).conflicts == (typical,)


def test_exact_sizes_may_differ_by_the_shapes_error():
    real = [Evidence(a, v, v, v, Source.PRODUCT) for a, v in {"height": 0.9, "width": 0.47, "depth": 0.48}.items()]
    assert fit({"height": 0.9, "width": 0.45, "depth": 0.5}, real).conflicts == ()


def test_same_source_prefers_the_narrower_range():
    wide = Evidence("height", 0.9, 0.5, 1.5, Source.TYPICAL)
    narrow = Evidence("width", 0.45, 0.4, 0.5, Source.TYPICAL)
    assert fit(CHAIR, [wide, narrow]).used is narrow


def test_bad_input():
    with pytest.raises(ValueError):
        fit(CHAIR, [])
    with pytest.raises(ValueError):
        Evidence("height", 1, 2, 3, Source.TYPICAL)
    with pytest.raises(ValueError):
        Evidence("length", 1, 1, 1, Source.TYPICAL)
    with pytest.raises(ValueError):
        fit({**CHAIR, "height": 0}, [Evidence("height", 1, 1, 1, Source.TYPICAL)])

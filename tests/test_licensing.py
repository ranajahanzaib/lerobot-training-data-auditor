from robotledger.licensing import normalize


def test_simple_identifiers_and_obligations():
    assert normalize("cc-by-4.0") == ("CC-BY-4.0", True, True, [])
    assert normalize("MIT") == ("MIT", True, True, [])
    assert normalize("CC0-1.0") == ("CC0-1.0", True, False, [])
    assert "SHARE_ALIKE_REVIEW" in normalize("CC-BY-SA-4.0")[3]
    assert "NO_DERIVATIVES_REVIEW" in normalize("CC-BY-ND-4.0")[3]


def test_spdx_or_is_an_alternative_and_and_is_cumulative():
    assert normalize("CC-BY-NC-4.0 OR MIT")[1] is True
    assert normalize("CC-BY-4.0 AND CC-BY-NC-4.0")[1] is False
    assert normalize("(CC-BY-NC-4.0 OR MIT) AND CC-BY-4.0")[1] is True


def test_custom_text_and_unsupported_exception_remain_unknown():
    assert normalize("research use only")[1] is None
    assert normalize("MIT WITH Classpath-exception-2.0")[1] is None

from app.api.v1.routes.identifiers import valid_isrc, valid_upc_ean


def test_isrc_syntax_validation():
    assert valid_isrc("TRABC2600001")
    assert not valid_isrc("TRABC260001")
    assert not valid_isrc("trabc2600001")
    assert not valid_isrc("123456789012")


def test_upc_ean_check_digit_validation():
    assert valid_upc_ean("036000291452")
    assert valid_upc_ean("4006381333931")
    assert not valid_upc_ean("036000291453")
    assert not valid_upc_ean("12345")

from tests.entity_matcher import entities_subset as es


def test_ticker_normalization_superset():
    actual = {"tickers": ["aapl", "MSFT", "asml.as"]}
    expected = {"tickers": ["AAPL", "ASML"]}
    assert es(actual, expected)


def test_numeric_tolerance():
    actual = {"amount": 10200, "rate": 0.069, "period_years": 9.7}
    expected = {"amount": 10000, "rate": 0.07, "period_years": 10}
    assert es(actual, expected)


def test_missing_entity_fails():
    assert not es({"tickers": ["MSFT"]}, {"tickers": ["MSFT", "AAPL"]})

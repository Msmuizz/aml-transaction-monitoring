from aml_transaction_monitoring.pipeline.patterns_parser import parse_patterns

SAMPLE = "tests/data/sample_patterns.txt"


def test_row_count():
    rows = parse_patterns(SAMPLE)
    assert len(rows) == 5


def test_last_row_pattern_and_attempt():
    rows = parse_patterns(SAMPLE)
    last = rows[-1]
    assert last[12] == "CYCLE"
    assert last[11] == 2
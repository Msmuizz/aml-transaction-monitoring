from datetime import datetime

from aml_transaction_monitoring.pipeline.silver_transforms import (
    parse_timestamp,
    remove_exact_duplicates,
    strip_bank_code_zeros,
)


def test_parse_timestamp(spark):
    df = spark.createDataFrame([("2022/09/01 00:20",)], ["timestamp"])

    result = parse_timestamp(df).collect()[0]["timestamp"]

    assert result == datetime(2022, 9, 1, 0, 20)


def test_remove_exact_duplicates(spark):
    df = spark.createDataFrame(
        [("A", 100.0), ("A", 100.0), ("B", 50.0)],
        ["account", "amount"],
    )

    result = remove_exact_duplicates(df)

    assert result.count() == 2


def test_strip_bank_code_zeros(spark):
    df = spark.createDataFrame(
        [("010", "0010"), ("0220", "15")],
        ["from_bank", "to_bank"],
    )

    rows = strip_bank_code_zeros(df).collect()

    assert rows[0]["from_bank"] == "10"
    assert rows[0]["to_bank"] == "10"
    assert rows[1]["to_bank"] == "15"
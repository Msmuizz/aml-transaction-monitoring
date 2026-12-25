from datetime import datetime

from aml_transaction_monitoring.pipeline.silver_transforms import (
    add_self_transfer_flag,
    add_usd_amounts,
    derive_usd_rates,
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


def test_add_self_transfer_flag(spark):
    df = spark.createDataFrame(
        [
            ("10", "A1", "10", "A1"),
            ("10", "A1", "20", "A1"),
            ("10", "A1", "10", "B2"),
        ],
        ["from_bank", "from_account", "to_bank", "to_account"],
    )

    rows = add_self_transfer_flag(df).collect()

    assert rows[0]["is_self_transfer"] is True
    assert rows[1]["is_self_transfer"] is False
    assert rows[2]["is_self_transfer"] is False


def test_add_usd_amounts(spark):
    df = spark.createDataFrame(
        [
            ("Euro", 100.0, "US Dollar", 200.0),
            ("Yen", 50.0, "Yen", 50.0),
        ],
        ["payment_currency", "amount_paid", "receiving_currency", "amount_received"],
    )
    rates = spark.createDataFrame(
        [("US Dollar", 1.0), ("Euro", 2.0)],
        ["currency", "rate_to_usd"],
    )

    rows = add_usd_amounts(df, rates).collect()
    by_currency = {row["payment_currency"]: row for row in rows}

    assert len(rows) == 2
    assert by_currency["Euro"]["amount_paid_usd"] == 200.0
    assert by_currency["Euro"]["amount_received_usd"] == 200.0
    assert by_currency["Yen"]["amount_paid_usd"] is None


def test_derive_usd_rates(spark):
    df = spark.createDataFrame(
        [
            ("Euro", 100.0, "US Dollar", 200.0),
            ("Euro", 150.0, "US Dollar", 300.0),
            ("Euro", 5.0, "US Dollar", 50.0),
            ("US Dollar", 500.0, "US Dollar", 500.0),
        ],
        ["payment_currency", "amount_paid", "receiving_currency", "amount_received"],
    )

    rows = derive_usd_rates(df).collect()
    rates = {row["currency"]: row["rate_to_usd"] for row in rows}

    assert len(rows) == 2
    assert rates["Euro"] == 2.0
    assert rates["US Dollar"] == 1.0
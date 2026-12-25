from pyspark.sql import DataFrame
from pyspark.sql.functions import avg, col, regexp_replace, to_timestamp


def parse_timestamp(df: DataFrame) -> DataFrame:
    """Convert the timestamp text (e.g. '2022/09/01 00:20') into a real timestamp."""
    return df.withColumn("timestamp", to_timestamp(col("timestamp"), "yyyy/MM/dd HH:mm"))


def remove_exact_duplicates(df: DataFrame) -> DataFrame:
    """Remove rows where every column is identical (Finding 11: 9 such rows, none laundering)."""
    return df.dropDuplicates()


def strip_bank_code_zeros(df: DataFrame) -> DataFrame:
    """Strip leading zeros from bank codes so '010' and '0010' both become '10' (Findings 9 and 12)."""
    return (
        df.withColumn("from_bank", regexp_replace(col("from_bank"), "^0+", ""))
        .withColumn("to_bank", regexp_replace(col("to_bank"), "^0+", ""))
    )


def add_self_transfer_flag(df: DataFrame) -> DataFrame:
    """Add is_self_transfer: True when money is sent from an account to itself (Finding 5).

    Run after strip_bank_code_zeros, so '010' and '0010' count as the same bank.
    """
    return df.withColumn(
        "is_self_transfer",
        (col("from_bank") == col("to_bank")) & (col("from_account") == col("to_account")),
    )


def add_usd_amounts(df: DataFrame, rates: DataFrame) -> DataFrame:
    """Add amount_paid_usd and amount_received_usd using one rate per currency (Finding 13).

    rates has columns: currency, rate_to_usd (US Dollar = 1.0).
    Uses left joins so no transaction is dropped; a missing rate gives a null USD amount.
    """
    paid_rates = rates.select(
        col("currency").alias("payment_currency"),
        col("rate_to_usd").alias("paid_rate"),
    )
    received_rates = rates.select(
        col("currency").alias("receiving_currency"),
        col("rate_to_usd").alias("received_rate"),
    )

    return (
        df.join(paid_rates, on="payment_currency", how="left")
        .join(received_rates, on="receiving_currency", how="left")
        .withColumn("amount_paid_usd", col("amount_paid") * col("paid_rate"))
        .withColumn("amount_received_usd", col("amount_received") * col("received_rate"))
        .drop("paid_rate", "received_rate")
    )


def derive_usd_rates(df: DataFrame) -> DataFrame:
    """Build one rate per currency to US Dollar from the data itself (Finding 13).

    Uses transfers into USD worth more than 100 USD, so cent rounding does not distort rates.
    Returns columns: currency, rate_to_usd (US Dollar = 1.0).
    """
    rates = (
        df.filter(col("receiving_currency") == "US Dollar")
        .filter(col("payment_currency") != "US Dollar")
        .filter(col("amount_received") > 100)
        .withColumn("rate", col("amount_received") / col("amount_paid"))
        .groupBy("payment_currency")
        .agg(avg("rate").alias("rate_to_usd"))
        .withColumnRenamed("payment_currency", "currency")
    )

    usd = df.sparkSession.createDataFrame([("US Dollar", 1.0)], ["currency", "rate_to_usd"])

    return rates.unionByName(usd)
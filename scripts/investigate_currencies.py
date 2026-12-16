from pyspark.sql import SparkSession
from pyspark.sql.functions import col, count, max, min

spark = (
    SparkSession.builder
    .appName("aml-investigate-currencies")
    .master("local[*]")
    .config("spark.sql.session.timeZone", "UTC")
    .getOrCreate()
)

df = spark.read.parquet("data/bronze/transactions")

df.groupBy("payment_currency").count().orderBy("count", ascending=False).show(20, truncate=False)

cross = df.filter(col("payment_currency") != col("receiving_currency"))
print("Cross-currency transfers:", cross.count())

rates = (
    cross.filter(col("amount_paid") > 100)
    .withColumn("rate", col("amount_received") / col("amount_paid"))
    .groupBy("payment_currency", "receiving_currency")
    .agg(
        count("*").alias("transfers"),
        min("rate").alias("min_rate"),
        max("rate").alias("max_rate"),
    )
    .orderBy("transfers", ascending=False)
)

rates.show(20, truncate=False)
print("Currency pairs:", rates.count())

to_usd = (
    cross.filter(col("amount_received") > 100)
    .filter(col("receiving_currency") == "US Dollar")
    .withColumn("rate", col("amount_received") / col("amount_paid"))
    .groupBy("payment_currency")
    .agg(
        count("*").alias("transfers"),
        min("rate").alias("min_rate"),
        max("rate").alias("max_rate"),
    )
    .orderBy("payment_currency")
)

to_usd.show(20, truncate=False)
print("Currencies with a rate to USD:", to_usd.count())

# Bitcoin inverse check: confirm the 3-transfer BTC rate with USD -> BTC transfers
usd_to_btc = (
    cross.filter(col("payment_currency") == "US Dollar")
    .filter(col("receiving_currency") == "Bitcoin")
    .filter(col("amount_paid") > 100)
    .withColumn("rate", col("amount_received") / col("amount_paid"))
    .agg(
        count("*").alias("transfers"),
        min("rate").alias("min_rate"),
        max("rate").alias("max_rate"),
    )
)

usd_to_btc.show(truncate=False)

spark.stop()
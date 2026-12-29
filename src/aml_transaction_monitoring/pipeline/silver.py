from pyspark.sql import SparkSession

from aml_transaction_monitoring.pipeline.silver_transforms import (
    add_self_transfer_flag,
    add_usd_amounts,
    derive_usd_rates,
    parse_timestamp,
    remove_exact_duplicates,
    strip_bank_code_zeros,
)

spark = (
    SparkSession.builder
    .appName("aml-silver")
    .master("local[*]")
    .config("spark.sql.session.timeZone", "UTC")
    .config("spark.driver.memory", "4g")
    .getOrCreate()
)

bronze = spark.read.parquet("data/bronze/transactions")

# Order matters: duplicates are removed before stripping zeros (to match Finding 11),
# and the self-transfer flag needs stripped bank codes.
df = parse_timestamp(bronze)
df = remove_exact_duplicates(df)
df = strip_bank_code_zeros(df)
df = add_self_transfer_flag(df)

rates = derive_usd_rates(df)
df = add_usd_amounts(df, rates)

df.write.mode("overwrite").parquet("data/silver/transactions")

silver = spark.read.parquet("data/silver/transactions")
print("Silver rows written:", silver.count())

spark.stop()
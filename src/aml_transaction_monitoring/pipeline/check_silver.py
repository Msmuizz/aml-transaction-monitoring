from pyspark.sql import SparkSession
from pyspark.sql.functions import col

spark = (
    SparkSession.builder
    .appName("aml-check-silver")
    .master("local[*]")
    .config("spark.sql.session.timeZone", "UTC")
    .getOrCreate()
)

df = spark.read.parquet("data/silver/transactions")

row_count = df.count()
print("Check A - rows:", row_count)
assert row_count == 5078336, "Check A failed: wrong number of rows"

laundering_count = df.filter(col("is_laundering") == 1).count()
print("Check B - laundering rows:", laundering_count)
assert laundering_count == 5177, "Check B failed: laundering rows lost"

null_timestamps = df.filter(col("timestamp").isNull()).count()
print("Check C - empty timestamps:", null_timestamps)
assert null_timestamps == 0, "Check C failed: some timestamps did not parse"

zero_codes = df.filter(
    col("from_bank").startswith("0") | col("to_bank").startswith("0")
).count()
print("Check D - bank codes starting with 0:", zero_codes)
assert zero_codes == 0, "Check D failed: leading zeros remain"

null_usd = df.filter(
    col("amount_paid_usd").isNull() | col("amount_received_usd").isNull()
).count()
print("Check E - empty USD amounts:", null_usd)
assert null_usd == 0, "Check E failed: some currencies have no USD rate"

print("All silver checks passed")

spark.stop()
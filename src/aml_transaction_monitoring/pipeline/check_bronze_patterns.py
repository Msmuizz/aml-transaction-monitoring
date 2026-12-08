from pyspark.sql import SparkSession
from pyspark.sql.functions import col

spark = (
    SparkSession.builder
    .appName("aml-check-bronze-patterns")
    .master("local[*]")
    .config("spark.sql.session.timeZone", "UTC")
    .getOrCreate()
)

bronze_path = "data/bronze/patterns"
df = spark.read.parquet(bronze_path)

row_count = df.count()
print("Check A - rows:", row_count)
assert row_count == 3209, "Check A failed: wrong number of rows"

laundering_count = df.filter(df.is_laundering == 1).count()
print("Check B - laundering rows:", laundering_count)
assert laundering_count == 3209, "Check B failed: wrong number of laundering rows"

column_count = len(df.columns)
print("Check C - columns:", column_count)
assert column_count == 13, "Check C failed: wrong number of columns"

attempt_count = df.select("attempt_id").distinct().count()
print("Check E - attempts:", attempt_count)
assert attempt_count == 370, "Check E failed: wrong number of attempts"
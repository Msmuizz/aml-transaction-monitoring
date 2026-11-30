from pyspark.sql import SparkSession
from pyspark.sql.types import StringType

spark = (
    SparkSession.builder.appName("aml-check-bronze-accounts")
    .master("local[*]")
    .config("spark.sql.session.timeZone", "UTC")
    .getOrCreate()
)

bronze_path = "data/bronze/accounts"
df = spark.read.parquet(bronze_path)

row_count = df.count()
print("Check A - rows:", row_count)
assert row_count == 518581, "Check A failed: wrong number of rows"


column_count = len(df.columns)
print("Check C - columns:", column_count)
assert column_count == 5, "Check C failed: wrong number of columns"

print("Check D - bank_id type:", df.schema["bank_id"].dataType)
assert df.schema["bank_id"].dataType == StringType(), "Check D failed: bank_id is not a string"

print("All accounts bronze checks passed")

spark.stop()
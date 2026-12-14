from pyspark.sql import SparkSession

spark = (
    SparkSession.builder
    .appName("aml-investigate-duplicates")
    .master("local[*]")
    .config("spark.sql.session.timeZone", "UTC")
    .getOrCreate()
)

df = spark.read.parquet("data/bronze/transactions")

total_rows = df.count()
unique_rows = df.dropDuplicates().count()
duplicate_rows = total_rows - unique_rows

print("Total rows:", total_rows)
print("Unique rows:", unique_rows)
print("Duplicate rows:", duplicate_rows)

duplicates = (
    df.groupBy(df.columns)
    .count()
    .filter("count > 1")
)

duplicates.show(truncate=False)

spark.stop()
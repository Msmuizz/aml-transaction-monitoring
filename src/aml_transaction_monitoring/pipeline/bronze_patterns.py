from pyspark.sql import SparkSession
from pyspark.sql.functions import col
from pyspark.sql.types import IntegerType, StringType, StructField, StructType

from aml_transaction_monitoring.pipeline.patterns_parser import parse_patterns

spark = (
    SparkSession.builder
    .appName("aml-bronze-patterns")
    .master("local[*]")
    .config("spark.sql.session.timeZone", "UTC")
    .getOrCreate()
)

raw_path = "data/raw/HI-Small_Patterns.txt"

rows = parse_patterns(raw_path)
print("Rows parsed:", len(rows))

raw_schema = StructType([
    StructField("timestamp", StringType(), True),
    StructField("from_bank", StringType(), True),
    StructField("from_account", StringType(), True),
    StructField("to_bank", StringType(), True),
    StructField("to_account", StringType(), True),
    StructField("amount_received", StringType(), True),
    StructField("receiving_currency", StringType(), True),
    StructField("amount_paid", StringType(), True),
    StructField("payment_currency", StringType(), True),
    StructField("payment_format", StringType(), True),
    StructField("is_laundering", StringType(), True),
    StructField("attempt_id", IntegerType(), True),
    StructField("pattern_type", StringType(), True),
])

df = spark.createDataFrame(rows, raw_schema)

df = (
    df
    .withColumn("amount_received", col("amount_received").cast("double"))
    .withColumn("amount_paid", col("amount_paid").cast("double"))
    .withColumn("is_laundering", col("is_laundering").cast("int"))
)

df.printSchema()
df.show(3)

bronze_path = "data/bronze/patterns"

df.write.mode("overwrite").parquet(bronze_path)

spark.stop()
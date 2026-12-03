from pyspark.sql import SparkSession
from pyspark.sql.types import StructType, StructField, StringType, IntegerType
from pyspark.sql.functions import col

spark = (
    SparkSession.builder
    .appName("aml-bronze-patterns")
    .master("local[*]")
    .config("spark.sql.session.timeZone", "UTC")
    .getOrCreate()
)

raw_path = "data/raw/HI-Small_Patterns.txt"

attempt_id = 0
pattern_type = None
rows = []                                             

with open(raw_path) as f:
    for line in f:                                    
        line = line.strip()

        if line == "":
            continue                                  
        elif line.startswith("BEGIN"):
            attempt_id += 1
            pattern_type = line.split(" - ", 1)[1].split(":")[0]
        elif line.startswith("END"):
            continue                                  
        else:
            parts = line.split(",")
            assert len(parts) == 11, f"Unexpected line: {line}"
            rows.append(parts + [attempt_id, pattern_type])

print("Rows parsed:", len(rows))
print("Attempts:", attempt_id)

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
from pyspark.sql import SparkSession
from pyspark.sql.types import StructType, StructField, StringType

spark = (
    SparkSession.builder
    .appName("aml-bronze-accounts")
    .master("local[*]")
    .config("spark.sql.session.timeZone", "UTC")
    .getOrCreate()
)

accounts_schema = StructType([
    StructField("bank_name", StringType(), True),
    StructField("bank_id", StringType(), True),
    StructField("account_number", StringType(), True),
    StructField("entity_id", StringType(), True),
    StructField("entity_name", StringType(), True),
])

raw_path = "data/raw/HI-Small_accounts.csv"

df = (
    spark.read
    .option("header", "true")
    .schema(accounts_schema)
    .csv(raw_path)
)


df.printSchema()
df.show(5)

bronze_path = "data/bronze/accounts"

df.write.mode("overwrite").parquet(bronze_path)

spark.stop()
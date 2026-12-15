from pyspark.sql import SparkSession
from pyspark.sql.functions import col, countDistinct, regexp_replace

spark = (
    SparkSession.builder
    .appName("aml-investigate-bank-codes")
    .master("local[*]")
    .config("spark.sql.session.timeZone", "UTC")
    .getOrCreate()
)

df = spark.read.parquet("data/bronze/transactions")

codes = (
    df.select(col("from_bank").alias("code"))
    .union(df.select(col("to_bank").alias("code")))
    .distinct()
)

stripped = codes.withColumn("stripped", regexp_replace("code", "^0+", ""))

before = codes.count()
after = stripped.select("stripped").distinct().count()
empty = stripped.filter(col("stripped") == "").count()

print("Distinct codes before stripping:", before)
print("Distinct codes after stripping:", after)
print("Codes that became empty:", empty)

collisions = (
    stripped.groupBy("stripped")
    .count()
    .filter("count > 1")
)

print("Stripped values shared by more than one code:", collisions.count())

stripped.join(collisions, on="stripped").orderBy("stripped").show(20)

accounts = spark.read.parquet("data/bronze/accounts")

colliding_codes = stripped.join(collisions, on="stripped").select("code", "stripped")

senders = df.select(
    col("from_bank").alias("code"),
    col("from_account").alias("account_number"),
).distinct()

check = (
    senders.join(colliding_codes, on="code")
    .join(accounts, on="account_number")
    .groupBy("stripped", "code", "bank_id", "bank_name")
    .count()
    .orderBy("stripped", "code")
)

check.show(20, truncate=False)



conflicts = (
    check.groupBy("stripped")
    .agg(countDistinct("bank_id").alias("distinct_bank_ids"))
    .filter("distinct_bank_ids > 1")
)

print("Collision groups with conflicting banks:", conflicts.count())
print("Collision groups covered by the check:", check.select("stripped").distinct().count())

spark.stop()
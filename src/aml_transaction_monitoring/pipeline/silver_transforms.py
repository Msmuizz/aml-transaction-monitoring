from pyspark.sql import DataFrame
from pyspark.sql.functions import col, to_timestamp


def parse_timestamp(df: DataFrame) -> DataFrame:
    """Convert the timestamp text (e.g. '2022/09/01 00:20') into a real timestamp."""
    return df.withColumn("timestamp", to_timestamp(col("timestamp"), "yyyy/MM/dd HH:mm"))


def remove_exact_duplicates(df: DataFrame) -> DataFrame:
    """Remove rows where every column is identical (Finding 11: 9 such rows, none laundering)."""
    return df.dropDuplicates()
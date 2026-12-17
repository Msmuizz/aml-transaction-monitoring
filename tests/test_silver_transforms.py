from datetime import datetime

from aml_transaction_monitoring.pipeline.silver_transforms import parse_timestamp


def test_parse_timestamp(spark):
    df = spark.createDataFrame([("2022/09/01 00:20",)], ["timestamp"])

    result = parse_timestamp(df).collect()[0]["timestamp"]

    assert result == datetime(2022, 9, 1, 0, 20)
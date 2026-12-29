import os
import time

# Set the time zone to UTC BEFORE importing Spark, so tests give the same
# results on every machine (local laptop in UTC+8, CI in UTC).
os.environ["TZ"] = "UTC"
time.tzset()

import pytest
from pyspark.sql import SparkSession


@pytest.fixture(scope="session")
def spark():
    session = (
        SparkSession.builder
        .appName("aml-tests")
        .master("local[1]")
        .config("spark.sql.session.timeZone", "UTC")
        .getOrCreate()
    )
    yield session
    session.stop()
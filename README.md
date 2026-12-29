# AML Transaction Monitoring

An end-to-end PySpark pipeline that processes 5 million bank transactions from IBM's AMLworld dataset through bronze, silver and gold layers to train a model that flags likely money laundering.

## Why this is hard

- **Extreme imbalance:** only 0.10% of transactions are laundering (5,177 of 5,078,345).
- **Accuracy is misleading:** a model that predicts "not laundering" for every transaction would be 99.90% accurate but catch zero criminals, so this project focuses on recall (catching real laundering) while keeping precision (avoiding false alarms) acceptable.
- **Laundering hides in patterns:** schemes like fan-outs and cycles spread money across many accounts, so single transactions often look normal.

## Architecture

| Layer | What happens | Status |
|---|---|---|
| Raw | Original Kaggle files: transactions (CSV), accounts (CSV), laundering patterns (TXT) | ✅ |
| Bronze | Same content in a better format: Parquet, clear column names and explicit types, with automatic checks | ✅ |
| Silver | Clean the data: parse timestamps, remove duplicates, normalise currencies, standardise bank codes across files | ✅ |
| Gold | Build model features, e.g. how many transfers an account makes per day | ⬜ Next |
| Model | Baseline (logistic regression), then gradient boosting, evaluated on recall and precision | ⬜ |

## Progress so far

Bronze layer complete for all three files, each with automatic `assert` checks that stop the pipeline on bad data:

| File | Rows | Size (CSV → Parquet) | Checks |
|---|---|---|---|
| Transactions | 5,078,345 | 454 MB → 126 MB | rows, laundering count, columns, bank-code type and leading zeros |
| Accounts | 518,581 | 33 MB → 13 MB | rows, columns, bank-code type |
| Patterns | 3,209 (370 attempts, 8 pattern types) | n/a (parsed from TXT) | rows, labels, columns, attempts, pattern types, no nulls after casting |

Silver layer complete for transactions: six cleaning steps written as unit-tested functions (pytest, run in CI), applied in a deliberate order and verified on the full data:

| Check | Result |
|---|---|
| Rows (9 exact duplicates removed, none laundering) | 5,078,336 |
| Laundering rows kept | 5,177 (all) |
| Unparsed timestamps | 0 |
| Bank codes with leading zeros | 0 |
| Missing USD amounts (rates derived from the data, 15 currencies) | 0 |

## How to run

**Requirements:** Python 3.11+, Java 21 (for Spark), [uv](https://docs.astral.sh/uv/), and a Kaggle API token.

```bash
# 1. Install dependencies
uv sync

# 2. Download the data and place the files in data/raw/
kaggle datasets download ealtman2019/ibm-transactions-for-anti-money-laundering-aml -f HI-Small_Trans.csv
kaggle datasets download ealtman2019/ibm-transactions-for-anti-money-laundering-aml -f HI-Small_accounts.csv
kaggle datasets download ealtman2019/ibm-transactions-for-anti-money-laundering-aml -f HI-Small_Patterns.txt

# 3. Build the bronze layer
uv run python -m aml_transaction_monitoring.pipeline.bronze
uv run python -m aml_transaction_monitoring.pipeline.bronze_accounts
uv run python -m aml_transaction_monitoring.pipeline.bronze_patterns

# 4. Verify it
uv run python -m aml_transaction_monitoring.pipeline.check_bronze
uv run python -m aml_transaction_monitoring.pipeline.check_bronze_accounts
uv run python -m aml_transaction_monitoring.pipeline.check_bronze_patterns

# 5. Build and verify the silver layer
uv run python -m aml_transaction_monitoring.pipeline.silver
uv run python -m aml_transaction_monitoring.pipeline.check_silver

# 6. Run the unit tests
uv run pytest
```

## Key findings

- **Bank codes are formatted inconsistently, across and within files.** The transactions file pads bank codes with leading zeros (`010`), but the accounts file doesn't (`10`), and transactions even writes the same bank two ways (`010` and `0010`). Verified against the accounts file: all 58 such pairs are the same bank. Silver strips leading zeros so codes match everywhere.
- **Only 62% of laundering transactions have a pattern label.** The patterns file covers 3,209 of the 5,177 laundering transactions, so any per-pattern analysis needs a "no pattern" group for the rest.
- **Exchange rates can be derived from the data.** Cross-currency transfers reveal one fixed rate per currency pair; rates on tiny amounts are distorted by cent rounding, so only transfers worth over 100 USD are used, and rates were confirmed via inverses (e.g. USD → Euro 0.8534, Euro → USD 1.1718).
# EDA: First Look at HI-Small

**Date:** 2026-10-19
**Data:** AMLworld HI-Small (`HI-Small_Trans.csv`, `HI-Small_Patterns.txt`, `HI-Small_accounts.csv`)
**Method:** Command-line inspection (`head`, `wc -l`, `awk`) of the raw files. No cleaning applied yet.

---

### Finding 1: The file has 5,078,345 transactions
- **Evidence:** `wc -l HI-Small_Trans.csv` returns 5,078,346 lines; the first line is the header.
- **Implication:** Any row-count check must subtract the header, or reconciliation will be off by one.
- **Action:** Use 5,078,345 as the expected row count when validating the bronze table.

### Finding 2: Laundering is extremely rare (0.10%)
- **Evidence:** `awk -F, 'NR>1 && $11==1' HI-Small_Trans.csv | wc -l` returns 5,177, which is 0.10% of all transactions (about 1 in 981).
- **Implication (measuring):** A model that predicts "not laundering" for every transaction scores 99.90% accuracy while catching zero laundering, so accuracy cannot tell a useful model from a useless one.
- **Implication (learning):** With only 5,177 positive examples, the model has few laundering cases to learn from, which makes learning their patterns harder.
- **Action:** Evaluate with recall at a fixed alert budget and PR-AUC (Phase 2). Handle imbalance with class weights and threshold tuning (Phase 3).

### Finding 3: Bank codes contain leading zeros
- **Evidence:** `head -5` shows bank codes like `010`, `03208`, `001`.
- **Implication:** If read as numbers, `010` becomes `10` and `001` becomes `1`, silently corrupting the identifiers. Bank codes are labels, not quantities.
- **Action:** Read `From Bank` and `To Bank` as strings in an explicit bronze schema (no `inferSchema`).

### Finding 4: Two columns are both named `Account`
- **Evidence:** The header contains `Account` twice: once after `From Bank`, once after `To Bank`.
- **Implication:** Spark and pandas can't handle two columns with the same name cleanly. The first `Account` is the sender's account and the second is the receiver's, so their meaning would be lost.
- **Action:** Rename them to `from_account` and `to_account` in the bronze step.

### Finding 5: Self-transfers are common (11.7%)
- **Evidence:** `awk -F, 'NR>1 && $3==$5' HI-Small_Trans.csv | wc -l` returns 595,391 (11.7%). Sample rows show these are mostly `Reinvestment`.
- **Implication:** In 11.7% of transactions the sender and receiver account have the same value (money moving within one account). In the other 88% they differ, so the two Account columns are different fields, not duplicates.
- **Action:** Keep both columns. Consider an `is_self_transfer` flag as a feature in Phase 3.

### Finding 6: Cross-currency transactions exist (1.4%)
- **Evidence:** `awk -F, 'NR>1 && $7!=$9' HI-Small_Trans.csv | wc -l` returns 72,170 (1.4%).
- **Implication:** When the payment and receiving currencies differ, `Amount Paid` and `Amount Received` differ too, so the two amount columns are not duplicates. Amounts in different currencies also can't be compared directly (100 Yen is not 100 US Dollars).
- **Action:** Keep both amount and currency columns in bronze. Decide in silver how to compare amounts across currencies (e.g. convert to one currency), and record it as a decision record.

### Finding 7: Timestamps are unsorted and have no seconds
- **Evidence:** In `head -5`, row 1 is `2022/09/01 00:20` but row 3 is `2022/09/01 00:00`. The format is `yyyy/MM/dd HH:mm`.
- **Implication:** If I assume the file is in time order, a time-based split ("first 80% of rows = train") would mix future transactions into training, which is data leakage. Without seconds, several transactions can share the exact same timestamp.
- **Action:** Parse timestamps with the exact format `yyyy/MM/dd HH:mm`. Never rely on file order; split and sort by the parsed timestamp explicitly.

### Finding 8: The Patterns file groups laundering by typology
- **Evidence:** Blocks start with `BEGIN LAUNDERING ATTEMPT - <TYPE>` and end with `END LAUNDERING ATTEMPT - <TYPE>`. The first block is a FAN-OUT where account `800737690` sends to 16 different accounts over 4 days.
- **Implication:** A fan-out is when one account quickly sends money out to many different accounts, spreading the funds to make them harder to trace. The typology labels let me measure which laundering types my model catches and misses.
- **Action:** Use the Patterns file for per-typology error analysis in Phase 3.

## Finding 9: Bank codes are formatted differently across files
- Transactions file pads bank codes with leading zeros (`010`, `002845`); accounts file does not (`10`).
- Proof: account `803500540` is bank `010` in transactions but bank `10` in accounts.
- Impact: matching files on bank code would silently fail (`"010"` ≠ `"10"`).
- Decision: bronze keeps both formats unchanged (bank codes as strings); silver makes them consistent.

## Finding 10: Patterns file structure and coverage
- Not a plain CSV: groups of transactions between `BEGIN LAUNDERING ATTEMPT - <TYPE>` and `END LAUNDERING ATTEMPT` lines, separated by blank lines. No header row.
- Transaction rows use the same 11-column format as the transactions file, all labelled 1.
- 370 attempts across 8 pattern types: FAN-OUT 48, FAN-IN 40, CYCLE 54, GATHER-SCATTER 51, BIPARTITE 49, SCATTER-GATHER 44, STACK 43, RANDOM 41.
- 3,209 transaction rows vs 5,177 laundering rows in the transactions file: only about 62% of positives have a pattern type.
- Not yet verified: whether every patterns row also appears in the transactions file.
- Impact: Spark's CSV reader can't read this file directly, so it needs a line-by-line parser. Any per-pattern analysis must include a "no pattern" group for the remaining positives.

## Finding 11: Exact duplicate transactions
- 9 exact duplicate rows (every column identical) out of 5,078,345: 9 groups, each appearing twice.
- All 9 have is_laundering = 0.
- All involve tiny Bitcoin amounts (e.g. 0.000008 BTC), mostly in pairs: a conversion into Bitcoin between near-identical accounts (e.g. 800C927C1 → 800C927C0), then an onward Bitcoin transfer. Likely simulator artefacts, not structuring (not proven).
- Decision: silver removes the 9 extra copies. No laundering rows are affected, and exact copies add no information.
- Script: scripts/investigate_duplicates.py

## Finding 12: Bank codes are inconsistent within the transactions file too
- Stripping leading zeros reduces distinct bank codes from 30,528 to 30,470: 58 collisions.
- Every collision is two padded spellings of one code (e.g. `010` and `0010`, `0220` and `00220`); no unpadded code like `10` appears in transactions.
- Verified against the accounts file: for all 58 collision groups, both spellings map to the same bank_id and bank_name (e.g. `010` and `0010` → 10, National Bank of Laramie). 0 conflicts; all 58 groups covered. No code becomes empty after stripping.
- Decision: silver strips leading zeros from from_bank and to_bank. This both matches the accounts format (Finding 9) and merges same-bank spellings correctly.
- Limitation: the referee check used sender accounts (from_bank/from_account); all 58 groups were covered that way.
- Script: scripts/investigate_bank_codes.py

## Finding 13: Exchange rates can be derived from the data
- 15 currencies; 72,170 cross-currency transfers (about 1.4%) reveal exchange rates (amount_received ÷ amount_paid).
- The simulator uses one fixed rate per currency pair. Rates on tiny amounts vary widely (e.g. USD → Euro 0.667–1.0) because of cent rounding; restricting to transfers worth > 100 USD gives tight ranges (USD → Euro 0.85332–0.85348).
- Rates verified independently via inverses: USD → Euro 0.8534 and Euro → USD 1.1718 (1 ÷ 0.8534 = 1.1718); Bitcoin → USD ≈ 11,882 from 3 transfers, confirmed by 25 USD → Bitcoin transfers (1 ÷ 0.00008416 = 11,882).
- A threshold of "> 100 units paid" wrongly excluded Bitcoin (100 BTC ≈ 1.2M USD) and was loose for Yen (100 Yen ≈ 0.95 USD). Measuring the threshold in USD (amount_received > 100 on transfers into USD) fixed both: all 14 non-USD currencies have a tight rate to USD.
- Decision: silver converts amounts to USD using one derived rate per currency (from transfers into USD worth > 100 USD).
- Script: scripts/investigate_currencies.py

## Open questions (to investigate later)
- What other typologies appear in the Patterns file besides FAN-OUT and CYCLE?
- Are there transactions with very small amounts (e.g. `0.01`)? Are they meaningful or noise?
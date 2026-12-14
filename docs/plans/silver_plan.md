# Silver Step Plan

## 1. Purpose
Silver cleans and standardises the bronze data, so the data is trustworthy for features and modelling. Unlike bronze, silver may change values and remove rows, but only with a recorded reason.

## 2. Input
- data/bronze/transactions, data/bronze/accounts, data/bronze/patterns

## 3. Tasks and decisions
1. **Timestamps:** convert `timestamp` text into a real date-time (Finding 7, DR-002).
2. **Duplicates:** count exact duplicates and compare their labels BEFORE deciding. Repeated identical transfers may be structuring, so they must not be dropped blindly.
3. **Bank codes:** strip leading zeros in transactions to match accounts (Finding 9). First verify stripping never merges two different codes.
4. **Currencies:** derive exchange rates from cross-currency rows (amount_received ÷ amount_paid), check they are consistent, then add USD amounts. The dataset is synthetic, so real-world rates would not match.
5. **Self-transfers:** keep them and add an `is_self_transfer` flag (Finding 5).

## 4. Principle
When unsure, keep the data and add information. Never delete what cannot be recovered.

## 5. Investigations to run first
- How many exact duplicate rows exist, and do their labels agree?
- Does stripping zeros ever map two different transactions bank codes to the same value?
- Are the derived exchange rates consistent across rows?

## 6. Checks (to be defined after investigations)

## 7. Open questions
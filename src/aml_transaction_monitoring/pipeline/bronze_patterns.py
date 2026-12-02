raw_path = "data/raw/HI-Small_Patterns.txt"

attempt_id = 0
pattern_type = None
rows = []                                             # NEW: empty list to collect rows

with open(raw_path) as f:
    for line in f:                                    # CHANGED: no more i / enumerate
        line = line.strip()

        if line == "":
            continue                                  # CHANGED: skip blank lines
        elif line.startswith("BEGIN"):
            attempt_id += 1
            pattern_type = line.split(" - ", 1)[1].split(":")[0]
        elif line.startswith("END"):
            continue                                  # CHANGED: skip END lines
        else:
            parts = line.split(",")
            assert len(parts) == 11, f"Unexpected line: {line}"
            rows.append(parts + [attempt_id, pattern_type])

print("Rows parsed:", len(rows))
print("Attempts:", attempt_id)
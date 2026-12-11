def parse_patterns(path):
    attempt_id = 0
    pattern_type = None
    rows = []

    with open(path) as f:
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

    return rows
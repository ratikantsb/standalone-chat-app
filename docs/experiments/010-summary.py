"""Validate a complete JSONL run and summarize remote DOM delivery."""
import json
import sys
from pathlib import Path
from statistics import median

source = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("010-measured.jsonl")
setup, *windows, final = map(json.loads, source.read_text(encoding="utf-8-sig").splitlines())
assert len(windows) == 8 and setup["duration"] == 10000
sequence = 0
samples = {1000: [], 2000: []}
missing = duplicates = 0
for number, window in enumerate(windows, 1):
    ms = window["ms"]
    assert window["number"] == number and not window["hidden"]
    assert ms == [1000, 2000, 2000, 1000][(number - 1) // 2]
    assert window["active"] == (number % 2 == 0)
    assert len(window["polls"]) == 2
    for polls in window["polls"]:
        assert polls and all(0 <= start < setup["duration"] and end >= start and status == 200
                             for start, end, status in polls)
        assert all(a[1] <= b[0] for a, b in zip(polls, polls[1:]))
    expected = setup["offsets"] if window["active"] else []
    assert [p["offset"] for p in window["pairs"]] == expected
    delays = []
    for pair in window["pairs"]:
        sequence += 1
        assert abs(pair["sent"] - pair["offset"]) < 100
        assert all(int(value) == sequence for value in pair["ids"])
        if not pair["rendered"]:
            missing += 1
            continue
        duplicates += len(pair["rendered"]) - 1
        delay = round(pair["rendered"][0] - pair["sent"], 1)
        assert delay >= 0
        delays.append(delay)
    samples[ms].extend(delays)
    print(number, ms, [len(p) for p in window["polls"]], delays)
assert final["accepted"] == final["last"] == sequence
print("Accepted", sequence, "missing", missing, "duplicates", duplicates)
for ms, values in samples.items():
    if values:
        print(ms, "min/median/max", min(values), median(values), max(values))

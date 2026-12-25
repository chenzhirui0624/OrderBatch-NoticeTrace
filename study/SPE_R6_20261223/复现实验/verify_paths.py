"""Check the strata and the influence of individual bibliographic paths with stdlib only."""

import csv
import statistics
import sys
from collections import defaultdict
from hashlib import sha256
from io import StringIO
from pathlib import Path
from zipfile import ZipFile


def main():
    where = Path(__file__).resolve().parent
    arch = where / "NoticeTrace-SPE-R5-offline.zip"
    if len(sys.argv) > 1:
        arch = Path(sys.argv[1])
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    if (
        sha256(arch.read_bytes()).hexdigest()
        != "fb730fbe1736221941a8ea865c679c6a238f290b291567eeb644ed0b17b24cc7"
    ):
        raise ValueError(
            "Unexpected offline ZIP. This checker reads the issued archive only."
        )
    with ZipFile(arch) as doc:

        def load(name):
            return list(
                csv.DictReader(
                    StringIO(doc.read("NoticeTrace-SPE-R5/" + name).decode("utf-8-sig"))
                )
            )

        ties = load("Prices/results/ties.csv")
        states = load("Prices/results/states.csv")
        ref = load("OrderBatch/results/wire.csv")
        releases = [
            r for r in load("OrderBatch/results/transfer.csv") if r["primary"] == "1"
        ]
    assert (
        len(releases) == 219 and len(ref) == 1002 and len(states) == len(ties) == 1221
    )
    assert [r["source"] for r in states[:219]] == [r["project"] for r in releases]
    assert all(
        p["source"] == q["service"]
        and p["series"] == q["source"]
        and p["depth"] == q["depth"]
        and p["version"] == q["step"]
        and p["overlap"] == q["overlap"]
        and p["count_bytes"] == q["unit_bytes"]
        and p["count_calls"] == q["unit_calls"]
        for p, q in zip(ties[219:], ref, strict=True)
    )
    assert all(
        p["overlap"] == q["count_overlap"]
        and p["count_bytes"] == q["count_volume"]
        and p["count_calls"] == q["count_calls"]
        for p, q in zip(ties[:219], releases, strict=True)
    )
    for x, y in zip(ties, states, strict=True):
        assert x["item"] == y["item"] and x["overlap"] == y["overlap"]
        for k in ["calls", "groups"]:
            assert x["count_" + k] == x["fixed_" + k]
        assert (
            int(y["minimum"])
            <= int(y["least_volume_at_calls"])
            <= int(x["fixed_bytes"])
            <= int(x["count_bytes"])
        )
    print(
        "Separate input families. Fields are lists, lower volume at fixed counts, and volume saved."
    )
    totals = []
    for k, rr in [("Targets", ties[219:]), ("Releases", ties[:219])]:
        for z in ("1", "0"):
            d = [
                int(i["count_bytes"]) - int(i["fixed_bytes"])
                for i in rr
                if i["overlap"] == z
            ]
            obs = (len(d), sum(x > 0 for x in d), sum(d))
            if k == "Releases":
                obs = obs[:2]
            print(k, "overlap", z, obs)
            totals.append(obs)
    assert totals == [(536, 265, 90044), (466, 75, 32319), (126, 22), (93, 0)]
    observed = []
    for key in ["count", "fixed", "own"]:
        s = [
            (q["project"], q["version"], int(q[key + "_repairs"]))
            for q in releases
            if int(q[key + "_repairs"])
        ]
        print("Crossing replacements on primary releases", key, s)
        observed.append(len(s))
    assert observed == [3, 0, 0]
    assert [q["project"] for q in releases if int(q["count_repairs"])] == [
        "pytest",
        "pytest",
        "tz",
    ]
    runs = defaultdict(list)
    for r in ties[219:]:
        runs[r["series"], r["source"], int(r["depth"])].append(r)
    assert len(runs) == 18
    for field in ("calls", "bytes"):
        diffs = {}
        for key, history in runs.items():
            assert [int(r["version"]) for r in history] == list(range(len(history)))
            diffs[key] = sum(
                int(r["own_" + field]) - int(r["count_" + field]) for r in history
            )
        d = list(diffs.values())
        total = sum(d)
        parts = (sum(x < 0 for x in d), d.count(0), sum(x > 0 for x in d))
        loo = [total - q for q in d]
        print(
            "New minus Count",
            field,
            "total",
            total,
            "median",
            statistics.median(d),
            "lower/same/higher",
            parts,
            "range dropping one path at a time",
            (min(loo), max(loo)),
        )
        assert (parts, total, min(loo), max(loo)) == (
            ((4, 5, 9), 225, 103, 249)
            if field == "calls"
            else ((10, 0, 8), 103628, 15202, 147268)
        )
        for factor in range(3):
            each = {
                v: sum(x for key, x in diffs.items() if key[factor] == v)
                for v in dict.fromkeys(k[factor] for k in diffs)
            }
            print("Subtotals", each)
            assert sum(each.values()) == total
    print("All checks passed. Reused inputs are dependent.")


if __name__ == "__main__":
    main()

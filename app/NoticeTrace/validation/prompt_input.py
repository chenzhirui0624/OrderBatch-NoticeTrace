"""Read the public anonymous table without exporting manuscript IDs or decisions.

Source: Ursić et al., OSF https://osf.io/mw3uh/, 22 January 2026 TSV.
Use an empty output directory. The projections are CC BY-SA 4.0. The program never
sends data and does not retrieve a source file. See docs/editorial-prompts.md.
"""

import argparse
import csv
import io
from collections import Counter
from hashlib import sha256
from pathlib import Path

from noticetrace.collect import doi

OUT = Path(__file__).resolve().parents[1] / "examples" / "prompts"
DIGEST = "c84d117285963fb5ea63f2756ee6cf9043160b513e51d852c2360fde79c21c18"
COLUMNS = ("article_doi", "notice_doi")
KEYS = ("corrected_ref_doi", "doi_to_correction")
DECISION = ("authors_decision", "researchers_decision_1", "researchers_decision_2")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def project(path):
    data = path.read_bytes()
    require(sha256(data).hexdigest() == DIGEST, "Expected the OSF 7wn43 TSV (22 January 2026)")
    # The file is an Excel text export. Only ASCII fields are used.
    f = csv.DictReader(io.StringIO(data.decode("latin-1"), newline=""), delimiter="\t")
    require(set(KEYS + DECISION) <= set(f.fieldnames or []), "Input columns changed")
    counted, exclusions, outcomes = Counter(), Counter(), Counter()
    changes = []
    for row in f:
        if not any((v or "").strip() for v in row.values()):
            continue
        a, n = (doi(row[k]) for k in KEYS)
        decisions = tuple(row[k].strip() for k in DECISION)
        outcomes[decisions] += 1
        require(a, "Missing article identifier")
        if not n or a == n:
            exclusions["no_notice_doi" if not n else "self_pair"] += 1
            require(decisions[0] == "1", "Unexpected source change in excluded rows")
            continue
        counted[a, n] += 1
        if decisions[0] in {"2", "3"}:
            changes.append((a, n))
    require(
        outcomes == {("1",) * 3: 228, ("2",) * 3: 1, ("3",) * 3: 1},
        "Different published decision distribution",
    )
    require(exclusions == {"no_notice_doi": 1, "self_pair": 1}, "Eligibility changed")
    require(len(counted) == 196 and sum(counted.values()) == 228, "Unexpected pair counts")
    require(len({p[0] for p in counted}) == 186, "Unexpected article count")
    return counted, changes


def output(counted, dest):
    dest.mkdir(parents=True, exist_ok=True)
    with (dest / "origins.txt").open("x", newline="", encoding="utf-8") as f:
        for a in sorted({a for a, n in counted}):
            f.write(a + "\n")
    for name in ["reference", "frequencies"]:
        with (dest / (name + ".csv")).open("x", encoding="utf-8", newline="") as fp:
            w = csv.writer(fp, lineterminator="\n")
            w.writerow(COLUMNS if name == "reference" else (*COLUMNS, "source_rows"))
            for p, n in sorted(counted.items()):
                w.writerow(p if name == "reference" else (*p, n))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("tsv", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    data, _ = project(args.tsv)
    output(data, args.out)
    print(
        "230 populated rows, 2 excluded, 228 eligible, 196 distinct pairs, 186 article identifiers."
    )

"""Independent SQL formulation over the frozen records.

This uses no NoticeTrace or third-party functions. It inspects the seed DOIs,
Crossref arrays and MED fields, prior to consulting the saved discovery rows.
No fresh queries. A post hoc analysis of what a per-paper cap removes is also
returned. These are bookkeeping counts, not timing data or human judgements.
"""

import argparse
import csv
import json
import sqlite3
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
INPUT = HERE.parent / "examples"
EXPECTED = HERE / "sql_totals.json"
FRAMES = ("calendar_discovery", "publisher", "communication", "cohort", "visibility")
SETUP = """
CREATE TABLE seed (a TEXT PRIMARY KEY);
CREATE TABLE cr (a TEXT, pos INTEGER, kind TEXT, b TEXT, PRIMARY KEY(a,pos));
CREATE TABLE med (id TEXT PRIMARY KEY, x TEXT);
CREATE TABLE edge (id TEXT, source TEXT, kind TEXT, other TEXT);
CREATE TABLE ref (a TEXT PRIMARY KEY, b TEXT);
CREATE INDEX med_doi ON med(x);
CREATE INDEX edge_id ON edge(id);
CREATE TEMP TABLE direct AS
  SELECT a,b,min(pos) AS first_pos,max(pos) AS last_pos
  FROM seed JOIN cr USING(a)
  WHERE lower(kind) IN ('correction','erratum','corrigendum')
    AND b <> a AND b <> ''
  GROUP BY a,b;
CREATE TEMP TABLE via_med AS
  WITH one AS (
   SELECT a,min(id) AS id FROM seed JOIN med ON med.x = a
   GROUP BY a HAVING count(*)=1)
  SELECT DISTINCT a,m.x AS b
  FROM one JOIN edge AS e USING(id) JOIN med AS m ON e.other=m.id
  WHERE e.source='MED' AND e.kind='Erratum in'
    AND m.x <> a AND m.x <> '';
CREATE TEMP TABLE combined AS
  SELECT a,b FROM direct UNION SELECT a,b FROM via_med;
CREATE TEMP TABLE ordered AS
  SELECT a, b, first_pos, last_pos,
    (SELECT count(*) FROM direct AS m WHERE m.a = d.a AND m.first_pos <= d.first_pos) AS pos,
    (SELECT count(*) FROM direct AS m WHERE m.a = d.a AND m.last_pos >= d.last_pos) AS rev,
    (SELECT count(*) FROM direct AS m WHERE m.a = d.a) AS n
  FROM direct AS d;
"""


def require(value, message):
    if not value:
        raise ValueError(message)


def load(f):
    return json.loads(f.read_text(encoding="utf-8"))


def normalize(value):
    # Already URL-decoded in this input format. Reject unexpected formats.
    val = (value or "").strip().lower()
    if val and not (val.startswith("10.") and "/" in val and not any(c.isspace() for c in val)):
        raise ValueError("Outside the scope of this snapshot check: " + val)
    return val


def audit(path, totals, budget, choices, *, mismatches=None):
    snapshot = load(path)
    label = path.relative_to(INPUT).as_posix()
    frame = path.parent.name
    conn = sqlite3.connect(":memory:")
    setup, query = SETUP.split("CREATE TEMP TABLE direct AS")
    conn.executescript(setup)
    conn.executemany(
        "INSERT INTO seed VALUES (?)", [(r["article_doi"],) for r in snapshot["seeds"]]
    )
    wanted = {a for (a,) in conn.execute("SELECT a FROM seed")}
    for a, record in snapshot["crossref"].items():
        if a not in wanted:
            continue
        if record.get("status") != 200:
            continue
        # A different returned DOI leaves only a response receipt in this projection.
        # Accept such a 200 only for an explicitly documented, digest-matched exception.
        if mismatches and a in mismatches:
            proof = mismatches[a]
            require(
                proof.get("digest")
                and proof["digest"] == record.get("sha256")
                and proof["status"] == 200
                and proof["returned"]
                and normalize(proof["returned"]) != a
                and not set(record).intersection(("DOI", "updated-by", "update-to")),
                a,
            )
            continue
        require(normalize(record.get("DOI")) == a, a)
        conn.executemany(
            "INSERT INTO cr VALUES (?,?,?,?)",
            [
                (a, i, r.get("type"), normalize(r.get("DOI")))
                for i, r in enumerate(record["updated-by"], 1)
            ],
        )
    for k, record in snapshot["med"].items():
        require(str(record["pmid"]) == k, k)
        conn.execute("INSERT INTO med VALUES (?,?)", (k, normalize(record.get("doi"))))
        conn.executemany(
            "INSERT INTO edge VALUES (?,?,?,?)",
            [(k, r.get("source"), r.get("type"), r.get("id")) for r in record["relations"]],
        )
    conn.executescript("CREATE TEMP TABLE direct AS" + query)
    expected = [
        (r["article_doi"], r["notice_doi"], route)
        for r in snapshot["discovery"]
        for route in r["via"]
    ]
    observed = list(
        conn.execute("SELECT a,b,'Crossref' FROM direct UNION ALL SELECT a,b,'MED' FROM via_med")
    )
    require(
        Counter(observed) == Counter(expected),
        (
            label,
            list((Counter(observed) - Counter(expected)).elements())[:4],
            list((Counter(expected) - Counter(observed)).elements())[:4],
        ),
    )

    def count(sql):
        return conn.execute(sql).fetchone()[0] or 0

    totals[label] = dict(
        queries=count("SELECT count(*) FROM seed"),
        crossref=count("SELECT count(*) FROM direct"),
        med=count("SELECT count(*) FROM via_med"),
        union=count("SELECT count(*) FROM combined"),
    )
    if frame in FRAMES:
        with (path.parent / "reference.csv").open(encoding="utf-8-sig", newline="") as fp:
            conn.executemany(
                "INSERT INTO ref VALUES(?,?)",
                [(r["article_doi"], r["notice_doi"]) for r in csv.DictReader(fp)],
            )
        require(
            count("SELECT count(*) FROM ref LEFT JOIN seed USING(a) WHERE seed.a IS NULL") == 0,
            frame,
        )
        # The comparator component need not generally select a valid non-self DOI.
        # On these specific arrays, check equivalence rather than assuming it.
        original = dict(conn.execute("SELECT a,b FROM ordered WHERE pos=1"))
        require(
            original == choices[frame],
            "First accepted distinct target disagrees with stored classifier in " + frame,
        )
        if frame == "visibility":
            rev = dict(conn.execute("SELECT a,b FROM ordered WHERE rev=1"))
            require(rev == load(HERE / "visibility_comparator.json")["reverse"], "Reversal")
        rows = []
        for k in range(1, count("SELECT max(n) FROM ordered") + 1):
            q = """SELECT count(*), sum(CASE WHEN pos<=? THEN 1 ELSE 0 END),
                   sum(CASE WHEN pos<=? AND ref.b IS NOT NULL THEN 1 ELSE 0 END),
                   sum(CASE WHEN rev<=? AND ref.b IS NOT NULL THEN 1 ELSE 0 END)
                   FROM ordered AS o LEFT JOIN ref USING(a,b)"""
            _, work, hits, back = conn.execute(q, (k, k, k)).fetchone()
            rows.append(dict(cap=k, candidates=work, received=hits, reversed=back))
        budget[frame] = dict(
            reference=count("SELECT count(*) FROM ref"),
            limits=rows,
            combined=count("SELECT count(*) FROM combined JOIN ref USING(a,b)"),
            med=count("SELECT count(*) FROM via_med JOIN ref USING(a,b)"),
        )
    conn.close()


def compute():
    totals, budget = {}, {}
    choices = load(HERE / "citecheck_projection.json")["correction_outputs"]
    choices["visibility"] = load(HERE / "visibility_comparator.json")["original"]
    for path in sorted(INPUT.glob("**/*follow.json")):
        audit(path, totals, budget, choices)
    aggregate = {
        k: sum(g[k] for g in totals.values()) for k in ("queries", "crossref", "med", "union")
    }
    require(set(budget) == set(FRAMES), "Missing comparisons")
    return dict(snapshots=totals, sum_including_repeated_inputs=aggregate, budget=budget)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=Path, help="write a new CSV with the per-paper limits")
    parser.add_argument(
        "--initialize",
        action="store_true",
        help="create a new reference file without overwriting one",
    )
    args = parser.parse_args()
    result = compute()
    if args.initialize:
        with EXPECTED.open("x", encoding="utf-8") as f:
            f.write(json.dumps(result, sort_keys=True, indent=2) + "\n")
    require(load(EXPECTED) == result, "Deterministic comparison failed")
    if args.rows:
        with args.rows.open("x", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(
                ("frame", "references", "limit", "candidate_pairs", "exact", "exact_reversed")
            )
            for frame in FRAMES:
                data = result["budget"][frame]
                for row in data["limits"]:
                    writer.writerow(
                        (
                            frame,
                            data["reference"],
                            row["cap"],
                            row["candidates"],
                            row["received"],
                            row["reversed"],
                        )
                    )
    print(json.dumps(result, sort_keys=True))

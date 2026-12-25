"""Post hoc reversal of the stored updated-by arrays. No new web observations."""

import json
import sys
from pathlib import Path

from compare_citecheck import COMMIT, EX, FRAMES, inputs, load_classifier, readout

from noticetrace.follow import article_candidates

HERE = Path(__file__).resolve().parent
RAW = HERE / "reversed_readout.json"


def frames():
    for key in FRAMES:
        snap, refs, rows = inputs(key)
        yield key, snap, refs, rows
    d = json.loads((EX / "news/follow.json").read_text(encoding="utf-8"))
    a = d["seeds"][0]["article_doi"]
    record = d["crossref"][a]
    yield "news", d, set(map(tuple, d["pairs"])), {a: {k: record[k] for k in ["DOI", "updated-by"]}}


def reverse(rows):
    return {
        k: {"DOI": r["DOI"], "updated-by": list(reversed(r["updated-by"]))} for k, r in rows.items()
    }


def generate(folder):
    check = load_classifier(folder)
    data = {}
    for name, snap, refs, rows in frames():
        original = readout(check, rows)
        if name == "news":
            data["case"] = original
        else:
            known = json.loads((HERE / "citecheck_projection.json").read_text(encoding="utf-8"))
            if original != known["correction_outputs"][name]:
                raise ValueError("Different original result")
        after = readout(check, reverse(rows))
        if set(original) != set(after):
            raise ValueError("Different alert keys")
        data[name] = {k: v for k, v in after.items() if v != original[k]}
    return {"commit": COMMIT, "changed": data}


def verify_order():
    before = json.loads((HERE / "citecheck_projection.json").read_text(encoding="utf-8"))
    result = json.loads(RAW.read_text(encoding="utf-8"))
    if result["commit"] != before["commit"] or result["commit"] != COMMIT:
        raise ValueError("Different component")
    data = result["changed"]
    summary = {}
    out = []
    for name, snap, refs, rows in frames():
        normal = before["correction_outputs"][name] if name != "news" else data["case"]
        changed = data[name]
        if not set(changed) <= set(normal):
            raise ValueError("Extra alerts")
        new = {**normal, **changed}

        def nt(group):
            return {
                r["article_doi"]: r["target_dois"]
                for r in article_candidates(
                    sorted(group), {}, {k: dict(v, status=200) for k, v in group.items()}
                )
                if r["target_dois"]
            }

        targets = nt(rows)
        if targets != nt(reverse(rows)) or set(targets) != set(normal):
            raise ValueError("Target sets changed or alert keys differ")
        transitions = {k: 0 for k in ["kept", "gain", "loss", "neither"]}
        for a in sorted(targets):
            if (
                new[a] not in targets[a]
                or normal[a] not in targets[a]
                or (a in changed) != (normal[a] != new[a])
            ):
                raise ValueError("Unexpected comparator outputs")
            if len(targets[a]) > 1:
                u, v = (a, normal[a]) in refs, (a, new[a]) in refs
                key = "kept" if u and v else "loss" if u else "gain" if v else "neither"
                transitions[key] += 1
                out.append(
                    dict(
                        transition=key,
                        collection=name,
                        article=a,
                        as_received=normal[a],
                        reversed=new[a],
                        all_targets=" | ".join(targets[a]),
                        change=int(normal[a] != new[a]),
                    )
                )
        summary[name] = dict(
            transitions=transitions,
            alerted=len(targets),
            multiple=sum(len(g) > 1 for g in targets.values()),
            changed=len(changed),
            as_received=len(refs & set(normal.items())),
            reversed=len(refs & set(new.items())),
            all_reference=sum(n in targets.get(a, []) for a, n in refs),
        )
    return summary, out


if __name__ == "__main__":
    if len(sys.argv) > 1:
        actual = generate(Path(sys.argv[1]))
        if not RAW.exists():
            RAW.write_text(
                json.dumps(actual, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
        if actual != json.loads(RAW.read_text(encoding="utf-8")):
            raise ValueError("Output drift")
    print(verify_order()[0])
    print(verify_order()[1][-1])

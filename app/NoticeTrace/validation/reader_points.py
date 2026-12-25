"""Send the stored points to the macOS PDFKit helper on the same local files."""

import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path

from line_inputs import EX, documents, filename


def observations():
    for n in (74, 334):
        lines = json.loads((EX / f"lines_{n}.json").read_text(encoding="utf-8"))
        next_box = {(r["file"], r["word"]): r["box"] for r in lines["records"]}
        for d in documents(n)["documents"]:
            for i, w in enumerate(d["words"], 1):
                if w["doi"] == d["document_doi"]:
                    continue
                yield n, d, i, 1, w["box"]
                extra = next_box.get((d["file"], i))
                if extra:
                    yield n, d, i, 2, extra


def points(folder):
    seen = set()
    for _, d, i, part, (x, y, u, v) in observations():
        f = filename(folder, d)
        if f not in seen:
            if sha256(f.read_bytes()).hexdigest() != d["sha256"]:
                raise ValueError("Not the same file")
            seen.add(f)
        yield dict(
            file=d["file"],
            local=str(f.resolve()),
            index=i,
            segment=part,
            x=(x + u) / 2,
            y=(y + v) / 2,
        )


def main():
    opts = argparse.ArgumentParser(description=__doc__)
    opts.add_argument("folder", type=Path)
    opts.add_argument("reader", type=Path)
    opts.add_argument("--out", type=Path, required=True)
    args = opts.parse_args()
    records = list(points(args.folder))
    job = subprocess.run(
        [str(args.reader.resolve())],
        input=json.dumps(records).encode(),
        stdout=subprocess.PIPE,
        check=True,
    )
    got = json.loads(job.stdout)
    assert len(got) == len(records)
    for a, b in zip(got, records):
        assert all(a[k] == b[k] for k in ("file", "index", "segment"))
    with args.out.open("x", encoding="utf-8") as out:
        json.dump(got, out, indent=2, sort_keys=True)
        out.write("\n")
    print(len(got), "points read")


if __name__ == "__main__":
    main()

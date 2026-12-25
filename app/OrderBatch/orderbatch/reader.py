"""Read one line range from an ordergz output, counting lines from zero."""

import argparse
import bisect
import csv
import gzip
import sys
from pathlib import Path


def lines(path, first, stop):
    """Return original bytes for the half-open interval [first,stop)."""
    if type(first) is not int or type(stop) is not int:
        raise TypeError("line bounds must be integers")
    path = Path(path)
    raw = [0]
    position = [0]
    line = [0]
    with path.with_suffix(".csv").open(encoding="ascii", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != ["end_line", "end_raw", "end_gzip"]:
            raise ValueError("expected an ordergz index header")
        for fields in reader:
            if (
                None in fields
                or None in fields.values()
                or (len(line) > 1 and line[-1] == 0)
            ):
                raise ValueError("invalid index row")
            a = int(fields["end_line"])
            b = int(fields["end_raw"])
            c = int(fields["end_gzip"])
            if a < 0 or b < 0 or c <= position[-1]:
                raise ValueError("invalid .csv offset")
            if (a <= line[-1] or b <= raw[-1]) and not (len(line) == 1 and a == b == 0):
                raise ValueError("unsorted .csv offset")
            raw.append(b)
            position.append(c)
            line.append(a)
    if len(line) < 2 or position[-1] != path.stat().st_size:
        raise ValueError("inconsistent index length")
    if not 0 <= first <= stop <= line[-1]:
        raise IndexError("line range outside archive")
    if first == stop:
        return b""
    parts = []
    i = bisect.bisect_right(line, first) - 1
    with path.open("rb") as f:
        f.seek(position[i])
        while line[i] < stop:
            buf = gzip.decompress(f.read(position[i + 1] - position[i]))
            if len(buf) != raw[i + 1] - raw[i]:
                raise ValueError("member size does not match index")
            one = buf.split(b"\n")
            records = [v + b"\n" for v in one[:-1]]
            if one[-1]:
                if i + 1 < len(line) - 1:
                    raise ValueError("member ends inside a record")
                records.append(one[-1])
            if len(records) != line[i + 1] - line[i]:
                raise ValueError("member line count does not match index")
            parts.extend(records[max(0, first - line[i]) : stop - line[i]])
            i += 1
    return b"".join(parts)


def main():
    """Write the requested bytes to standard output."""
    args = argparse.ArgumentParser()
    args.add_argument("archive", type=Path)
    args.add_argument("first", type=int)
    args.add_argument("stop", type=int)
    parsed = args.parse_args()
    sys.stdout.buffer.write(lines(parsed.archive, parsed.first, parsed.stop))


if __name__ == "__main__":
    main()

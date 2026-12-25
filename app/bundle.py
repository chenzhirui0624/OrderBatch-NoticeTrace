"""Create a small, relocatable, source-only build of the local demo."""

from __future__ import annotations

import hashlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent.parent
PATTERNS = [
    "01_启动本地演示.command",
    "start.sh",
    "start.cmd",
    "app/.dockerignore",
    "app/Dockerfile",
    "app/run.py",
    "app/server.py",
    "app/planner.py",
    "app/ui/index.html",
    "app/ui/style.css",
    "app/ui/app.js",
    "app/samples/overlap.json",
    "app/samples/threshold.json",
    "app/samples/repeated.json",
    "app/OrderBatch/orderbatch/*.py",
    "app/OrderBatch/docs/model.md",
    "app/NoticeTrace/src/noticetrace/*.py",
    "app/NoticeTrace/THIRD_PARTY.txt",
    "app/NoticeTrace/LICENSE.txt",
    "app/NoticeTrace/examples/archive/*.csv",
    "app/NoticeTrace/examples/archive/*.json",
    "app/NoticeTrace/examples/news/items.csv",
    "app/NoticeTrace/examples/news/events.csv",
    "app/NoticeTrace/examples/news/follow.json",
    "app/NoticeTrace/examples/news/values.csv",
    "app/NoticeTrace/examples/news/origins.txt",
    "app/NoticeTrace/examples/passages/starter_*.csv",
    "app/NoticeTrace/examples/passages/NOTICE.txt",
]


def export(dst):
    entries = {}
    for pattern in PATTERNS:
        paths = sorted(ROOT.glob(pattern))
        if not paths:
            raise ValueError(f"缺少 {pattern}")
        for path in paths:
            if (
                not path.is_file()
                or path.is_symlink()
                or not path.resolve().is_relative_to(ROOT)
            ):
                raise ValueError(f"非法路径 {path}")
            name = path.relative_to(ROOT).as_posix()
            entries[name] = path.read_bytes()
    entries["README.md"] = (ROOT / "03_精简部署说明.md").read_bytes()
    entries["SHA256SUMS.txt"] = "".join(
        f"{hashlib.sha256(data).hexdigest()}  {name}\n"
        for name, data in sorted(entries.items())
    ).encode("utf-8")
    with ZipFile(dst, "x", compression=ZIP_DEFLATED, compresslevel=7) as z:
        for name, blob in sorted(entries.items()):
            info = ZipInfo("OrderBatch-Local/" + name, (2026, 12, 25, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (
                0o100755 if name.endswith((".command", ".sh")) else 0o100644
            ) << 16
            z.writestr(info, blob, compress_type=ZIP_DEFLATED, compresslevel=7)
    print("已生成精简部署包", dst)

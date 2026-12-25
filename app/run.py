"""Offline launcher. The original library, evidence and archived drivers stay separate."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

APP = Path(__file__).resolve().parent
BASE = APP.parent
OB = APP / "OrderBatch"
NT = APP / "NoticeTrace"
STUDY = BASE / "study"
R5 = STUDY / "NoticeTrace-SPE-R5"
R6 = STUDY / "SPE_R6_20261223"
R8 = STUDY / "SPE_R8_20261224"
PROOF = R6 / "复现实验"
ARCHIVE = PROOF / "NoticeTrace-SPE-R5-offline.zip"
ARTICLE = R8 / "论文与附件/01_NoticeTrace_SPE_R8.docx"
WORK = BASE / "work"
SOURCE_ID = "fb730fbe1736221941a8ea865c679c6a238f290b291567eeb644ed0b17b24cc7"
PY = sys.executable

if sys.version_info < (3, 10):
    sys.exit(
        "请使用 Python 3.10 或更新版本，推荐 3.12。Apple 芯片 Mac 可用 bash start.sh。"
    )
if not __debug__:
    sys.exit("核验需要保留断言，请取消 -O 或 PYTHONOPTIMIZE。")

sys.dont_write_bytecode = True
sys.path.insert(0, str(APP))
from planner import ob, sample, solve


def env_for(path=None):
    env = os.environ.copy()
    for key in (
        "PYTHONHOME",
        "PYTHONPATH",
        "PYTHONOPTIMIZE",
        "PYTHONSTARTUP",
        "PYTHONINSPECT",
    ):
        env.pop(key, None)
    env.update(
        PYTHONNOUSERSITE="1",
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONUTF8="1",
        MPLCONFIGDIR=str(WORK / "matplotlib-cache"),
    )
    if path:
        env["PYTHONPATH"] = str(path)
    return env


def py(cwd, *args, path=None, quiet=False):
    out = subprocess.run(
        [PY, "-B", "-u", *map(str, args)],
        cwd=cwd,
        env=env_for(path),
        stdout=subprocess.DEVNULL if quiet else None,
        check=False,
    )
    if out.returncode:
        raise RuntimeError(f"{args[0]} 返回 {out.returncode}。请检查上方信息。")


def sha(f):
    h = hashlib.sha256()
    with f.open("rb") as s:
        for block in iter(lambda: s.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def integrity():
    manifest = BASE / "SHA256SUMS.txt"
    if not manifest.is_file():
        raise ValueError("校验需要解压完整研究包。")
    errors = []
    n = 0
    for line in manifest.read_text("utf-8").splitlines():
        expected, name = line.split("  ", 1)
        p = BASE / name
        if (
            not p.resolve().is_relative_to(BASE)
            or p.is_symlink()
            or not p.is_file()
            or sha(p) != expected
        ):
            errors.append(name)
        n += 1
    if n == 0 or errors:
        raise ValueError(
            f"未通过校验的文件有 {len(errors)} 项。" + ", ".join(errors[:10])
        )
    print(f"清单中的 {n} 个文件已逐一核对 SHA-256。")


def new_dir(label):
    WORK.mkdir(exist_ok=True)
    return Path(tempfile.mkdtemp(prefix=label + "-", dir=WORK))


def make_news(directory):
    ex = NT / "examples"
    py(
        NT,
        "-m",
        "noticetrace",
        "trace",
        ex / "news/follow.json",
        ex / "news/items.csv",
        ex / "news/values.csv",
        "--events",
        ex / "news/events.csv",
        "--history",
        ex / "archive",
        "--out",
        directory / "trace",
        path=NT / "src",
        quiet=True,
    )
    py(
        NT,
        "-m",
        "noticetrace",
        "locate",
        "--queries",
        ex / "passages/starter_queries.csv",
        "--passages",
        ex / "passages/starter_passages.csv",
        "--include-text",
        "--out",
        directory / "locate",
        path=NT / "src",
        quiet=True,
    )


def show_demo():
    d = new_dir("demo")
    for x in ("overlap", "threshold", "repeated"):
        r = solve(sample(x))
        (d / (x + ".json")).write_text(
            json.dumps(r, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(
            x,
            "基线",
            r["baseline"]["cost"],
            "规划后",
            r["plan"]["cost"],
            "右端点",
            r["plan"]["ends"],
        )
    make_news(d)
    print("结果保存在", d)
    print("报道核查", d / "trace/trace.html")
    print("段落定位", d / "locate/locate.html")


def need_archive():
    if not ARCHIVE.is_file() or not R5.is_dir() or not ARTICLE.is_file():
        raise ValueError("此功能需要原始 study 目录。请解压整个研究包。")
    if sha(ARCHIVE) != SOURCE_ID:
        raise ValueError("实验 ZIP 与论文存档的 SHA-256 不符，请重新解压。")


def article_check():
    need_archive()
    print("正在核对 R8 主稿中的表格、摘要与路径分析。")
    py(PROOF, "verify_article.py", "--article", ARTICLE)
    py(PROOF, "verify_paths.py")
    d = new_dir("sensitivity")
    py(PROOF, "sensitivity.py", ARCHIVE, d / "tables")
    for name in ("round_sensitivity.csv", "path_sensitivity.csv"):
        if (d / "tables" / name).read_bytes() != (
            PROOF / "diagnostics" / name
        ).read_bytes():
            raise ArithmeticError(f"{name} 与原始记录不同。")
    py(OB, R6 / "审阅与核验/verify_constructed.py", path=OB)
    py(R5, "verify_all.py")
    print("主稿、路径、敏感性和原始档案检查完成。输出保存在", d)
    print("检查使用记录的耗时，不重新计时。")


def compiler():
    return shutil.which("clang++") or shutil.which("g++")


def doctor():
    print(
        f"系统  {platform.system()} {platform.machine()}   Python {platform.python_version()}"
    )
    print("解释器 ", PY)
    print("OrderBatch", ob.__version__, "· NoticeTrace 0.5.0")
    for label, cmd in [
        ("C++17 编译器", compiler()),
        ("Git", shutil.which("git")),
        ("gzip", shutil.which("gzip")),
        ("时区编译器 zic", shutil.which("zic")),
        ("Node.js", shutil.which("node")),
    ]:
        print(label, "  ", cmd or "未检测到，仅影响对应的扩展检查")
    for label, module in [
        ("python-docx", "docx"),
        ("Pillow", "PIL"),
        ("pypdf", "pypdf"),
        ("matplotlib", "matplotlib"),
        ("openpyxl", "openpyxl"),
    ]:
        print(
            "扩展依赖  ",
            label,
            "可用" if importlib.util.find_spec(module) else "未检测到",
        )
    print(
        "R8 稿件与研究档案",
        "已就位" if ARTICLE.is_file() and ARCHIVE.is_file() else "未随此副本分发",
    )
    q = solve(sample("overlap"))
    if (q["baseline"]["cost"], q["plan"]["cost"], q["plan"]["ends"]) != (
        34,
        8,
        [2, 5, 6, 8],
    ):
        raise ArithmeticError("示例数值与已知解不符。")
    with tempfile.TemporaryDirectory() as tmp:
        make_news(Path(tmp))
        if not all(
            (Path(tmp) / x).is_file()
            for x in ["trace/trace.html", "locate/locate.html"]
        ):
            raise ValueError("无法生成示例。")
    print("核心演示自检通过。扩展工具只用于对应的复现任务。")


def native():
    driver = compiler()
    if not driver:
        raise ValueError("需要 clang++ 或 g++ 及 zlib 开发文件。")
    folder = new_dir("native")
    program = folder / ("ordergz.exe" if os.name == "nt" else "ordergz")
    subprocess.run(
        [
            driver,
            "-std=c++17",
            "-O3",
            str(OB / "native/ordergz.cpp"),
            "-o",
            str(program),
            "-lz",
        ],
        check=True,
        env=env_for(),
    )
    py(OB, "-m", "examples.build_and_read", folder / "demo")
    py(OB, "-m", "orderbatch.reader", folder / "demo/1.gz", "1", "4")
    print("可独立使用的写入程序", program)


def prerequisites(old_tables=True):
    need_archive()
    deps = [c for c in ("node", "git", "gzip", "zic") if not shutil.which(c)]
    if not compiler():
        deps.append("clang++/g++")
    if old_tables:
        deps.extend(
            name
            for name, mod in (
                ("python-docx", "docx"),
                ("pypdf", "pypdf"),
                ("Pillow", "PIL"),
            )
            if importlib.util.find_spec(mod) is None
        )
    if deps:
        raise ValueError(
            "完整复现还缺少 " + ", ".join(deps) + "。请参阅 README.md，或先用 check。"
        )
    if sys.version_info[:2] != (3, 12):
        print("参考环境为 CPython 3.12，当前版本可能产生不同结果。")
    return shutil.which("node")


def replay(strict):
    node = prerequisites()
    args = ["--full", "--old-tables", "--node", node]
    if strict:
        args.append("--strict-native")
    py(R5, "verify_all.py", *args)


def compare():
    node = prerequisites(False)
    py(PROOF, "compare_release.py", "--repo", OB, "--node", node)


def figure():
    need_archive()
    if not importlib.util.find_spec("matplotlib"):
        raise ValueError(
            "重绘需要 matplotlib，请查看 offline/requirements-research.txt。"
        )
    d = new_dir("figure") / "figure5"
    py(PROOF, "figure5.py", R5 / "Prices/results/ties.csv", d)
    if (d / "paths.csv").read_bytes() != (PROOF / "diagnostics/paths.csv").read_bytes():
        raise ArithmeticError("重绘数值与原始输入不一致。")
    print("已核对图 5 的 18 条路径。输出保存在", d)


def tests():
    py(OB, "-m", "unittest", "discover", "-s", "tests")
    py(NT, "-m", "unittest", "discover", "-s", "tests", path=NT / "src")
    py(APP, "-m", "unittest", "discover", "-s", "checks")
    print("测试命令执行完毕。如标有 skipped，请补齐相应工具后重试。")


def news():
    v = STUDY / "v5"
    if not (v / "review/reproduce.py").is_file():
        raise ValueError("需要完整研究包里的 study/v5 目录。")
    py(v, "review/reproduce.py")


def extract():
    need_archive()
    name = "NoticeTrace-SPE-R4-replication-candidate.zip"
    with ZipFile(ARCHIVE) as historical:
        packed = historical.read("NoticeTrace-SPE-R5/" + name)
    if packed != (R5 / name).read_bytes():
        raise ValueError("R4 内层归档与主存档不符。")
    d = new_dir("bibliography")
    with ZipFile(R5 / name) as z:
        for info in z.infolist():
            target = (d / info.filename).resolve()
            if not target.is_relative_to(d) or "\\" in info.filename:
                raise ValueError("原始研究归档含不安全路径。")
        z.extractall(d)
    print("书目回放程序和原始字段已解压至", d / "NoticeTrace-R4")


def audit():
    if not all(importlib.util.find_spec(module) for module in ("pypdf", "openpyxl")):
        raise ValueError("索引核验需要 pypdf 和 openpyxl，详见 offline/README.md。")
    py(BASE, BASE / "verification/check_index.py")


def export_service():
    from bundle import export

    export(new_dir("service") / "OrderBatch-Local.zip")


def main():
    flags = sys.argv[1:]
    if flags and flags[0] == "nt":
        py(Path.cwd(), "-m", "noticetrace", *flags[1:], path=NT / "src")
        return
    commands = {
        "doctor": doctor,
        "demo": show_demo,
        "check": article_check,
        "test": tests,
        "native": native,
        "integrity": integrity,
        "replay": lambda: replay(False),
        "strict": lambda: replay(True),
        "compare": compare,
        "figure": figure,
        "news": news,
        "extract": extract,
    }
    if (APP / "bundle.py").is_file():
        commands["bundle"] = export_service
        commands["audit"] = audit
    else:
        commands = {k: commands[k] for k in ["doctor", "demo", "integrity"]}
    parser = argparse.ArgumentParser(
        description="OrderBatch / NoticeTrace 本地工具。也可使用 nt --help。"
    )
    groups = parser.add_subparsers(dest="task")
    ui = groups.add_parser("serve", help="打开本机计算页面")
    ui.add_argument("--port", type=int, default=8765)
    ui.add_argument("--open", action="store_true")
    ui.add_argument("--container", action="store_true", help=argparse.SUPPRESS)
    plan = groups.add_parser("plan", help="从 JSON 文件计算分组，用 - 读取标准输入")
    plan.add_argument("file", nargs="?", default=None)
    for cmd in commands:
        groups.add_parser(cmd)
    args = parser.parse_args(flags or ["serve", "--open"])
    if args.task == "serve":
        from server import serve

        if not 0 <= args.port <= 65535:
            raise ValueError("端口应为 0 到 65535，0 表示自动选取。")
        serve(make_news, port=args.port, open_page=args.open, container=args.container)
    elif args.task == "plan":
        if args.file is None:
            obj = sample("overlap")
        else:
            if args.file == "-":
                raw = sys.stdin.buffer.read(131073)
            else:
                with Path(args.file).open("rb") as src:
                    raw = src.read(131073)
            if len(raw) > 131072:
                raise ValueError(
                    "示例工具最多读取 128 KiB。较大任务请直接使用 Python API。"
                )
            obj = json.loads(raw.decode("utf-8-sig"))
        print(json.dumps(solve(obj), ensure_ascii=False, indent=2, allow_nan=False))
    else:
        commands[args.task]()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
    except (
        ValueError,
        OSError,
        RuntimeError,
        RecursionError,
        ArithmeticError,
        subprocess.CalledProcessError,
    ) as exc:
        sys.exit("未完成  " + str(exc))

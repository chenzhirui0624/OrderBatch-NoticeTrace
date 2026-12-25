#!/bin/sh
# Uses only this package's work directory for its self-contained Mac runtime.
set -eu
umask 077
ROOT=$(CDPATH='' cd -P "$(dirname "$0")" && pwd)
os=$(uname -s)
arch=$(uname -m)
PATH="$PATH:/usr/local/bin:/opt/homebrew/bin:/usr/sbin:/sbin"
if [ -n "${HOME:-}" ] && [ -d "$HOME/bin" ];then PATH="$PATH:$HOME/bin";fi
export PATH
unset PYTHONPATH PYTHONHOME PYTHONOPTIMIZE PYTHONSTARTUP NODE_OPTIONS || :
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 PYTHONUTF8=1
unpack_runtime() {
  name="$1"
  marker="$2"
  source_file="$vendor/$name.tar.gz"
  digest=$(awk 'NR==1 {print $1}' "$vendor/$name.sha256")
  case "$digest" in ''|*[!a-f0-9]*) echo '离线运行环境校验清单损坏。' >&2; exit 1;; esac
  [ "${#digest}" = 64 ] || exit 1
  target="$ROOT/work/runtime/$digest"
  if [ ! -x "$target/$name/bin/$marker" ] || [ ! -f "$target/.complete" ]; then
    echo "首次准备本地 $name 环境，仅解压到 work 目录…" >&2
    [ -r "$source_file" ] || { echo '请完整解压，保留 offline 文件夹。' >&2; exit 1; }
    actual=$(/usr/bin/shasum -a 256 < "$source_file" | awk '{print $1}')
    [ "$actual" = "$digest" ] || { echo '运行环境校验不符，已停止。请重新解压原始研究包。' >&2; exit 1; }
    mkdir -p "$ROOT/work/runtime"
    tmp=$(mktemp -d "$ROOT/work/runtime/.extract.XXXXXX")
    trap 'if [ -n "${tmp:-}" ];then rm -rf -- "$tmp"; fi' EXIT
    /usr/bin/tar -xzf "$source_file" -C "$tmp"
    [ -x "$tmp/$name/bin/$marker" ] || { echo '没有找到可执行文件。请将研究包移至允许执行程序的本机目录。' >&2; exit 1; }
    : > "$tmp/.complete"
    # Use a same-volume rename. Never replace a possibly edited runtime.
    if [ ! -e "$target" ];then
      mv -n "$tmp" "$target"
    fi
    if [ -d "$tmp" ];then rm -rf -- "$tmp";fi
    trap - EXIT
    [ -f "$target/.complete" ] && [ -x "$target/$name/bin/$marker" ] || { echo 'work/runtime 内的运行环境不完整。请重新解压至一个新文件夹。' >&2; exit 1; }
  fi
  resolved="$target/$name/bin/$marker"
}
python_cmd="${OB_PYTHON:-}"
if [ -z "$python_cmd" ] && [ "$os" = Darwin ] && { [ "$arch" = arm64 ] || [ "$(/usr/sbin/sysctl -n hw.optional.arm64 2>/dev/null || true)" = 1 ]; };then
  vendor="$ROOT/offline/mac-arm64"
  if [ -r "$vendor/python.tar.gz" ]; then
    unpack_runtime python python3.12
    python_cmd="$resolved"
    case "${1:-serve}" in
      doctor|replay|strict|compare)
        unpack_runtime node node
        PATH="$(dirname "$resolved"):$PATH"; export PATH
        ;;
    esac
  fi
fi
if [ -z "$python_cmd" ];then
  for candidate in python3.12 python3.13 python3.14 python3.11 python3.10 python3 python;do
    if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -B -c 'import sys,sqlite3;sys.exit(sys.version_info[:2] < (3,10))' >/dev/null 2>&1;then
      python_cmd=$(command -v "$candidate")
      break
    fi
  done
fi
[ -n "$python_cmd" ] || { echo '需要 Python 3.10 或更新版本，推荐 3.12。请查看 README.md。' >&2; exit 1; }
export MPLCONFIGDIR="$ROOT/work/matplotlib-cache"
exec "$python_cmd" -s -B -u "$ROOT/app/run.py" "$@"

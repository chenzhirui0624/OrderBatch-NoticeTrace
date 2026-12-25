# 本机运行环境

演示页面、JSON 规划器和命令行新闻核查工具只用 Python 标准库。macOS 启动器识别 Apple 芯片后优先使用随包环境。Intel Mac、Linux 和 Windows 需要本机解释器。推荐 CPython 3.12，含 sqlite3 和 zlib。

## Apple 芯片 Mac

- `mac-arm64/python.tar.gz` 内含 CPython 3.12.16 和本次核验用的扩展包，以 [Astral python-build-standalone](https://github.com/astral-sh/python-build-standalone) 发布的 20261215 构建为基础。使用 uv 获取独立运行时，加入已校验的本机 wheel，精简无关命令入口，再重新封装。压缩文件的哈希对应本次封装。随包 NumPy 的 wheel 指定 macOS 14 或更新版本。
- `mac-arm64/node.tar.gz` 内含 [Node.js 24.24.0](https://nodejs.org/dist/v24.24.0/) 的 Darwin arm64 可执行文件和许可。没有随包 npm，也不用 npm install。只有 doctor、replay、strict 和 compare 会准备它。
- 两个压缩包对应的 SHA-256 在同目录的 `python.sha256` 和 `node.sha256`。首次运行用系统 shasum 核对后解到 `work/runtime`。运行环境可以随整个文件夹移动。启动器不会安装系统软件，不会写入 shell 配置。
- `dependencies.lock` 和 `wheels.csv` 记录 17 个本机 wheel 的版本、文件名与散列。Python 与 Node 的许可分别见 `Python-LICENSE.txt`、`Node-LICENSE.txt`。其他组件的许可与元数据随各自的 dist-info 目录一起放在 Python 运行时中。独立运行时和启动器没有作为新的 Mac 应用签名或公证。
- 实测平台为 macOS 27.4、arm64。若系统不允许运行，自备解释器可通过 `OB_PYTHON` 显式指定。无需关闭系统安全设置。

## 自备环境

只想用浏览器演示时，无需下列安装步骤。若需扩展复现，以下命令适用于有可用 Python 3.12 和 pip 的 Mac 或 Linux。请从完整包根目录执行。首次安装需要软件源或自行准备的兼容 wheel。

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r offline/requirements-research.txt
OB_PYTHON="$PWD/.venv/bin/python" bash start.sh doctor
OB_PYTHON="$PWD/.venv/bin/python" bash start.sh figure
```

`requirements-research.txt` 列出主要扩展包。pip 会解析适合本机的间接依赖。`mac-arm64/dependencies.lock` 中的 wheel 哈希只适合该 Mac 构建，不能当作 Windows 或 Linux 通用锁文件。指定解释器时，若需完整复现，请让 Node.js 也能通过 PATH 找到。

## 完整复现实验的系统工具

| 任务 | 依赖 |
|---|---|
| 浏览器、demo、check、integrity、plan、bundle | Python 3.10 以上及标准库，推荐 3.12。|
| test、native | C++17 编译器和 zlib 开发头文件。Mac 上通常由 Command Line Tools 和 SDK 提供。未检测到工具时部分测试可能跳过。|
| figure | matplotlib 3.10.6 与底层依赖。|
| replay、strict | Git 含 batch-command 支持、gzip、时区编译器 zic、Node.js、C++17、zlib，旧表检查另需 python-docx 1.2.0、pypdf 6.21.4 和 Pillow 13.0.0。|
| compare | 对照工具所需的原生工具链、Git、gzip、zic 和 Node.js。|
| verification/check_index.py | 只做索引审计时另需 pypdf 和 openpyxl。它们已含在 Mac 运行时。|

`doctor` 报告工具位置或能否找到模块，同时执行核心计算和示例生成。系统有同名占位程序时仍需实际编译才能验证原生支持。原研究平台信息见 [environment.json](../study/NoticeTrace-SPE-R5/OrderBatch/protocol/environment.json)。参考机使用 Apple clang 21.0.0、Apple Git 2.54.0、zlib 1.2.12、Apple gzip 487.60.2、tzcode 2022g 与 Node 24.24.0。不同版本可能产生不同字节流。请保留差异用于核对，不要覆盖归档。

本包服务面向本机个人使用。若只有远端 SSH 主机，优先在自己的受信主机上启动精简版并用本机端口转发，保持两端仅绑定回环地址。无需向外开放端口。

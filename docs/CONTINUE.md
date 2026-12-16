# 从本地样报开始

在仓库根目录使用 Python 3.10+。日常办报从 [START-HERE](../START-HERE.md) 开始。参与开发请先读 [CONTRIBUTING](../CONTRIBUTING.md)。

- 先运行 `python3 -B -m curiosity.press desk`，打开终端显示的本地地址，选择「用样刊体验审稿」。浏览器里更换版式，生成预览。或直接构建 `examples/press.json`。
- 旧版 `studio.html` 与 `python3 -B -m curiosity` 专用于离线选稿实验。它们不接收单期稿件。规则详见 [配置 v1](CONFIG.md)，命令详见[本地快照](SNAPSHOTS.md)。
- [代码入口和存储格式](ARCHITECTURE.md) · [开发测试](../CONTRIBUTING.md) · [扩展方式](EXTENSIONS.md)

`verify.py` 比较两次独立构建及固定摘要。按相对路径排序，逐文件拼接“相对路径、一个空格、文件 SHA-256 小写十六进制、LF”，对完整 UTF-8 字节串计算 SHA-256。旧版样刊是兼容性基线。

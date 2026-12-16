# 从样报开始

打开[在线编辑台](https://montaneh.github.io/curiosity-press/)或查看[虚构多期样刊](https://montaneh.github.io/curiosity-press/sample/)。日常办报从 [START-HERE](../START-HERE.md) 开始。参与开发请先读 [CONTRIBUTING](../CONTRIBUTING.md)。

- **只用浏览器**。在线或直接打开下载的 desk.html，载入虚构样刊，试试「即刻预览」「下载单期网站 ZIP」和「下载 press.json」。自己的 AI 稿件可以[导入和修正](INTAKE.md)。
- **可选 Python 预览**。在仓库根目录使用 Python 3.10+，运行 `python3 -B -m curiosity.press desk`，打开终端显示的本地地址。也可直接构建 `examples/press.json`。
- **开发编辑台**。修改 browser 下的内嵌资源后运行 `python3 -B browser/bundle.py`，用 `python3 -B browser/bundle.py --check` 核对。完整回归命令见[贡献指南](../CONTRIBUTING.md)。
- 旧版 `studio.html` 与 `python3 -B -m curiosity` 专用于离线选稿实验。它们不接收单期稿件。规则详见 [配置 v1](CONFIG.md)，命令详见[本地快照](SNAPSHOTS.md)。
- [代码入口和存储格式](ARCHITECTURE.md) · [开发测试](../CONTRIBUTING.md) · [扩展方式](EXTENSIONS.md)

`verify.py` 比较两次独立构建及固定摘要。按相对路径排序，逐文件拼接“相对路径、一个空格、文件 SHA-256 小写十六进制、LF”，对完整 UTF-8 字节串计算 SHA-256。旧版样刊是兼容性基线。

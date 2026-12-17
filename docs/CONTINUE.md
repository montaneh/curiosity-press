# 从样报开始

[English walkthrough](../README.md#english) · [English editor](https://montaneh.github.io/curiosity-press/?lang=en) · [English sample](https://montaneh.github.io/curiosity-press/sample/en/) · [Interface and publication languages](ARCHITECTURE.md#界面和出版语言--interface-and-publication-language)

英文编辑部使用 `Start-English.command`、`Start-English.bat` 或 `python3 -B -m curiosity.newsroom --lang en --open`。英文样报可从同一次离线构建的 `out-showcase/sample/en/index.html` 打开。

日常采编优先使用[本机私人编辑部](../README.md#私人编辑部)。先运行 `python3 -B -m curiosity.newsroom --open`，从「一键试用虚构编辑部」开始。保存设置和待审稿的目录位于代码仓库以外。操作说明见[备稿](BRIEFING.md)、[确认与交付](DELIVERY.md)和[备份恢复](NEWSROOM.md)。

打开[在线编辑台](https://montaneh.github.io/curiosity-press/?lang=zh-CN)或查看[虚构多期样刊](https://montaneh.github.io/curiosity-press/sample/)。日常办报从 [START-HERE](../START-HERE.md) 开始。参与开发请先读 [CONTRIBUTING](../CONTRIBUTING.md)。

- **只用浏览器**。在线或直接打开下载的 desk.html，载入虚构样刊，试试「试看版面」「获取网址 → 下载网站 ZIP」和「保存可编辑稿」。自己的 AI 稿件可以[导入和修正](INTAKE.md)。
- **可选 Python 预览**。在仓库根目录使用 Python 3.10+，运行 `python3 -B -m curiosity.press desk`，打开终端显示的本地地址。也可直接构建 `examples/press.json`。
- **开发编辑台**。修改 browser 下的内嵌资源后运行 `python3 -B browser/bundle.py`，用 `python3 -B browser/bundle.py --check` 核对。完整回归命令见[贡献指南](../CONTRIBUTING.md)。
- 旧版 `studio.html` 与 `python3 -B -m curiosity` 专用于离线选稿实验。它们不接收单期稿件。规则详见 [配置 v1](CONFIG.md)，命令详见[本地快照](SNAPSHOTS.md)。
- [代码入口和存储格式](ARCHITECTURE.md) · [开发测试](../CONTRIBUTING.md) · [扩展方式](EXTENSIONS.md)

`verify.py` 比较两次独立构建及固定摘要。按相对路径排序，逐文件拼接“相对路径、一个空格、文件 SHA-256 小写十六进制、LF”，对完整 UTF-8 字节串计算 SHA-256。旧版样刊是兼容性基线。

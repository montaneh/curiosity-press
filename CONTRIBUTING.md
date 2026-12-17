# 参与 Curiosity Press · Contributing

[中文](#中文) · [English](#english) · [项目介绍](README.md) · [English overview](docs/EN.md) · [测试 / Tests](#测试--tests)

## 中文

[打开编辑台](https://montaneh.github.io/curiosity-press/?lang=zh-CN) · [翻阅虚构样报](https://montaneh.github.io/curiosity-press/sample/) · [开始办报](START-HERE.md#中文)

先从一个读者的需要出发。说说他想发现什么，遇到了什么困难，再用虚构素材举一个例子。我们欢迎创意、写作、设计、翻译和代码。

- [提创意](https://github.com/montaneh/curiosity-press/issues/new?template=idea.md) · 可以提交一张手绘草图、一个想长期追踪的问题，或一种更好的阅读方式。
- [主题与模块](docs/EXTENSIONS.md) · 用 CSS 改版式，用 JSON 给头版加栏目。引入新数据类型时，请一并更新校验、模板、编辑器和测试。
- [编辑工作流](skills/curiosity-press/references/editorial.md) · 提交可复用的编辑指令，说明适合哪些来源、如何判断可靠材料不足、怎样评价选稿。
- [采集](docs/AUTOMATION.md) · 默认关闭网络，测试使用本地虚构样本。区分获取失败、无更新和被筛除。
- [架构](docs/ARCHITECTURE.md) · 从最小输入开始，说明升级对已有报纸的影响。
- [语言与文案](START-HERE.md#输出约定) · 检查中文、英文和窄屏换行。界面切换须保留读者自己填写的内容。为样报增加译文时，对齐期次、原文链接、图片和来源记录。

### 提交改动

1. Fork 项目，从上游的 `main` 新建主题分支。如果自己的副本已在发布报纸，请从一份干净的上游代码开始。只提交本次贡献，排除个人报纸文件、私人备份和密钥。
2. 更新文档并补充回归测试。界面改动请用虚构材料附桌面和窄屏截图。使用系统字体，或说明所有素材的完整再分发授权。修改审稿确认或交付逻辑前，先读[编辑部架构](docs/ARCHITECTURE.md)。
3. 运行下方[测试](#测试--tests)。说明文件路径、文章顺序、转义或发布范围的变化。若发现可能泄露隐私的问题，请私下联系维护者。请勿将真实密钥放进公开复现步骤。
4. 向 [montaneh/curiosity-press](https://github.com/montaneh/curiosity-press) 提交 Pull Request。项目按 [MIT 许可](LICENSE)接收贡献。

## English

[Open the desk](https://montaneh.github.io/curiosity-press/?lang=en) · [Read the fictional paper](https://montaneh.github.io/curiosity-press/sample/en/) · [Start a paper](START-HERE.md#english)

Start with a reader. What would they like to discover, and what gets in the way? Show one example using fictional material. We welcome ideas, writing, design, translation and code.

- [Propose an idea](https://github.com/montaneh/curiosity-press/issues/new?template=idea.md) · Share a sketch, a question worth following over time or a way to make the paper easier to read.
- [Themes and modules](docs/EXTENSIONS.md) · Use CSS for layouts and JSON for front-page sections. For new data types include validation, templates, editor support and tests.
- [Editorial workflow](skills/curiosity-press/references/editorial.md) · Share a reusable prompt. Explain which sources it suits, how to spot insufficient evidence and how to assess the selection.
- [Source adapters](docs/AUTOMATION.md) · Keep network access off by default and use local fictional fixtures. Distinguish a failed fetch, no updates and items excluded by filters.
- [Engine](docs/ARCHITECTURE.md) · Start with a minimal input and explain how upgrading affects existing newspapers.
- [Language and copy](START-HERE.md#single-issue-format) · Check both languages and line wrapping on narrow screens. Keep user-entered text intact when switching interfaces. When translating the sample paper, match dates, original links, images and source records.

### Submit a change

1. Fork the project and create a topic branch from upstream `main`. If your fork already publishes a paper, start from a clean upstream checkout. Include only your contribution. Keep newspaper files, private backups and secrets out of the branch.
2. Update the documentation and add a regression test. For interface changes attach desktop and narrow-screen screenshots with synthetic data. Use system fonts or document full redistribution rights. Read [the newsroom design](docs/ARCHITECTURE.md) before changing approval or delivery.
3. Run the [tests](#测试--tests) below. Explain changes to file paths, story order, escaping or publication scope. If a bug might expose private data, report it privately to the maintainer. Keep real credentials out of public reproduction steps.
4. Open a pull request into [montaneh/curiosity-press](https://github.com/montaneh/curiosity-press). Contributions are accepted under the repository’s [MIT license](LICENSE).

## 测试 / Tests

使用 Python 3.10+ 和 Node 18+。修改浏览器源文件后，先运行 `python3 -B browser/bundle.py`，把源文件与重新生成的 `desk.html` 一并提交。请检查有效及无效输入、即时预览、单期 ZIP 与 `press.json`。不要为通过测试而直接重写样本摘要值。

Use Python 3.10+ and Node 18+. After editing browser sources, run `python3 -B browser/bundle.py`. Include the sources and rebuilt `desk.html` in the same change. Test valid and malformed input, live previews, single-issue ZIP files and `press.json`. Keep fixture digests intact unless you can explain a change in output.

```sh
python3 -B browser/bundle.py --check
python3 -B -m unittest discover -s tests -v
python3 -B verify.py
node tests/studio.test.cjs
node tests/intake.test.cjs
node tests/portable.test.cjs
node tests/desk.test.cjs
```

### 可选浏览器回归 / Optional browser regressions

在独立开发环境安装 Playwright 和 Chromium。设置 `PRESS_CHROME=1` 可使用已安装的 Chrome。只用临时编辑部和虚构数据。禁止复用真实用户配置、发布真实报纸、提交私人备份。

Install Playwright and Chromium in a separate development environment. Set `PRESS_CHROME=1` to use installed Chrome. Test with disposable newsroom directories and synthetic data. Never reuse a real profile, publish a real edition or commit a private backup.

```sh
node tests/newsroom.e2e.cjs
node tests/browser.e2e.cjs
node tests/desk-en.e2e.cjs
```

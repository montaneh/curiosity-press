# 参与 Curiosity Press · Contributing

A good contribution starts with a reader. Tell us what someone wants to discover, what gets in their way, and show one example using fictional material. Ideas, writing and design are as welcome as code.

[打开编辑台 / Open the desk](https://montaneh.github.io/curiosity-press/) · [虚构多期样刊 / Fictional archive](https://montaneh.github.io/curiosity-press/sample/)

- [提创意 / Propose an idea](https://github.com/montaneh/curiosity-press/issues/new?template=idea.md) — 一张手绘草图、一个想长期追踪的问题、一种更好的阅读体验，都可以直接提交。
- [主题与模块 / Themes & modules](docs/EXTENSIONS.md) — 用 CSS 改版式，或用 JSON 在头版加栏目。新数据类型应提交校验、模板、编辑器和测试。
- [编辑工作流 / Editorial workflow](skills/curiosity-press/references/editorial.md) — 提交一段可复用的编辑指令，说明适合什么来源、如何辨别无可靠材料、怎样评估选稿。
- [采集 / Adapters](docs/AUTOMATION.md) — 默认关掉网络，测试用本地虚构样本。请区分获取失败、无更新与被筛除。
- [架构 / Engine](docs/ARCHITECTURE.md) — 从一份最小输入开始，说明对已有报纸升级的影响。

Fork and create a topic branch from upstream main. If your fork is already publishing, start the branch from a clean upstream checkout. Only include the contribution, never your newspaper files or secrets. Update docs and add a regression. For UI changes, attach desktop and narrow mobile screenshots with synthetic data. Use system fonts or document full redistribution rights. Open a pull request into montaneh/curiosity-press. Contributions are accepted under the repository MIT license.

After editing browser sources, run `python3 -B browser/bundle.py` to refresh the embedded assets in desk.html. Include the sources and rebuilt desk in the same change. Check the local editor with synthetic copy, including malformed input, instant preview, single-issue ZIP and press.json.

```sh
python3 -B browser/bundle.py --check
python3 -B -m unittest discover -s tests -v
python3 -B verify.py
node tests/studio.test.cjs
node tests/intake.test.cjs
node tests/portable.test.cjs
node tests/desk.test.cjs
```

Use Python 3.10+ and Node 18+. Do not refresh fixture digests just to pass a test. Explain any changes to file paths, story order, escaping or publication scope. Test invalid input as well as a successful edition. If a bug may expose private data, report it privately to the maintainer instead of posting reproducing secrets.

For browser regression tests, install Playwright and Chromium in a separate development environment and run `node tests/newsroom.e2e.cjs` and `node tests/browser.e2e.cjs`. Set `PRESS_CHROME=1` to use installed Chrome. Keep test homes disposable. Never reuse a real profile, publish a real edition or commit a private backup. Read [the newsroom design](docs/ARCHITECTURE.md) before editing approval or delivery.

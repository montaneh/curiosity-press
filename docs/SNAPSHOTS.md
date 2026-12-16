# 进阶 · 从本地快照按规则选稿

以下在仓库根目录执行。这个批量筛稿流程与新版编辑台独立。单期 AI 稿件请走 [Press 流程](../README.md)。

读者决定今天追哪些问题、信任哪些来源、哪些文章值得留下。每次构建都可以追查一条规则筛掉了多少候选。样稿、栏目、署名与网址都可以换，程序只读你指定的本地快照。

## 先试两份样刊

需要 Python 3.10 或更高版本，仅用标准库。在本目录运行以下命令。输出目录需为空或尚未创建。

```bash
python3 -B -m curiosity plan --config examples/coast.json
python3 -B -m curiosity build --config examples/coast.json --output out-coast
python3 -B -m curiosity check --config examples/coast.json --output out-coast
python3 -B -m curiosity build --config examples/sky.json --output out-sky
python3 -B -m curiosity check --config examples/sky.json --output out-sky
```

直接用浏览器打开输出目录中的 `index.html`。日期、栏目、文章和归档可离线互相跳转。示例署名、稿件和来源均为虚构，原文链接使用保留的示例域名。两份样刊用相同引擎生成。

| 配置 | 栏目与来源 | 策展选择 | 构建结果 |
|---|---|---|---|
| `examples/coast.json` | 海岸生态、城市设计，两个 JSON 文件 | 人工通过、独立推荐理由、评分优先 | 2 期 6 篇，12 页，报纸主题，子目录 |
| `examples/sky.json` | 观星笔记、光与建筑，RSS 与 Atom 文件 | 演示按日期排序，允许未审核样稿 | 1 期 3 篇，8 页，夜读主题，根目录 |

## 做成自己的日报

1. 下载并用现代浏览器打开 `studio.html`。默认加载海岸配置，支持导入夜空配置。它用固定样稿演示排版。真实选稿与最终版式以 Python 构建结果为准。
2. 改报头、署名与主题，按优先级设置栏目关键词。填入来源名称、公开网址和本地快照文件名。日期由你指定。点「下载配置」保存 `my-daily.json`。编辑台不自动保存。
3. 体验时可将下载文件放在 `examples/`。使用自己的内容时，将配置与数据一起放在 Git 忽略的 `private/` 下。来源文件名以配置文件所在目录为基准。请自行检查内容与网址确实可以公开，不要放入令牌、私密订阅地址、账户或个人收藏。
4. 先运行 `plan` 查看各期的筛选结果，再运行 `build` 和 `check`。程序不会抓取网址、登录、上传或部署。更改发布地址只会改变规范链接、结构化数据、站点地图和订阅地址。

```bash
python3 -B -m curiosity plan --config examples/my-daily.json
python3 -B -m curiosity build --config examples/my-daily.json --output out
python3 -B -m curiosity check --config examples/my-daily.json --output out
```

在海岸示例里，只把 `perSource` 改成 1，第二期就会从每个来源挑出最高分的 1 篇，合计 2 篇。改成 `mint` 可以看同一版的浅绿主题。若改掉全部关键词，记得同时准备能匹配的新稿件。

## 从订阅快照开始

在你有权使用的范围内保存 RSS 2.0 或 Atom XML 快照。原始订阅稿分数为 50，默认未审核且没有推荐理由。用以下命令把例子的一个来源转成可编辑的 JSON。重定向时请选择未使用的文件名。

```bash
python3 -B -m curiosity prepare --config examples/sky.json --source rooftop > examples/my-reviewed.json
```

核对每一条原文、日期和使用条件，写自己的摘要及 `whyRead`，设定分数。只把已通过的稿件标为 `"approved": true`。在自己的配置中将此来源的格式改为 `json`、文件名改成 `my-reviewed.json`，打开 `requireApproval` 和 `requireWhyRead`。对所有启用的来源重复这一流程，或停用尚未处理的来源。建议用 JSON 审核后再生成对外候选稿。

## 复现与继续开发

```bash
python3 -B -m unittest discover -s tests -v
python3 -B verify.py
node tests/studio.test.cjs
```

第三条是独立的编辑台逻辑测试，需要 Node 18+，无需安装包。前两条可以只用 Python 运行。详见 [配置与算法](CONFIG.md)、[如何在 Codex 继续](CONTINUE.md) 和 [材料与授权状态](../NOTICE.md)。

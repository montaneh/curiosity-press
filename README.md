# Curiosity Press

**Bring your own AI. Create your own newspaper.**<br>
带上你自己的 AI，创建一份属于你的报纸。

[**打开编辑台**](https://montaneh.github.io/curiosity-press/) · [**翻阅多期样报**](https://montaneh.github.io/curiosity-press/sample/) · [给 AI 的指令](START-HERE.md) · [下载项目 ZIP](https://github.com/montaneh/curiosity-press/archive/refs/heads/main.zip) · [Fork 办报](https://github.com/montaneh/curiosity-press/fork) · [English](docs/EN.md) · [贡献一个想法](CONTRIBUTING.md)

![虚构样刊「潮汐观察报」，展示报头、头条、推荐理由和双栏排版](docs/folio.jpg)

**一份每天为你的好奇心而生的报纸。**<br>
*Your curiosity. Your sources. Your daily newspaper.*

你正在对什么感到好奇？今天的世界有什么值得你知道？什么信息可能让你产生一个新的想法？

Curiosity Press 从一份个人日报的编辑实践中长出来。用一段话告诉你熟悉的 AI，最近在追什么问题、信任哪些来源、每期想读多少。你负责判断哪些内容值得留下，程序把定稿编成可独立托管的网站。更换 AI 时，你仍然保有历期报纸、域名和编辑偏好。

## 从一段话开始

> 请按 https://github.com/montaneh/curiosity-press/blob/main/START-HERE.md 帮我办一份中文周报。我想知道海边城市的人怎样与潮水相处。优先看海洋研究站的记录、城市设计案例和独立声音艺术家的作品。每周日选 5 篇，每篇留一个周末散步时可以验证的问题。先告诉我你查到了哪些原始来源。

1. **写想法。** 打开[在线编辑台](https://montaneh.github.io/curiosity-press/)，写下兴趣和来源。复制指令，粘贴给你自己的 AI。无需安装软件或单独购买 API。想试试效果就点「先试读样刊」。
2. **看稿。** [粘贴 AI 的完整回答](docs/INTAKE.md)。遇到格式问题可复制修正指令。逐条核实原文、日期和推荐理由，选头条，检查刊名和署名。点击「即刻预览」试读，用「下载 press.json」保存定稿。
3. **出版。** 只发一期可直接[下载单期网站 ZIP](docs/PORTABLE.md)，解压后放到自己的静态主机。要保留多期归档，请 [Fork](https://github.com/montaneh/curiosity-press/fork) 后启用 Actions，在 Settings → Pages 选择 GitHub Actions。把**可以完全公开**的 press.json 上传到自己的 main 根目录。成功后从 Actions 打开网址。下一期只要换一个新日期再上传。[部署与故障排查](docs/PUBLISH.md)

下期打开上次保存的稿件，选择「写下想法」续编。兴趣和来源可单独下载成私人文本，只留在本地。导入新回答时勾选「沿用原刊」可保留原来的刊名、署名、版式和赞助设置。

[编辑台截图](docs/desk.jpg) · [手机上的报纸](docs/phone.jpg) · [一份完整的虚构稿件](examples/press.json)

## 选一种合作方式

| 你已经有 | 怎样办报 | 可以自动做什么 |
|---|---|---|
| 自己的 AI 对话窗口 | [启动指南](START-HERE.md) 或[网页编辑台](https://montaneh.github.io/curiosity-press/) | AI 整理来源、设计栏目和起稿，你手动导回及确认 |
| 可读写文件的 AI Agent | 将 [Skill 文件夹](skills/curiosity-press) 交给支持它的助手，或请它从项目中阅读 SKILL.md | 在所授权的范围内研究、编稿、预览及维护归档 |
| 一组允许使用的 RSS / Atom 订阅 | [配置定时工作流](docs/AUTOMATION.md) | 可按天或周日采集、去重、自动出刊。可选兼容 Chat Completions 的模型 |
| 本地内容快照 | [高级选稿工具](docs/SNAPSHOTS.md) 和 studio.html | 通过关键词、日期、审核条件与配额筛选并生成样刊 |

普通聊天通过文件交接，能输出约定格式的 AI 都可以参与。对话指令不会绑定账户。没有联网能力时，请提供有权使用的原文材料。定时发布默认关闭，需要单独启用。自动摘要只能看到订阅提供的材料，不保证事实核验或授权。

## 出刊前如何把关

- 每条保留来源、原文日期、摘要和独立推荐理由。编辑台提醒核实因果、日期和额外数字。点「复制复核指令」交给原来的 AI 再核对，最后由你决定是否保留。
- [编辑自查](docs/QUALITY.md)可对比往期、提示相似标题。自动采集会记录每个入口是否已查、受阻或跳过。详细边界见[跨 AI 与浏览器验收](docs/ACCEPTANCE.md)。

## 本地试读与带走网站

下载项目后双击 `desk.html` 即可离线编稿、预览、导出稿件和单期网站。完整引擎支持多期存档、独立文章页和扩展模块。开发或自行构建时使用 Python 3.10+ 和标准库。

```sh
python3 -B -m curiosity.press desk
```

打开终端显示的地址，导入后选择「本地预览」试读完整引擎生成的本期网站。也可以在命令行构建虚构样刊。

```sh
python3 -B -m curiosity.press build --input examples/press.json --output out
```

打开 `out/index.html`。换成自己的稿件时，使用一个新目录。多期存档、切换 AI 和兼容的旧版选稿流程见[架构说明](docs/ARCHITECTURE.md)。

## 网站里有什么

- 当期头条、分栏选读、日期归档、上下期、专题页、原文跳转、推荐理由、[研究笔记和图片署名](docs/RICH.md)。
- 搜索往期的标题、摘要、来源、日期和栏目。收藏保存在当前浏览器，跨设备不会同步。
- 经典与 Folio 两种版式，纸色、薄荷、夜读三种配色，支持自定义强调色。RSS、Atom、站点地图和结构化元数据随站生成。
- [扩展指南](docs/EXTENSIONS.md) 展示如何添加 CSS 主题、栏目焦点、阅读清单和独立信息模块。[贡献指南](CONTRIBUTING.md) 欢迎设计、选稿方法、代码和新想法。

## 用自己的品牌经营

[MIT 许可](LICENSE)允许修改、再分发和商用，保留规定的版权及许可声明。可以在自己的站点添加赞助或订阅链接，独立选择托管服务和经营方式。项目不提供收款、付费墙或收益保证。公开站点的内容可被任何人阅读。商业站请选择允许相应用途的主机，参阅 [GitHub Pages 限制](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) 和 [材料授权说明](NOTICE.md)。

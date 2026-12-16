# Curiosity Press

**Bring your own AI. Create your own curiosity newspaper.**<br>
带上你自己的 AI，创建一份属于你的好奇心日报。

[**创建我的日报网站 →**](https://montaneh.github.io/curiosity-press/)　[先看一份样报](https://montaneh.github.io/curiosity-press/sample/)

**告诉 AI 你想读什么，它帮你选稿。你决定刊登什么，读者打开你的网址就能看。** 做第一期，只要浏览器和常用的 AI 对话窗口。

## 怎样定制我的日报？

点「用示例改一改」，把这段话换成你的想法。可以把常看的网址一起贴进去，不用逐个填表。

> 我是一名景观设计师，对海岸生态感兴趣。日报叫《城市与海》，分城市设计、海岸生态两栏。从我给的观鸟站周报和设计师日志里选稿，每天最多 5 篇。合并转载，保留原文，告诉我到现场可以观察什么。

写「日报叫《城市与海》」会立即换报头。点 **纸色、薄荷、夜读** 换配色，再点 **试看版面**。这时用的是虚构样稿。

## 怎样得到自己的网址？

1. **让 AI 编稿。** 点「复制要求，发给我的 AI」，到自己的 AI 对话里粘贴并发送。若它打不开指定来源，就提供有权使用的原文、日期和链接。
2. **看自己的报纸。** 粘回完整回答，点「生成我的日报网站」。点「审稿和修改」核对原文、署名和授权，换头条、改栏目或删稿，再预览。
3. **发布给读者。** 点「获取网址 → 下载网站 ZIP」。登录自己的 [Cloudflare Pages](https://dash.cloudflare.com/?to=/:account/workers-and-pages)，按页面提示[拖入 ZIP 并确认发布](https://developers.cloudflare.com/pages/get-started/direct-upload/#drag-and-drop)。把它给你的 `.pages.dev` 网址发给读者。

**下载后仍在本机，上传并发布后才公开。** 网页版一次做一期，同址更新会替换上期。想每天自动备稿、保留往期，直接用下面的[私人编辑部](#私人编辑部)。

[![在编辑台写一段话，立即试看自己的刊名与配色](docs/desk.jpg)](https://montaneh.github.io/curiosity-press/)

## 私人编辑部

**想每天只审稿？** 完成首次设置后，你的 AI 助手或订阅源按计划备稿。每天看原文、挑头条、预览，确认后网站更新，往期自动归档。读者一直用同一个网址。

1. **打开编辑部。** 电脑需要 Python 3.10 或更高版本。[下载并解压项目](https://github.com/montaneh/curiosity-press/archive/refs/heads/main.zip)，Mac 双击 `Start.command`，Windows 双击 `Start.bat`。可以先点「一键试用虚构编辑部」。
2. **说一次你的要求。** 把「一次性设置指令」交给 AI，粘回它整理的设置，点「核对设置」。首次保存前选 **发布到我的网站**，按提示[绑定自己的 GitHub 网站](docs/DELIVERY.md)并配置本机 Git 凭据。选「只在本机试用」会保留本机档案，之后需要新建编辑部才能绑定。
3. **安排备稿。** [授权能读写本机文件的定时 AI 助手，或开启本机订阅备稿](docs/BRIEFING.md)。普通聊天窗口需要手动交稿。定时备稿默认关闭，开启后也要由你确认发布。

以后想换方向，点 **办报设置 → 用一句话调整**，比如「加一个无障碍设计栏目，只收一手案例，其他不变」，把指令交给 AI，核对并保存回稿。你可以换 AI，保留已有档案。

[查看发布步骤](docs/PUBLISH.md) · [已经有 press.json](https://montaneh.github.io/curiosity-press/#github) · [完整教程](docs/NEWSROOM.md) · [贡献模板、模块或想法](CONTRIBUTING.md) · [English](docs/EN.md)

---

**一份每天为你的好奇心而生的报纸。**<br>
*Your curiosity. Your sources. Your daily newspaper.*

你正在对什么感到好奇？今天的世界有什么值得你知道？什么信息可能让你产生一个新的想法？

<details>
<summary>用什么来备稿？</summary>

| 你已经有 | 设置一次后能做什么 | 需要注意 |
|---|---|---|
| 能操作文件并定时运行的 AI Agent | 按日或每周日读取委托，核对指定网页或订阅，送回待审稿和逐源检查记录 | 由你在 Agent 中授权任务。修订需要助手再次读取委托 |
| 公开 RSS 或 Atom | 启用本机自动备稿，按日期、关键词和往期链接筛选 | 保持服务运行。摘录模式不需要 AI，也不会理解自由文本规则 |
| 公开订阅和兼容的模型接口 | 按兴趣和编辑标准选稿，写摘要和推荐理由 | 需要自备接口，可能产生费用。模型只看到订阅提供的材料 |
| 只有普通聊天窗口 | 可完成首次设置，也可[打开网页编辑台试做一期](https://montaneh.github.io/curiosity-press/) | 聊天窗口无法自行定时读写本机，需要手动交接稿件。[单期指南](START-HERE.md) |

联网和定时备稿默认关闭。没有合适的新稿就不出刊。私人编辑部的定时任务只准备草稿。旧版[无人值守出刊流程](docs/AUTOMATION.md)单独提供，不要给同一份报纸同时启用。

</details>

<details>
<summary>我能带走哪些资料？</summary>

| 资产 | 你可以长期保留什么 |
|---|---|
| My Interests | 想持续追问的问题，可以随时调整方向 |
| My Sources | 自己指定的入口、栏目、关键词，以及每期已查、受阻和未查的记录 |
| My Editorial Rules | 取舍、排除、证据标准、篇数和阅读节奏 |
| My Archive | 可搜索的已刊文章、私人阅读笔记和可迁移备份 |
| My Newspaper | 刊名、署名、风格、栏目、订阅、站点地址和完整网站 ZIP |

**私人备份仅供自己保存。** 公开网站只使用已确认的刊物设置和选入的稿件。刊出的原文网址、来源、署名和推荐理由会公开。发布前检查隐私、引用和素材许可。

</details>

<details>
<summary>如何审稿、离线使用和扩展网站？</summary>

### 出刊前如何把关

- 每条保留来源、原文日期、摘要和独立推荐理由。编辑台提醒核实因果、日期和额外数字。点「复制复核指令」交给原来的 AI 再核对，最后由你决定是否保留。
- [编辑自查](docs/QUALITY.md)可对比往期、提示相似标题。自动采集会记录每个入口是否已查、受阻或跳过。详细边界见[跨 AI 与浏览器验收](docs/ACCEPTANCE.md)。

### 本地试读与带走网站

下载项目后双击 `desk.html` 即可离线编稿、预览、导出稿件和单期网站。完整引擎支持多期存档、独立文章页和扩展模块。开发或自行构建时使用 Python 3.10+ 和标准库。

```sh
python3 -B -m curiosity.press desk
```

打开终端显示的地址，导入后选择「本地预览」试读完整引擎生成的本期网站。也可以在命令行构建虚构样刊。

```sh
python3 -B -m curiosity.press build --input examples/press.json --output out
```

打开 `out/index.html`。换成自己的稿件时，使用一个新目录。多期存档、切换 AI 和兼容的旧版选稿流程见[架构说明](docs/ARCHITECTURE.md)。

### 多期网站里有什么

- 当期头条、分栏选读、日期归档、上下期、专题页、原文跳转、推荐理由、[研究笔记和图片署名](docs/RICH.md)。
- 搜索往期的标题、摘要、来源、日期和栏目。收藏保存在当前浏览器，跨设备不会同步。
- 经典与 Folio 两种版式，纸色、薄荷、夜读三种配色，支持自定义强调色。RSS、Atom、站点地图和结构化元数据随站生成。
- [扩展指南](docs/EXTENSIONS.md) 展示如何添加 CSS 主题、栏目焦点、阅读清单和独立信息模块。[贡献指南](CONTRIBUTING.md) 欢迎设计、选稿方法、代码和新想法。

</details>

<details>
<summary>能用自己的品牌经营吗？</summary>

[MIT 许可](LICENSE)允许修改、再分发和商用，保留规定的版权及许可声明。可以在自己的站点添加赞助或订阅链接，独立选择托管服务和经营方式。项目不提供收款、付费墙或收益保证。公开站点的内容可被任何人阅读。商业站请选择允许相应用途的主机，参阅 [GitHub Pages 限制](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) 和 [材料授权说明](NOTICE.md)。

</details>

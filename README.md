# Curiosity Press

**Bring your own AI. Create your own curiosity newspaper.**<br>
带上你自己的 AI，创建一份属于你的好奇心日报。

[**启动私人编辑部**](#私人编辑部) · [试做一期](https://montaneh.github.io/curiosity-press/) · [**发布我的日报网站 →**](https://montaneh.github.io/curiosity-press/#publish) · [翻阅多期样报](https://montaneh.github.io/curiosity-press/sample/) · [下载项目 ZIP](https://github.com/montaneh/curiosity-press/archive/refs/heads/main.zip) · [English](docs/EN.md) · [贡献一个想法](CONTRIBUTING.md)

## 日报做好了，怎么让别人读到？

**[打开发布指南，生成自己的上传链接和读者网址](https://montaneh.github.io/curiosity-press/#publish)**。填入 GitHub 用户名就能看到各步入口。下载或预览只在本机完成，提交定稿后才会公开。

| 你目前看到的内容 | 下一步 |
|---|---|
| 网页编辑台的「审稿出刊」 | 核对后点 **下载 press.json**，按下面三步发布。 |
| 私人编辑部的「本机已归档」 | 在「历史归档」点 **下载最新一期 press.json**，按下面三步发布这一期。想一次带上全部往期，可[发布整站 ZIP](docs/PUBLISH.md#用网站-zip-上线)。 |
| 私人编辑部的「确认并公开发布」 | 已绑定个人副本，**跳过手动上传**。预览后确认公开发布，等「已校验」再分享「读者网址」。[查看自动发布流程](docs/DELIVERY.md) |
| 手里只有网站 ZIP | [直接上传网站 ZIP](docs/PUBLISH.md#用网站-zip-上线)。网页编辑台导出的 ZIP 只有一期，同址更新会替换上期。 |

### 用 GitHub Pages 发布第一期

1. **首次建站。** [创建自己的副本（Fork）](https://github.com/montaneh/curiosity-press/fork)，保留名称 `curiosity-press`。在自己的副本打开 **Actions**，按提示启用。到 **Settings → Pages → Build and deployment → Source** 选择 **GitHub Actions**。
2. **上传定稿。** 回到副本首页，点 **Code → Add file → Upload files**。只上传 `press.json` 到 `main` 根目录，与 README.md 同级。核对后提交到 `main`。**提交会公开文件，请勿上传私人备份、AI 原始回稿或项目 ZIP。**
3. **分享网址。** 在 **Actions → Curiosity Press** 查看进度。等 **deploy** 成功，到 **Settings → Pages → Visit site** 打开报纸。核对日期和头条后，把这个网址发给读者。默认是 `https://你的用户名.github.io/curiosity-press/`。

**第二期起**，用新的出刊日期和新内容，再上传同名 `press.json`。读者网址不变，已发布的往期自动归档。[打不开网站怎么办？](docs/PUBLISH.md#常见问题)

想每天审完稿直接发布？在[私人编辑部首次设置](docs/DELIVERY.md#发布之前)时绑定个人副本并配置本机 Git，之后每期确认即可。

![虚构样刊「潮汐观察报」，展示报头、头条、推荐理由和双栏排版](docs/folio.jpg)

**一份每天为你的好奇心而生的报纸。**<br>
*Your curiosity. Your sources. Your daily newspaper.*

你正在对什么感到好奇？今天的世界有什么值得你知道？什么信息可能让你产生一个新的想法？

## 私人编辑部

**一次告诉 AI 你关心什么。以后打开编辑部，直接审今天的稿。** 你可以换 AI、换版式或带走整份报纸，历期内容和个人笔记跟你走。

> 我是一名景观设计师，对城市更新和海岸生态感兴趣。旧码头改成公园后，怎样给候鸟留出栖息地？请从我给的海洋观测站、设计师项目记录和本地报道中选稿。每天 8 点半前后备好 5 篇以内的中文日报。优先一手记录，合并转载，每篇说清值得我实地观察的一个细节。没有新证据就少选。

1. **打开编辑部。** [下载 ZIP](https://github.com/montaneh/curiosity-press/archive/refs/heads/main.zip) 并解压。准备好 Python 3.10 或以上版本，Mac 双击 `Start.command`，Windows 双击 `Start.bat`。也可在解压目录执行 `python3 -B -m curiosity.newsroom --open`。点「一键试用虚构编辑部」即可离线审稿、归档和试读。
2. **一次设定。** 说说你对哪些领域感兴趣、信任哪些来源、怎样挑选文章。也可以介绍你的职业、爱好或正在做的事，让 AI 按你关心的问题划分栏目。无需真实姓名。把「一次性设置指令」交给常用的 AI，粘回它整理好的设置包，核对后保存。想**确认后自动更新公开网站**，首次保存前先[准备自己的 GitHub Fork、Pages 和本机 Git 凭据](docs/DELIVERY.md)，填入自己的用户名。留空则只在本机生成网站。
3. **委托备稿。** 有能读写本机文件且支持定时任务的 AI 助手，就把「交给 Agent 定时备稿」指令交给它，确认它已获得授权并实际设好任务。也可选择下面的订阅方式。日常无需再传上期文件。
4. **每天只处理编辑判断。** 看来源覆盖和原文，设头条、删稿，或写下「第二篇把原始数据补上，删去第三篇」让助手领取修订。核对最新预览后确认。系统归档并按你选择的渠道出刊，绑定 Fork 时会检查线上结果。

[中文设置与交稿说明](docs/BRIEFING.md) · [发布准备和故障恢复](docs/DELIVERY.md) · [完整教程 / English](docs/NEWSROOM.md) · [Agent Skill](skills/curiosity-press/SKILL.md)

![本机编辑部的首次设置页面，用一段话描述自己的报纸](docs/newsroom.jpg)

## 让谁来备稿

| 你已经有 | 设置一次后能做什么 | 需要注意 |
|---|---|---|
| 能操作文件并定时运行的 AI Agent | 按日或每周日读取委托，核对指定网页或订阅，送回待审稿和逐源检查记录 | 由你在 Agent 中授权任务。修订需要助手再次读取委托 |
| 公开 RSS 或 Atom | 启用本机自动备稿，按日期、关键词和往期链接筛选 | 保持服务运行。摘录模式不需要 AI，也不会理解自由文本规则 |
| 公开订阅和兼容的模型接口 | 按兴趣和编辑标准选稿，写摘要和推荐理由 | 需要自备接口，可能产生费用。模型只看到订阅提供的材料 |
| 只有普通聊天窗口 | 可完成首次设置，也可[打开网页编辑台试做一期](https://montaneh.github.io/curiosity-press/) | 聊天窗口无法自行定时读写本机，需要手动交接稿件。[单期指南](START-HERE.md) |

联网和定时备稿默认关闭。没有合适的新稿就不出刊。私人编辑部的定时任务只准备草稿。旧版[无人值守出刊流程](docs/AUTOMATION.md)单独提供，不要给同一份报纸同时启用。

## 你拥有的五项资产

| 资产 | 你可以长期保留什么 |
|---|---|
| My Interests | 想持续追问的问题，可以随时调整方向 |
| My Sources | 自己指定的入口、栏目、关键词，以及每期已查、受阻和未查的记录 |
| My Editorial Rules | 取舍、排除、证据标准、篇数和阅读节奏 |
| My Archive | 可搜索的已刊文章、私人阅读笔记和可迁移备份 |
| My Newspaper | 刊名、署名、风格、栏目、订阅、站点地址和完整网站 ZIP |

**私人备份仅供自己保存。** 公开网站只使用已确认的刊物设置和选入的稿件。刊出的原文网址、来源、署名和推荐理由会公开。发布前检查隐私、引用和素材许可。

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

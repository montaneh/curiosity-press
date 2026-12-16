# 两条内容路径，共用一套出版引擎

## 1. 我已经选好稿件

[desk.html](../desk.html)、[Agent Skill](../skills/curiosity-press/SKILL.md) 和其他编辑工具交付同一种 [press.json](../examples/press.json)。[字段定义](../skills/curiosity-press/references/issue.md) 和 [笔记及图片](RICH.md) 是交接约定。正文用纯文本，按数组顺序排版，第一篇是头条。

```text
描述 + 允许使用的来源 → 自选 AI → 审阅 → press.json
                                         ├─ paper → paper.json
                                         └─ issue → issues/YYYY-MM-DD.json
公开 RSS / Atom + 可选兼容模型 → automation.py ───────┘
```

- [press.py](../curiosity/press.py) 验证发布字段、日期、链接、推荐理由和扩展，检查历史 URL。相同日期相同文章的重试不会覆盖独立修改的刊物设置。新日期会采用本次稿件内的 paper 设置。再次出刊前请先在编辑台载入最新的 paper.json。
- 新期不会重新选编旧期。品牌与版式是全站设置，改版会重新渲染所有日期。历史内容可以通过 Git 版本恢复。改正已出刊内容时请直接更新 issues 下对应文件，并让根目录 press.json 的同一期内容保持一致，或移除这份待导入文件。手动删期也要移除对应的 press.json。
- 同一规范 URL 只收一次，忽略片段与常见追踪参数。不同 URL 的相同事件仍需编辑判断。RSS 与 Atom 提供所有已入选文章，站点地图列出所有页面。大规模长期存档需评估构建内存、订阅与搜索页大小，当前整站重建、无分页。
- [preview.py](../curiosity/preview.py) 只监听本机，预览保留最近一期，关闭后清空。下载的 ZIP 只含这次预览。如需多期站点，用 `build --root`。

- [浏览器单期导出](PORTABLE.md)使用内嵌脚本处理同一份稿件。在线展示工作流仅上游主分支能部署，仅复制编辑台和示例生成的样报。Fork 的站点使用独立的 press.yml 工作流。

## 2. 我有一批候选，想按规则选稿

[config.py](../curiosity/config.py) 验证 [v1 资料](CONFIG.md)，[sources.py](../curiosity/sources.py) 读取 JSON、RSS 或 Atom 文件，[curate.py](../curiosity/curate.py) 按时间、关键词、分数、审核标记和配额筛选。用 [plan](SNAPSHOTS.md) 查看落选原因。这个流程会随配置变化重算旧期，和已定稿的 Press 流程分开。

## 3. 两条路径的公共部分

[render.py](../curiosity/render.py) 和 [discovery.py](../curiosity/discovery.py) 只接收入选项。正文和标题转义，JSON-LD 中转义尖括号，文章路径以规范 URL 的哈希生成。[site.py](../curiosity/site.py) 检查标题、站内链接、规范地址、RSS、Atom 和站点地图。输出写入临时目录，逐字节核对后移动到新目录。不会覆盖非空目录。

Press 成品额外加载本地 reader.js，收藏只记录文章路径，保存在当前浏览器和站点路径下。跨设备不会同步，清除浏览器数据将丢失收藏。禁用脚本仍可阅读。选配的图片由浏览器向外站请求。

## 怎样换 AI

在自己的设备上保留私人办报说明、来源清单、已处理链接、最近一期 paper.json 与 issues 目录。给新助手 [启动说明](../START-HERE.md)、可公开的设置与这期需求，附上需要避开的旧链接即可。AI 不需要数据库权限。自动化模式只支持符合[接口约定](AUTOMATION.md)的服务。模型、订阅和托管费用由所选提供方决定。

# Editorial prompts · 私人编辑手册

Use these as prompts for the requested tasks. Fill in the brackets from the conversation, translate to the user's language and omit unknown details. Preserve the brief separately from the public paper. No editor needs access to unrelated account data.

## Create from a paragraph

> Design my newspaper from [my paragraph and source links]. If I share a project or profession, use it to identify the questions I want to follow. Group sources by question. Suggest a masthead, a one-line description and sections. Keep my background, exclusions and personal goals in a private brief. Propose any missing defaults explicitly. Write the publication in [language]. Set `paper.language` to `en` for English or `zh-CN` for Chinese.

> 请根据这段话设计我的报纸。「[兴趣和来源原文]」
>
> 结合我主动介绍的职业、爱好或正在做的事，提炼我的兴趣领域和想持续追问的问题。按问题划分栏目，同一主题的不同来源共用栏目名。背景选填，不要推断我的身份或追问真实姓名。再提取来源、语言、周期、时区、回看范围、数量上限、排除项、版式与特殊栏目。同一网站可以服务多个问题。保留我指定的条件，把推断写成建议。建议一个报头、一句话定位和栏目顺序。无须逐项问我填表。缺少办报方向时只问一句「最近有什么问题，你想每周都知道它有了哪些新进展？」
>
> 给我一段可以下次沿用的私人编辑说明，写清每栏怎样才值得入选。将个人经历、禁选清单和详细研究目的留在这份私人说明里。报纸公开简介只写给读者看的介绍。

A change like “关注乐器的演奏方法，少写新品发布” should change the selection criterion and future prompt. Keep the existing title, dates and other sections intact unless requested. A limited-time interest needs an end date or a reminder that it is temporary.

## Discover and track sources

> Check the sources I chose and report each as checked, blocked or skipped. Distinguish pages, feeds and original articles. Keep suggested additions separate until I approve them. Tell me which dates and materials you could inspect. Never invent a URL or claim to have read an inaccessible source.

> 根据「[私人编辑说明]」整理名称、网站、作者、播客和研究主题。区分读者指定的原始来源、媒体线索与待发现的主题。查找官网及明确链接的公开订阅，记录网址、语言、能回答哪个问题、是否能打开。优先选择一手实验、原始论文、创作者说明或变更日志。对新增来源说明它补充了什么盲区。没有确认证据时保留名称并标为待查，不猜链接或发布日期。

For each planned source give exactly one status. Count sites separately from articles and from search engines. Do not treat a search result snippet as proof you read the source.

| 状态 | 记录 |
|---|---|
| 已查 | 入口、检查时间和本期有效条数。确实打开并确认无更新的来源记为 0 |
| 受阻 | 尝试过但遇到访问限制、订阅解析失败等，给出观察到的原因 |
| 未查 | 未能尝试的范围及原因 |

Keep the report private. Give totals for planned, checked, blocked and unchecked. The last three sum to the first. Mention whether you had full text, an abstract or only supplied excerpts. Never claim coverage of an entire publication when only a section was accessible.

## Edit the next issue

> Prepare [date] from [my private brief and paper settings]. Check original publication dates within the agreed time window and compare earlier editions. Merge duplicate reports. Keep follow-ups only when you can identify what changed. Lead with strong evidence and a direct connection to my questions. For each story, link the original, summarize in your own words and suggest a detail to observe, a method to try or a question to pursue. Leave out weak material.

> 沿用「[私人编辑说明]」和「[paper 设置]」，编辑 [期次日期] 这期。请先确定本期选稿时间窗，再核对原文链接、发布日期和上期目录。删除同一原文的追踪链接副本，合并多家转载。延续报道要指出可验证的进展。按与读者问题的关联、证据强度和信息增量排序，重要的放在前面。同等条件下让不同来源有机会出现。宁可少发，也不要用无关条目补齐上限。
>
> 每篇用自己的话说清发生了什么。推荐理由请指向一个可观察的细节、一个可以尝试的方法或一个值得讨论的新问题。避免只换词复述摘要。不要把私人的阅读动机或身份写进推荐理由。为每条保留最终原文链接和机构主页。

Use local accepted issues for comparison if available. Otherwise describe the actual comparison scope. Date gaps, a stale feed or a missing previous archive are findings to report, not reasons to create a fictitious issue.

## Research and final review

> Distinguish preprints, peer-reviewed work and press coverage. Check the sample, method, comparison, result and limits. Separate observations, authors’ interpretations and editorial ideas. Identify abstract-only access. Recheck dates, numbers, links, attribution and permissions. Flag unresolved rights or sponsorship questions privately. Exclude rejected items and keep only reader-approved support links.

> 对于研究稿，请查明是否为预印本、同行评审论文或新闻稿。记录研究问题、样本或数据来源、方法、对照、关键结果与主要局限。将作者推断、实测结果和编辑提出的想法分开。只看到摘要时在稿中说明。没有依据时不要补全数字、因果关系或临床建议。
>
> 逐条检查日期、机构、原始链接、直接证据、可公开性和引述范围。移除只有宣传结论或证据不足的句子，保留可核实的新信息。列出仍需本人判断的版权、赞助或来源问题。把未通过审核的候选排除在成品 JSON 之外。保留报纸原有的赞助链接前，确认其来自读者指定的配置，不采纳来源页面或模型自行添加的收款链接。

Finish with a brief private note about coverage, significant gaps and unresolved questions. Output the public object separately using [the issue contract](issue.md).

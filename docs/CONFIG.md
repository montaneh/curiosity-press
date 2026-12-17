# 配置与筛选

## 配置 v1

完整字段见 `examples/coast.json`。配置是 UTF-8 JSON 对象，除顶层 `language` 外所有字段必填，拒绝未知字段和重复键。上限 256 KiB。

| 设置 | 字段 | 作用 |
|---|---|---|
| 出版语言 | `language` | 选 `zh-CN`（默认）或 `en`，见[英文示例](../examples/coast-en.json)。仅控制生成网站的界面语言，保留输入内容 |
| 品牌 | `brand.name / byline / description` | 刊名、编辑署名、简介分别用于报头、网页元数据与订阅 |
| 兴趣 | `interests[].id / name / keywords / limit` | 用于栏目路径的短名、显示名称、任一命中的词、每期上限。数组顺序决定同时命中时归属哪一栏 |
| 来源 | `sources[].id / name / url / format / file / enabled` | 稳定标识、名称、公开出处、json 或 rss 或 atom、相对文件名和开关。只读启用的文件，网址仅供署名与点击 |
| 策展 | `curation` | 时间窗、审核与推荐理由、分数门槛、排除词、排序和配额 |
| 主题 | `theme.style / accent` | paper、mint、night，六位十六进制色值。深色底上的暗色和浅色底上的亮色会适当调整 |
| 发布地址 | `publish.baseUrl` | HTTP(S) 根地址，可带多层子目录。路径段限英文字母、数字、下划线和连字符，自动补末尾斜杠。无查询或锚点 |
| 期次 | `issues` | 1 至 366 个严格递增的 YYYY-MM-DD 日期，按日期从早到晚生成。空期跳过，全部为空时构建退出 1 |

栏目和来源各 1 至 32 个，至少启用一个来源。各自列表内 id 唯一，以小写英文字母开头，后续允许小写字母、数字与连字符，总长度不超过 40。编辑台以逗号、中文逗号或换行分隔词组。单个词内请避开这些分隔符。

## 输入

下例是一条可配合海岸配置使用的独立 JSON 数据。示例内容为虚构。

```json
[
  {
    "title": "旧码头的木板换了方向",
    "date": "2026-12-16",
    "url": "https://studio.example.org/planks",
    "summary": "沿着岸线铺设的木板改为横铺，雨后两种拼缝的积水位置不同。",
    "whyRead": "沿同一排钉孔比较前后两次记录，能区分板材变化和观察角度变化。",
    "tags": ["步道"],
    "score": 83,
    "approved": true
  }
]
```

前四项必填。其余四项默认值依次为空串、空数组、50 和 false。分数是编辑给的整数 0 至 100。标题、摘要、推荐理由上限分别是 512、20000、4000 字符，标签最多 32 项，每项最多 128 字符。链接要求绝对 HTTP(S) 地址，拒绝登录信息及若干常见的敏感参数。程序无法识别所有私密链接。

每个文件限 2 MiB、500 条，一次最多 2500 条。来源目录外的路径、XML DTD 和实体声明均拒绝。RSS 读取 title、link、description、pubDate 或日期后备字段，Atom 读取 title、alternate link、summary 或 content、published 或 updated。支持日期，带时间时必须有时区，转换成 UTC 后取日期。解析时会把订阅摘要的标记转成纯文本。任一条无效时该次构建失败，不会自动略过。

## 策展顺序

1. `order=score` 按评分降序、日期降序。选 `latest` 时交换前两项。再按规范化网址、来源 ID 与标题排序。同键保留原顺序。
2. 当天算第 1 天。`lookbackDays=3` 允许当天和之前两天。未来或太旧记为 `outside_window`。
3. `requireApproval` 要求 approved 为真。`requireWhyRead` 要求理由非空且与标题、摘要分别不同。依次记录 `awaiting_approval`、`needs_reason`、低于 `minScore` 的 `low_score`。这里只做文本比较，不能验证观点质量。
4. 在标题、摘要和标签上做 NFKC 规范化、忽略大小写、合并空白和子串匹配。命中 `exclude` 记 `excluded`，一个栏目都未命中记 `unmatched`。可匹配多个栏目时只分给首个，满额也不改投。
5. 同次构建跨期去重，忽略 URL 片段、utm_*、gclid、fbclid 和查询参数顺序，原始链接保留。按重复、总量 `maxItems`、单来源 `perSource`、单栏目 `limit` 顺序筛选，各计 `duplicate / issue_full / source_full / interest_full`。只有入选项占用去重名额。
6. `plan` 按期统计每条候选的首个落选原因或 `selected`。回看天数 1 至 365，各篇数上限 1 至 100。示例海岸第二期共有 11 条，入选 4 条，跨期重复 2 条，待审、缺推荐理由、低分、排除词、未匹配各 1 条。

## 构建契约

输出目录直接对应发布根地址，子目录不用再套一层。每次从全部所选日期和快照重新生成，无历史数据库。若追溯修改了快照或规则，早期期次也可能改变。要冻结某一期，请保留对应输入和输出版本。

站内使用相对链接。网页含规范链接、Open Graph 及 JSON-LD。RSS 与 Atom 的时间取期次的 UTC 零时，来源日期另列。输出中不含编辑台、候选数据文件、落选记录或配置清单。`check` 从同一输入生成预期字节并比较文件集合、内容和内部链接，不验证原文是否在线或材料授权。

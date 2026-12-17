# 自选订阅源，自动出刊

**本页介绍可直接公开发布的旧版工作流。** 只想定时收稿并保留逐期确认权，使用[私人编辑部备稿方式](BRIEFING.md)。不要为同一报纸开启 `PRESS_AUTO` 或手动勾选 `collect`。带有 `.press-approval.json` 的站点会阻止直接采集出刊。

普通离线构建不会联网。需要无人值守出刊时，可以让定时任务运行 `python3 -B -m curiosity.automation`。这个命令读取你指定的公开 RSS / Atom，生成一份期次 JSON。它自己不写 Git、不发布，也不会登录聊天产品。

选择英文时，在 `automation.json` 和 `paper.json` 两个独立文件的顶层分别设置 `"language": "en"`。前者控制模型指令和摘录标签，后者控制读者网站，两者默认值均为 `zh-CN`。摘录不翻译来源正文。[English settings](../skills/curiosity-press/references/automation.md)

## 先试做一期

把以下说明发给自己的 AI，附上公开来源和兴趣。逐个核对 AI 给出的订阅地址，尤其是网站首页和 XML 订阅链接的区别。

> 帮我根据下面的兴趣和来源整理一份 Curiosity Press 自动出刊配置。按下面示例的字段输出纯 JSON。只保留可以核实、无需登录或密钥的公开 RSS 2.0 或 Atom XML 链接。请区分官网和订阅链接。无法读取 XML 时先列出待核实项，不要猜链接。按我的语言和偏好设置每个来源的栏目和筛选词。把我的个性化编辑要求概括到 brief 中，去掉私人信息。

以下是文件 `automation.json` 的结构。示例域名仅供演示，请换成你核实过且允许使用的订阅地址。

```json
{
  "schedule": "daily",
  "mode": "excerpt",
  "maxItems": 8,
  "brief": "用中文写，优先介绍观察方法。每篇给出一个值得动手试试的理由。",
  "feeds": [
    {
      "name": "屋顶日志",
      "url": "https://sky.example.org/feed.xml",
      "format": "rss",
      "section": "观星笔记",
      "keywords": ["星图", "月亮"]
    },
    {
      "name": "街角笔记",
      "url": "https://studio.example.org/atom.xml",
      "format": "atom",
      "section": "夜间设计"
    }
  ]
}
```

建议先放在本地 `private/` 目录，用新文件审阅结果。项目根目录执行以下命令。

```sh
python3 -B -m curiosity.automation --settings private/automation.json --output private/draft.json
```

生成的文件含 `date` 和 `articles`。核对标题、原文出处、推荐理由和转载条件，再按项目主文档的方式加入已确认期次。没有符合条件的内容时不会创建文件。再次运行请选择未使用的文件名。

## 如何筛选

- `schedule` 选 `daily` 每天出刊，选 `weekly` 只在 UTC 星期日出刊。时间由外部调度器决定。默认按 UTC 日期，传 `--date YYYY-MM-DD` 可以指定期次日期，仍会检查星期。来源时间也会转成 UTC 日期。
- 日报覆盖当天与前一天，周报覆盖当天及往前七天。两个时间窗在交界日有重叠，避免漏掉上次运行之后发出的内容。指定 `--history` 时，会排除该目录里已有期次的文章 URL，忽略常见追踪参数、片段与查询参数顺序。不同链接可能仍指向同一事件。
- `feeds` 接受 1–12 个公开订阅，每个指定一个栏目。`keywords` 可省略。提供时，任一词出现在标题、摘要或标签即匹配，忽略大小写并规范化空格。建议同时写出外文关键词。
- `maxItems` 为 1–25。先按日期倒序，同日按来源顺序和来源中的原顺序排列。不打开单篇文章，不访问订阅返回的其他地址。
- `mode: "excerpt"` 使用订阅中的标题和最多 140 字的纯文本摘录，标出自动选入的栏目。只按关键词和日期筛选，不调用 AI，也不执行 `brief`。请先确认摘录、转载和署名条件。
- `mode: "ai"` 将 `brief` 和前 32 个候选的编号、栏目、来源名、标题、日期及最多 600 字订阅摘要交给模型，一期最多请求一次。模型可以调整顺序、舍弃文章、编写摘要和推荐理由。程序按编号保留原始链接、标题、日期及署名。没有全文核验，AI 仍可能出错或受恶意文本影响，建议先人工审稿。

## 带上自己的模型

AI 模式需要具备 Chat Completions 兼容接口的服务，要求返回 `choices[0].message.content` 文本。把连接信息放入运行环境，公开仓库不要提交任何密钥、私人偏好或私密订阅地址。

| 环境变量 | 内容 |
|---|---|
| `PRESS_AI_URL` | 完整的受信 HTTPS 接口地址，例如 `https://api.example.org/v1/chat/completions`，不要带查询参数 |
| `PRESS_AI_MODEL` | 服务提供的模型名称 |
| `PRESS_AI_KEY` | 仅在该服务使用的 API 密钥，经 Authorization Bearer 请求头发送 |

`brief` 在 AI 模式中必填，最多 3000 字。调用前需确认允许把订阅内容发给该模型，费用按所选服务结算。只希望用现有聊天窗口时，请走项目的手动对话与导入流程。

## 接入自己的调度器

把已确认期次放在一个独立目录里，按 `YYYY-MM-DD.json` 命名。将一个**已存在**的目录传给 `--output`，程序会自行选择期次文件名。例如本地运行以下命令。

```sh
mkdir -p private/issues
python3 -B -m curiosity.automation --settings private/automation.json --history private/issues --output private/issues
```

当期期次已存在、周报日期未到、没有新稿或模型返回空选集，均正常退出且不会写文件。订阅获取、解析或模型输出校验失败时，整期停止，返回非零状态。自动任务应设置总超时，串行运行，只在新稿生成并通过站点校验后提交。希望每期都审稿时，让任务写入独立草稿目录，把 `--history` 指向已发布期次。

## 网络约束与排查

仅支持公开 IPv4 可达的 HTTPS 443 地址、ASCII URL、UTF-8 订阅，不跟随重定向，不通过代理。请直接提供最终 XML 地址。单个响应上限 2 MiB，每个订阅最多 500 条。缺少日期、摘要、原文地址，或 XML、日期格式不兼容，都可能使整个订阅解析失败。先用一个来源试跑，再按日志里的来源编号定位失败项。日志避免回显远端返回的原始内容与密钥。

只有你确认的运行环境可以设置 API 地址。不要允许未审核的第三方修改自动化脚本、工作流或接收密钥的服务地址。若选择把 `automation.json` 和期次文件放进公开仓库，文件内容和提交历史都会对外可见。公开链接里也可能含有私密标识，程序无法自动识别所有情况。

## Fork 中启用

见 [GitHub Pages 工作流与开关](PUBLISH.md)。首次请手动发布一期；定时运行需要 main 根目录的 automation.json 和仓库变量 PRESS_AUTO=true。AI 模式的三个值放在 Actions 的 Secrets 中。未开启时仅可手动触发采集，单纯上传 press.json 不会调用模型。

订阅覆盖清单、数字与推荐理由的检查机制见[出刊前自查](QUALITY.md)。

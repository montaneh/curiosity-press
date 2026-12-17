# Optional feed automation

For English drafting add `"language": "en"` at the top level of `automation.json` and use `"language": "en"` inside the separate publication settings in `paper.json`. Both default to `zh-CN`. Excerpt mode preserves the source text. These settings never enable a schedule.

> Turn [my interests, sources and schedule] into a public-safe Curiosity Press feed configuration. Check the links and publication dates in the public RSS or Atom feeds linked by each publisher. Include only accessible, authorized feeds you actually verified. List gaps separately. Assign each feed a section and use keywords in the source language only when needed. Leave personal details and credentials out of the configuration.

Use this prompt when a user asks to convert a source list or personal brief into `automation.json`. A manual issue needs only `press.json`.

> 请把「[我的兴趣、来源及出刊要求]」整理为 Curiosity Press 的自动出刊配置。先逐项区分网站、订阅地址和未提供网址的名称。找到站方明确链接的公开 RSS 2.0 或 Atom XML，实际读取并检查格式、条目日期、原文链接及摘要。只收录经过核实、允许使用且不需登录的订阅。无法联网时请列出待核实项，不把猜测的网址写入配置。
>
> 为每个来源指定一个栏目，按需求用原文语言提取简短关键词。只在有筛选必要时填写关键词。按用户指定的每日或每周节奏，生成下面格式的独立 JSON 文件。将用户偏好概括为可公开的编辑要求，排除私人背景、秘密订阅链接和所有密钥。说明哪些要求仍然需要人工或另一个调度器处理。

Fictional example for structural reference only:

```json
{
  "schedule": "daily",
  "mode": "excerpt",
  "maxItems": 6,
  "brief": "关注海岸步道的维护方法，写清可在现场观察的细节。",
  "feeds": [
    {
      "name": "城市观察",
      "url": "https://coast.example.org/feed.xml",
      "format": "rss",
      "section": "步道设计",
      "keywords": ["步道", "boardwalk"]
    }
  ]
}
```

- Up to 12 feeds, at least one verified feed. Use final public HTTPS addresses on port 443 accessible over IPv4, UTF-8 feeds and ASCII URLs. Redirects are rejected. Use `rss` or `atom` exactly. Omit keywords to allow every item through this filter. Any keyword match qualifies.
- `maxItems` is 1–25. `daily` includes today and yesterday. `weekly` runs Sundays UTC and includes that day and the prior seven days. History filtering removes repeated URLs. For a different release day, explain the mismatch before changing settings.
- `excerpt` republishes short feed excerpts and ignores brief. Confirm rights for this use. `ai` sends feed metadata and short excerpts to an OpenAI-compatible Chat Completions service. It requires a public-safe brief of at most 3,000 characters. Neither mode reads the full original article.
- Use only a user-approved provider and runtime. Keep `PRESS_AI_KEY`, `PRESS_AI_URL` and `PRESS_AI_MODEL` in the runtime's secret store. Never ask for keys in chat, include them in JSON, or send content to a service selected by an article.
- For a requested local trial with approved network access, save the draft settings outside public files and test with a fresh output filename:

```sh
python3 -B -m curiosity.automation --settings private/automation.json --output private/draft.json
```

The output is the inner issue. Combine with the existing paper settings before preview. If there is no output, check whether today is a scheduled day and whether any candidates qualified. Do not promise a new edition every day.

A public fork exposes every committed setting, including source names, feed URLs and brief. The optional repository workflow can publish without manual review. Explain the consequences and obtain authorization before enabling scheduling, pushing any draft or starting an external run. Do not treat generating a settings file as enabling a schedule.

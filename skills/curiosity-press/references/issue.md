# Public issue contract

Use the [English example](../../../examples/press-en.json) or the Chinese example below. Optional `paper.language` accepts only `en` and `zh-CN`. The default is `zh-CN`. Keep the article text in the requested language and preserve original names, titles and quoted wording. Never put `language` inside `issue`.

Send one UTF-8 JSON object under 8 MiB, with the required keys shown. Use plain text and no comments. The draft is meant for review in desk.html. Anything included may become public, including the byline, any outbound support link, and the content of the recommendation. The example is fictional.

```json
{
  "paper": {
    "name": "候鸟来信",
    "byline": "河边编辑部",
    "description": "每周读懂一种城市里的鸟与建筑的关系。",
    "baseUrl": "https://press.example.org/",
    "style": "paper",
    "accent": "#17574b",
    "theme": "folio",
    "modules": ["spotlight", "reading-list"],
    "support": null
  },
  "issue": {
    "date": "2026-12-13",
    "articles": [
      {
        "title": "从两扇窗看见两片树林",
        "url": "https://field.example.org/glass",
        "date": "2026-12-11",
        "source": "街边自然笔记",
        "sourceUrl": "https://field.example.org/",
        "section": "城市观察",
        "summary": "观察小组分别在清晨和正午拍下两扇朝向不同的窗。相邻的树在玻璃上的倒影随光线变化。",
        "whyRead": "明早路过同一栋楼时，试着换一个角度看窗户。哪些树真的在窗后，哪些只是街道另一侧的倒影？"
      }
    ]
  }
}
```

- Keep paper settings consistent between issues. The paper object alone is paper.json. The issue object alone is issues/YYYY-MM-DD.json, with the date in the filename matching the issue.
- For desk.html choose `paper`, `mint` or `night` for style, a # and six hex digits for accent, `default` or `folio` for theme and a unique subset of `spotlight` and `reading-list` for modules. When requested, support may be an object with exactly label (1–60 characters) and url (HTTPS). Use null otherwise.
- Every text field needs visible content. Character limits are 120 for name, byline, section and source, 512 for description and title, 20,000 for summary and 4,000 for whyRead. Give an independent reason distinct from the title and summary.
- Use a public absolute HTTP(S) URL under 4,096 characters for each link. The sourceUrl is the publisher's homepage. The url is the specific original. Never include authentication parameters. For baseUrl use a clean site root with optional alphanumeric, hyphen or underscore path segments. When unknown, use https://press.example.org/ temporarily. Replace for deployment or let Pages set its own base.
- Include 1–100 articles in final reading order. Dates must be YYYY-MM-DD, source dates on or before the issue date. Use a new date for each new issue. The archive rejects repeated URLs across dates, including variants with reordered query parameters, tracking codes or fragments.

- Only if useful, add an optional article field `note` with a short `title` and a `text` field for methods, evidence and limits. For figures, consult docs/RICH.md before including any images. Do not guess rights.
- If only a feed update timestamp exists, label it as an update in the summary. Verify the source homepage separately from the feed ID.

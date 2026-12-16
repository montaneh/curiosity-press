# 给报纸做一套版式，或加一个阅读模块

想尝试新的信息呈现方式，可以先做一个只包含 CSS 的版式，或者一个只有几行 JSON 的栏目模块。两种扩展都放在自己的 Fork 里。它们使用同一组已入选文章，不影响选稿、日期、原文链接或订阅源。

## 先试内置组合

在 [编辑台](../desk.html) 试用虚构样刊，导入后选择 Folio 和焦点模块。下载的 `press.json` 中，下面是 `paper` 对象的一部分，保留原来的刊名等其他字段。

```json
{
  "style": "paper",
  "accent": "#006b60",
  "theme": "folio",
  "modules": ["spotlight", "reading-list"],
  "support": null
}
```

- `style` 决定底色，支持 `paper`、`mint`、`night`。系统会调整过亮或过暗的强调色。
- `theme` 决定版式，`default` 是基础网格，`folio` 是有木刻风报头、头版和双栏内文的版式。
- `modules` 只出现在首页和单期页。空数组可关闭全部模块。专题和正文页保留正常的阅读顺序。
- `support` 为 `null` 时不出现经营入口。

在私人编辑部和 Python 构建的读者网站上，启用 `spotlight` 后，单期至少 12 篇、分属至少 2 栏时，头条下方会出现[分栏导读](https://montaneh.github.io/curiosity-press/sample/)。点栏目名展开本期目录，点图或标题进入文章。导读按稿件顺序取各栏首篇，头条所在栏有第二篇时优先展示第二篇。使用稿件已有的图片，无图时显示文字。短刊保留紧凑的栏目索引。

内置编辑台只识别随项目提供的选项。新加的扩展可直接通过 `press.json` 和 Python 构建试验；若想让读者在表单中选用，请同时更新 `desk.html` 的选项、校验、生成指令及相应测试。旧版 `studio.html` 和 `examples/coast.json` 使用独立的 v1 采集配置，请勿把上述字段直接加进 v1 配置。

## 做一个栏目模块

设想你在一份城市周报里，只想把「城市设计」栏目的前三篇推荐理由单独列在页尾。创建 `modules/city-picks.json`。

```json
{
  "kind": "highlights",
  "title": "本周值得走访的三个地方",
  "section": "城市设计",
  "limit": 3
}
```

将 `paper.modules` 设为 `["spotlight", "city-picks"]`，按项目 README 的步骤生成网站。它会按当期的阅读顺序取最多三篇带推荐理由的文章。某一期没有匹配内容时，整个区块都会省略。

| kind | 效果 | 字段 |
|---|---|---|
| `cover` | 短刊显示栏目和篇数，多栏长刊提供可展开的分栏导读 | `kind`、`title` |
| `links` | 在正文列表后列出标题、来源、原文直达链接 | `kind`、`title`、`limit`、可选 `section` |
| `highlights` | 在清单中加上该文的 `whyRead`，跳过没有理由的文章 | 同 `links` |

标题最多 80 字，`limit` 是 1 至 100 的整数。可选的 `section` 逐字匹配栏目显示名称。每个模块只启用一次，最多 12 个，`cover` 最多一个。清单按照数组顺序排列。模块会得到 `.module-city-picks` 这样的类名，可以配合主题设置版式。

## 贡献一个风格模板

创建 `themes/quiet.css`，将 `paper.theme` 改成 `quiet`。例如，希望长文始终单列显示，可以写入以下样式。

```css
body { max-width: 55rem; }
.grid, .lead { display: block; }
.lead .reason { margin-top: 1.5rem; }
.brief h2 { font-family: var(--head); color: var(--ink); }
.module-city-picks h2 { color: var(--accent); }
```

构建器会先写入 [基础样式](../curiosity/style.css)，按需要拼接 [模块样式](../curiosity/extensions.css)，最后追加选中的主题。自定义主题可以使用 `--paper`、`--ink`、`--accent`、`--line`、`--gray`、`--head`、`--mono` 等变量。参考 [Folio](../themes/folio.css)。

资源文件名去掉后缀就是 ID。以小写英文字母开头，仅含小写英文、数字和短横线，最长 40 字符。主题名 `default` 保留。扩展不接受外部路径、软链接、HTML 模板或动态 Python 导入。主题 CSS 会原样进入公开站点，请先审查代码，避免引入远程字体、跟踪资源以及遮挡或伪装原文链接的样式。

## 添加赞助或订阅入口

在自己有权运营且允许相应用途的网站上，将 `paper.support` 设为下面的对象。演示地址需要换成由你核验过的公开 HTTPS 地址。

```json
{"label": "支持本刊", "url": "https://support.example.org/journal"}
```

每页底部会出现一个外链。文字最多 60 字，链接带 `rel="sponsored noopener noreferrer"`。收款、会员验证、订阅邮件和退款由站外服务处理。静态站本身不提供付费墙，公开构建内的文章任何人都可以阅读。请勿填写含密钥或个人会话信息的地址。

## 提交前检查

1. 在浅色、深色和窄屏查看首页、单期、栏目、归档与正文，测试长标题和无匹配文章的情况。
2. 用保留示例域名和虚构内容给出用法与效果图。明确介绍适合什么阅读场景。
3. 运行下方命令，确认未开启扩展的旧版样刊字节保持一致。

```sh
python3 -B -m unittest discover -s tests -v
python3 -B verify.py
```

需要全新交互或信息结构时，可在 [扩展实现](../curiosity/extensions.py) 中新增 `kind`。请同时提交校验、渲染、测试和示例。只将经过转义的入选内容写入页面，不执行输入中的指令。

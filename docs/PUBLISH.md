# 把做好的日报发布成网站

**每天办报，请先看[一次设置、每天审稿的图解](../README.md#私人编辑部)。** 首次[绑定个人网站](DELIVERY.md#发布之前)，再[授权 AI 定时备稿](BRIEFING.md#怎么选备稿方式)。之后在「今日审稿」预览并确认公开发布，等「已校验」后分享同一个读者网址。往期自动保留，不用每天上传文件。

## 手动发布单期

网页编辑台已经生成了报纸？点 **获取网址 → 下载网站 ZIP**，用自己的账号[上传并确认发布](#用网站-zip-上线)。把托管商提供的正式网址分享给读者。下载时不会上传内容。

如果你要用 GitHub 保存往期，[打开 GitHub 发布指南](https://montaneh.github.io/curiosity-press/#github)，填写自己的 GitHub 用户名就能看到各步入口。编辑台只生成链接，不需要你的密码或密钥。

## 先找到你要发布的文件

| 你在哪里做的报纸 | 发布入口 | 读者能看到什么 |
|---|---|---|
| [网页编辑台](https://montaneh.github.io/curiosity-press/)或离线 desk.html | 导入 AI 回答，核对原文、署名和授权，点「审稿和修改 → 保存可编辑稿」下载 **press.json** | 按下文上传这一期，网站保留已上传的往期 |
| 私人编辑部，只在本机归档 | 点「确认此版本并归档」并确认，打开「历史归档」，点 **下载最新一期 press.json** | 最新已确认的一期和确认时的刊物设置。没有上传过的旧刊不随文件公开 |
| 私人编辑部，已绑定 GitHub | 在「今日审稿」预览并点 **确认并公开发布 → 确认公开发布**，等待「已校验」，打开读者网址 | 已确认的报纸和往期。直接按[绑定与核验说明](DELIVERY.md)操作，**不要再走手动上传流程** |
| 已经有包含 `index.html` 的网站 ZIP | 跳到[用网站 ZIP 上线](#用网站-zip-上线) | ZIP 中的网页和资源会全部公开，请先检查 |

**请勿公开** `curiosity-room-private.json`、个人设置、来源核对报告、AI 回稿、账户信息或密钥。虚构示范供试读，先退出示范再用自己的资料办报。

[查看发布向导截图](publish.jpg)

## 首次设置 GitHub Pages

1. 登录 GitHub，[创建自己的副本](https://github.com/montaneh/curiosity-press/fork)。在 **Owner** 选你自己的账号，仓库名保留 `curiosity-press`，点击 **Create fork**。确认页面左上角是你自己的用户名。项目已有工作流，只创建副本不会发布报纸。
2. 进入自己的公开副本，打开 **Actions**，如果出现启用提示，检查工作流后允许运行。
3. 打开 **Settings → Pages → Build and deployment → Source**，选择 **GitHub Actions**。保留已有的发布工作流，不用创建新的模板。见 [GitHub 的 Pages 设置说明](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)。

## 每期上传一份定稿

1. 在自己的副本点 **Code**，切换到 `main`。留在能看到 README.md 的最外层，点 **Add file → Upload files**。也可以从[GitHub 发布指南](https://montaneh.github.io/curiosity-press/#github)直达「上传定稿」。
2. 只选审核过的 `press.json`。检查文件名没有变成 `press (1).json` 或 `press.json.txt`。核对目标账号、内容和署名，填写提交说明，选择直接提交到 `main` 并确认。**提交后文件会立即进入公开的 Git 历史，即使建站失败也可能被他人看到。** 若只能提议更改，需等它合并到 `main` 才能触发发布。[GitHub 上传文件说明](https://docs.github.com/en/repositories/working-with-files/managing-files/adding-a-file-to-a-repository)
3. 点 **Actions → Curiosity Press**，选择和刚才提交对应的运行。等 **build** 和 **deploy** 都成功。只看到测试通过或绿色的 **Verify editions**，还不能确定报纸已经上线。
4. 到 **Settings → Pages → Visit site**，复制浏览器打开的报纸网址。默认是 `https://你的用户名.github.io/curiosity-press/`。用无痕窗口核对刊名、日期、头条、正文和往期，再分享给读者。[GitHub 网站访问说明](https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site)

**下一期只重复这一节。** 使用新日期和新原文，把同名 `press.json` 更新到相同位置。系统保存 `paper.json` 和 `issues/YYYY-MM-DD.json`，网站地址保持不变。读者可以从首页找到往期。保留 `issues/`，无需手动改网站文件。GitHub Pages 构建会使用实际发布地址生成订阅和链接。

**希望以后每期审完直接发？** 请在新建私人编辑部时按[首次绑定说明](DELIVERY.md)操作。现有本机编辑部不能直接补绑。已手动发布过的仓库需要先核对历史一致性，不能用空编辑部覆盖往期。绑定流程会检查 `.press-approval.json`，请勿同时手动上传稿件或开启 `PRESS_AUTO`。

## 用网站 ZIP 上线

先打开压缩包检查。最外层应有 `index.html`。网页编辑台「获取网址 → 下载网站 ZIP」只包含本期，文件名类似 `newspaper-2026-12-16.zip`。在私人编辑部「历史归档」下载的「已出刊网站 ZIP」包含**全部已确认期次**。从 GitHub 下载的项目源码 ZIP 不能直接当成报纸网站。

可以用支持静态网页的托管服务。例如，用 [Cloudflare Pages 的拖放上传](https://developers.cloudflare.com/pages/get-started/direct-upload/#drag-and-drop)时，无需先创建 GitHub 副本。

1. 登录自己的 Cloudflare 账号，打开 [Workers & Pages](https://dash.cloudflare.com/?to=/:account/workers-and-pages)，选择 **Create application → Get started → Drag and drop your files**。选一个站名，上传**网站 ZIP** 或包含 `index.html` 的解压目录，确认后点 **Deploy site**。这会把文件发给托管商并公开。
2. 打开服务给出的正式网址，检查首页和文章。下次在同一个站点点 **Create a new deployment**，选择 **Production**，上传新版网站。单期版会替换旧刊。整站版只会保留这次压缩包中的期次。
3. 首次快速下载无须事先知道网址，文件中不含 RSS 或站点地图。需要这些功能时，在审稿页展开「已有网址，生成订阅和站点地图」，填写真实「发布根地址」，在该栏点「下载单期网站 ZIP」后重新部署。私人编辑部使用归档时的设置，改动地址后要在下一期确认并重新导出才会生效。已有自定义域名时，建议首次导出前就填好。

## 定时出刊 · 明确开启

先用手动稿件成功上线。按[订阅与 AI 设置](AUTOMATION.md)准备可公开的 `automation.json`，放在根目录。使用 AI 模式时，把 PRESS_AI_URL、PRESS_AI_MODEL、PRESS_AI_KEY 分别存入自己仓库的 **Settings → Secrets and variables → Actions → Secrets**。只用可信接口，检查接收内容的服务、模型成本和工作流代码。

1. 可先在本地试跑编辑和审稿。在 Actions 手动运行 Curiosity Press 并勾选 collect **会采集、归档并直接发布**，不是预演。
2. 若希望无人值守，在 **Variables** 新增仓库变量 `PRESS_AUTO` 值为 `true`。每日 UTC 00:23 尝试，周报只在 UTC 周日采集。定时任务可能延迟，并非准点服务。没有合适稿件时不创建空期。自动模式不逐条等待确认。
3. 需要暂停时删除该变量或改为 `false`。想每期审核就不要启用它，继续通过编辑台交稿。不要让不可信的代码或未审查的贡献访问密钥。

## 独立托管 · 包括商业站

在审稿页展开「已有网址，生成订阅和站点地图」，将发布根地址换成自己的实际网址，选择「下载单期网站 ZIP」。解压后把 index.html 所在目录的**内容**放到允许对应业务的静态托管服务，启用 HTTPS。[单期版](PORTABLE.md)覆盖同一地址会替换旧刊。想在独立主机保留多期，在构建环境运行下面的命令，发布目录选 out。每次在干净的工作目录构建，旧期文件应来自同一份存档。

```sh
python3 -B -m curiosity.press import press.json --root .
python3 -B -m curiosity.press build --root . --output out
```

不提供写回能力的静态主机不会替你保存新期次。先在本地导入并保存 paper.json 与 issues，再部署。不要将仓库根目录设成网站根目录。可设置[外部赞助或订阅入口](EXTENSIONS.md)，收款、会员和权限管理由独立服务提供。公开站点和公开仓库不能用来保密付费内容。

GitHub Pages 对在线业务、电商和以商业交易为主要目的的网站有限制，请读 [Pages 使用限制](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)。代码的 MIT 许可不替代内容、图片和服务的使用条款。

## 常见问题

- **看到 404 或旧刊**。检查 Pages 给出的正式网址和仓库名对应，打开本次运行确认 deploy 已成功且没有跳过。检查浏览器缓存和发布日期。
- **没有触发**。核对文件位置是否为 `main` 根目录的 `press.json`，且 Actions 已启用。修正设置后打开 **Actions → Curiosity Press → Run workflow**，选择 `main`，保持 `collect` 关闭。
- **无法保存往期**。工作流需要写入 `main` 以归档。仓库策略或分支规则禁止写入时，考虑改用[整站 ZIP](#用网站-zip-上线)。
- 站点配置失败时，核查 Pages 来源、写入权限和分支保护。[GitHub 工作流说明](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)
- 日期冲突或原文重复时，先查看 issues 目录，对照[归档规则](ARCHITECTURE.md)。不要为了绕过去重给链接加参数。
- 只改了渲染代码时，可手动重新运行部署。自动部署关注的是稿件、模块与主题。历史文章仍显示旧样式时，请确认实际网址与缓存。

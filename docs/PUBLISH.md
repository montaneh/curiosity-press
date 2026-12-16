# 出版第一期和第二期

**长期办报，想在审稿后直接发布？** 请先按[私人编辑部发布说明](DELIVERY.md)设置一次自己的 Fork。之后在本机确认即可。不要再上传单独的 `press.json`，也不要开启 `PRESS_AUTO`。检测到 `.press-approval.json` 时，部署要求本次构建和确认过的整站内容一致。下方是独立的手动方式。

## 无需安装，先做一期

打开[在线编辑台](https://montaneh.github.io/curiosity-press/)，也可以先看[虚构多期样刊](https://montaneh.github.io/curiosity-press/sample/)。将办报指令发给自己的 AI，在「导入稿件」中粘贴回答。格式有误时，把[修正指令](INTAKE.md)发回原对话。

核对原文和授权，选择「即刻预览」。用「下载 press.json」保留可编辑的稿件。只需要一期网站可直接[下载 ZIP 自行托管](PORTABLE.md)。这些操作都不会公开你的稿件。

## GitHub Pages · 个人公开阅读站

1. [Fork 项目](https://github.com/montaneh/curiosity-press/fork) 到自己的 GitHub 账户。保留 main 为默认分支。打开自己仓库的 **Actions**，确认启用工作流。先检查其中授权的操作。
2. 打开 **Settings → Pages → Build and deployment → Source**，选择 **GitHub Actions**。仓库策略需允许 Actions 写入自己的 main 分支，以便保存历史文件。禁止直接推送的团队请采用下方静态托管方式。
3. 打开 **Code → Add file → Upload files**。只上传审核过的 `press.json` 到 main 根目录并提交。**这个动作会公开文件并启动部署。** 不要上传私人兴趣原文、未采用的稿件、后台记录或密钥。公开 Git 历史可能长期留存，删除网页不能撤回历史。
4. 在 **Actions → Curiosity Press** 查看运行结果。成功后从 deploy 的输出进入实际网址。工作流使用 Pages 给出的基地址生成订阅和规范链接，支持仓库子路径。对照刊名、日期、第一篇和最后一篇，点开原文、归档和 RSS。
5. 下一期将上次的设置交给 AI，取一个新日期，再上传同名 press.json。工作流验证后保存 `paper.json` 和 `issues/YYYY-MM-DD.json`，只部署生成的 `out/`。失败时先看日志并核对已归档日期。部署失败但归档成功可在 main 手动重新运行工作流，不勾选 collect。

第一次只想试版式时，建议先本地使用虚构样刊。Pages 构建会替换 baseUrl，公开测试请在刊名和正文中明确注明虚构。仓库默认不带根目录稿件，Fork 后不会替你发刊。

## 定时出刊 · 明确开启

先用手动稿件成功上线。按[订阅与 AI 设置](AUTOMATION.md)准备可公开的 `automation.json`，放在根目录。使用 AI 模式时，把 PRESS_AI_URL、PRESS_AI_MODEL、PRESS_AI_KEY 分别存入自己仓库的 **Settings → Secrets and variables → Actions → Secrets**。只用可信接口，检查接收内容的服务、模型成本和工作流代码。

1. 可先在本地试跑编辑和审稿。在 Actions 手动运行 Curiosity Press 并勾选 collect **会采集、归档并直接发布**，不是预演。
2. 若希望无人值守，在 **Variables** 新增仓库变量 `PRESS_AUTO` 值为 `true`。每日 UTC 00:23 尝试，周报只在 UTC 周日采集。定时任务可能延迟，并非准点服务。没有合适稿件时不创建空期。自动模式不逐条等待确认。
3. 需要暂停时删除该变量或改为 `false`。想每期审核就不要启用它，继续通过编辑台交稿。不要让不可信的代码或未审查的贡献访问密钥。

## 独立托管 · 包括商业站

在编辑台将发布根地址换成自己的实际网址，选择「下载单期网站 ZIP」。解压后把 index.html 所在目录的**内容**放到允许对应业务的静态托管服务，启用 HTTPS。[单期版](PORTABLE.md)覆盖同一地址会替换旧刊。想在独立主机保留多期，在构建环境运行下面的命令，发布目录选 out。每次在干净的工作目录构建，旧期文件应来自同一份存档。

```sh
python3 -B -m curiosity.press import press.json --root .
python3 -B -m curiosity.press build --root . --output out
```

不提供写回能力的静态主机不会替你保存新期次。先在本地导入并保存 paper.json 与 issues，再部署。不要将仓库根目录设成网站根目录。可设置[外部赞助或订阅入口](EXTENSIONS.md)，收款、会员和权限管理由独立服务提供。公开站点和公开仓库不能用来保密付费内容。

GitHub Pages 对在线业务、电商和以商业交易为主要目的的网站有限制，请读 [Pages 使用限制](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)。代码的 MIT 许可不替代内容、图片和服务的使用条款。

## 常见问题

- 没有触发时，确认文件名没有自动变成 press (1).json，分支是 main，且 Actions 已启用。必要时手动运行 Curiosity Press。
- 站点配置失败时，核查 Pages 来源、写入权限和分支保护。[GitHub 工作流说明](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)
- 日期冲突或原文重复时，先查看 issues 目录，对照[归档规则](ARCHITECTURE.md)。不要为了绕过去重给链接加参数。
- 只改了渲染代码时，可手动重新运行部署。自动部署关注的是稿件、模块与主题。历史文章仍显示旧样式时，请确认实际网址与缓存。

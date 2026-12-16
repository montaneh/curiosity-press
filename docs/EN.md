# Curiosity Press

**Bring your own AI. Create your own newspaper.**

For recurring editions use the [private newsroom](NEWSROOM.md). Start it with Python 3.10+ using `Start.command`, `Start.bat` or `python3 -B -m curiosity.newsroom --open`. Configure your interests, sources and editorial rules once. A scheduled local Agent or an approved feed reader can deliver drafts for review. Approve a specific issue to archive it locally or push to your configured personal Fork. Keep your backup and reading notes private.

## Publish a finished issue

[Open the publishing guide](https://montaneh.github.io/curiosity-press/#publish) and enter your GitHub username to generate shortcuts to your Fork’s setup, upload and deployment status pages. For an unbound local paper, use **历史归档 → 下载最新一期 press.json**. This file contains only the last confirmed issue and its publication settings. Upload it following step 3 below. Once **deploy** succeeds, open **Settings → Pages → Visit site** and share that URL. For the next issue, upload the same filename with a new date. For a bound newsroom, approve directly in the local desk and skip manual uploads. Never upload the private backup.

## Other ways to publish

[Open the editor](https://montaneh.github.io/curiosity-press/) · [Read a fictional multi-issue paper](https://montaneh.github.io/curiosity-press/sample/)

Tell a chat assistant what you follow and which sources you trust. Review a daily or weekly issue and publish an independent, portable static newspaper. Your archive survives switching assistants. The current editor and built-in navigation use Simplified Chinese. Articles can be in your own language.

1. Open the editor above or [download the project](https://github.com/montaneh/curiosity-press/archive/refs/heads/main.zip) and open desk.html offline. Describe your interests and sources in step 01 and copy the prompt to your AI. A file-capable agent can use [the Skill](../skills/curiosity-press/SKILL.md). No separate model key is needed for chat handoff.
2. Paste the answer in step 02. If parsing fails, send the repair prompt back to the same conversation. Verify original sources, publication dates, evidence limits and rights. Review every item. Click **即刻预览** for an instant preview, **下载单期网站 ZIP** to export one standalone issue and **下载 press.json** to keep the editable issue. Set your real site address before exporting a ZIP for hosting. Downloads stay local.
3. [Fork](https://github.com/montaneh/curiosity-press/fork), enable GitHub Actions and set Settings → Pages → Source to GitHub Actions. Upload only the final public press.json at the root of main. This triggers publication. The workflow needs permission to write paper.json and issues/YYYY-MM-DD.json back to main. Use a different date for the next issue. Keep private notes and credentials out of all public commits.
4. For daily or Sunday runs, configure approved RSS/Atom sources via [automation.json](../skills/curiosity-press/references/automation.md) and set the Actions variable PRESS_AUTO to true only when ready to publish automatically. AI mode requires a trusted compatible endpoint and separate repository secrets. A chat alone cannot schedule a publication.

For independent hosting, unzip and upload the contents with index.html at the site root. Replacing a single issue ZIP at the same URL replaces the prior edition. For a multi-issue archive use the Pages workflow above or the Python builder. Optional local preview with Python 3.10+ runs via `python3 -B -m curiosity.press desk`.

[MIT](../LICENSE) permits commercial use. Respect [hosting limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) and the rights of content owners. Support links point to external services. No payment processing or access control is bundled. [Contribute a theme, module or idea](../CONTRIBUTING.md).

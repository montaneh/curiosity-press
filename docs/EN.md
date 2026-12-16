# Curiosity Press

**Bring your own AI. Create your own newspaper.**

[Read the fictional newspaper](https://montaneh.github.io/curiosity-press/sample/) · [Mobile view](phone.jpg) · [Browse past editions](https://montaneh.github.io/curiosity-press/sample/archive/)

Explore a day in the fictional port of Qīwān through **40 stories in 8 sections**, drawn from 19 invented sources. The lead story follows the sounds of a ferry arriving at dusk.

<a href="https://montaneh.github.io/curiosity-press/sample/">
  <picture>
    <source media="(max-width: 600px)" srcset="phone.jpg">
    <img src="folio.jpg" alt="An illustrated ferry story and eight section previews covering sound, cognition, books and film, coastal life, urban design, music, tools and activities.">
  </picture>
</a>

Open a section heading below the lead to see all five headlines. Each story links to its fictional source and explains why it was selected. The issue includes 15 reading notes and 9 original illustrations. [Read a research note](https://montaneh.github.io/curiosity-press/sample/articles/503cf6da0f5a99fa3ce8/) or [search all 59 stories across four editions](https://montaneh.github.io/curiosity-press/sample/archive/).

To reproduce the illustrated demo offline, run `python3 -B showcase.py --base-url https://press.example.org/ --output out-showcase` from the repository root. Open `out-showcase/sample/index.html`. The editor keeps a separate three-story packet for quick trials.

For recurring editions use the [private newsroom](NEWSROOM.md). Start it with Python 3.10+ using `Start.command`, `Start.bat` or `python3 -B -m curiosity.newsroom --open`. Configure your interests, sources and editorial rules once. A scheduled local Agent or an approved feed reader can deliver drafts for review. Approve a specific issue to archive it locally or push to your configured personal Fork. Keep your backup and reading notes private.

## Publish daily at the same address

1. **Set up once.** Before saving for the first time, choose **发布到我的网站** and [connect your GitHub Pages site](DELIVERY.md). Enable Actions and Pages on your personal Fork and configure local Git access.
2. **Schedule drafts.** Under **办报设置**, copy the scheduling instructions to a local AI agent that can run Python, access your approved sources and schedule work. Authorize the schedule and check the first delivery. Ordinary chat requires manual handoff. Alternatively, configure [feeds and your own model](NEWSROOM.md#get-a-draft) and keep the local service running.
3. **Review each day.** In **今日审稿**, check sources, edit and save, then preview the whole site. Select **确认并公开发布** and confirm the version and destination. After verification, share the reader URL. New editions appear at that same URL with previous issues in the archive. No daily ZIP transfer is needed.

[See the illustrated walkthrough](../README.md#私人编辑部) · [Browse the fictional archive](https://montaneh.github.io/curiosity-press/sample/archive/)

## Get a public URL for one issue

[Open the editor](https://montaneh.github.io/curiosity-press/). Describe your interests, trusted sources, sections and editorial rules in one paragraph. Pick a palette, copy the prompt into your usual AI chat and paste back the full response. Click **生成我的日报网站** to preview. Choose **审稿和修改** to edit. After review, click **获取网址 → 下载网站 ZIP**. Sign in to your own [Cloudflare Pages account](https://dash.cloudflare.com/?to=/:account/workers-and-pages), [upload that ZIP and confirm publication](https://developers.cloudflare.com/pages/get-started/direct-upload/#drag-and-drop). Share the resulting site URL. A new single issue at the same URL replaces the previous issue.

## Keep past issues on GitHub Pages

[Open the publishing guide](https://montaneh.github.io/curiosity-press/#github) and enter your GitHub username to generate shortcuts to your Fork’s setup, upload and deployment status pages. For an unbound local paper, use **历史归档 → 下载最新一期 press.json**. This file contains only the last confirmed issue and its publication settings. Upload it following step 3 below. Once **deploy** succeeds, open **Settings → Pages → Visit site** and share that URL. For the next issue, upload the same filename with a new date. For a bound newsroom, approve directly in the local desk and skip manual uploads. Never upload the private backup.

## Other ways to publish

[Open the editor](https://montaneh.github.io/curiosity-press/) · [Read a fictional multi-issue paper](https://montaneh.github.io/curiosity-press/sample/)

Tell a chat assistant what you follow and which sources you trust. Review a daily or weekly issue and publish an independent, portable static newspaper. Your archive survives switching assistants. The current editor and built-in navigation use Simplified Chinese. Articles can be in your own language.

1. Open the editor above or [download the project](https://github.com/montaneh/curiosity-press/archive/refs/heads/main.zip) and open desk.html offline. Describe your interests and sources in step 01 and copy the prompt to your AI. A file-capable agent can use [the Skill](../skills/curiosity-press/SKILL.md). No separate model key is needed for chat handoff.
2. Paste the full answer. If parsing fails, send the repair prompt back to the same conversation. Verify original sources, publication dates, evidence limits and rights. Review every item. Click **预览网站** for a preview or **保存可编辑稿** to save press.json. For RSS and a sitemap, expand **已有网址，生成订阅和站点地图**, enter the actual site URL and use the export button in that section. Downloads stay local.
3. [Fork](https://github.com/montaneh/curiosity-press/fork), enable GitHub Actions and set Settings → Pages → Source to GitHub Actions. Upload only the final public press.json at the root of main. This triggers publication. The workflow needs permission to write paper.json and issues/YYYY-MM-DD.json back to main. Use a different date for the next issue. Keep private notes and credentials out of all public commits.
4. For daily or Sunday runs, configure approved RSS/Atom sources via [automation.json](../skills/curiosity-press/references/automation.md) and set the Actions variable PRESS_AUTO to true only when ready to publish automatically. AI mode requires a trusted compatible endpoint and separate repository secrets. A chat alone cannot schedule a publication.

For independent hosting, unzip and upload the contents with index.html at the site root. Replacing a single issue ZIP at the same URL replaces the prior edition. For a multi-issue archive use the Pages workflow above or the Python builder. Optional local preview with Python 3.10+ runs via `python3 -B -m curiosity.press desk`.

[MIT](../LICENSE) permits commercial use. Respect [hosting limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) and the rights of content owners. Support links point to external services. No payment processing or access control is bundled. [Contribute a theme, module or idea](../CONTRIBUTING.md).

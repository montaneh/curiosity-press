# Run your own private newsroom

Start with one paragraph. Your AI helps you find and draft stories. You choose the lead, check the originals and approve the version readers get. Your computer keeps the settings and archive, so you can bring a different AI next time.

**Try it offline first.** Download and unzip the [project](https://github.com/montaneh/curiosity-press/archive/refs/heads/main.zip). You need Python 3.10 or newer. No extra Python packages, model key or GitHub account are needed for the demo.

1. Double-click `Start.command` on macOS or `Start.bat` on Windows. On Linux, or if the launcher does not open, run the following from the unzipped folder.

   ```sh
   python3 -B -m curiosity.newsroom --open
   ```

2. Use the local address printed in the terminal if the browser doesn't open. Keep that link private. Leave the terminal running while using the desk. Press Ctrl+C to stop. Reopen the same way to continue.
3. Choose **一键试用虚构编辑部**. Pick a story as the lead with **设为头条**, then **保存修订 → 预览完整网站**. Try **确认此版本并归档 → 确认本机归档** and open **历史归档** to see two issues. **退出并清空示范** clears the fictional workspace so you can start your own paper.

Opening `newsroom.html` directly will show launch instructions. For a single issue with just a browser, [desk.html](../desk.html) and the [online editor](https://montaneh.github.io/curiosity-press/) use a separate workflow.

## Set up your paper once

Tell your AI which fields you follow, what questions you want to pursue and which sources you trust. An optional role, hobby or current project helps it group sources into useful sections. No real name is needed. Check that the public byline and description keep your background private. For example, add your source links to a paragraph like this.

> I’m a landscape designer interested in urban renewal and coastal ecology. How do cities protect bird habitats when converting old piers into parks? I want a Sunday paper at 08:30. Follow the field station and design journal I listed. Give me up to five pieces in English. Prefer original observations, skip advertising and give me one question to test on a walk. Suggest sources separately if you cannot verify mine. I'll use my usual AI chat.

1. Click **复制一次性设置指令**, check what it contains and paste it into an AI you trust. If it cannot browse, supply public links or material you may share. A normal chat needs no API setup. Copying a prompt does not send it.
2. Return to the newsroom. Click **已有设置包，去导入**, paste the one JSON settings object and click **核对设置**. Read the source URLs, sections, selection rules, schedule and byline. Check any support link. Ask the same AI to correct mistakes. The [settings and reply examples](BRIEFING.md) use fictional domains.
3. **Choose a destination before the first save.** Select **只在本机试用** for a local paper and click **保存到本机**. To publish each approved edition to your personal Fork, select **发布到我的网站**, [prepare the Fork](DELIVERY.md) first, enter just your username and choose **核对发布目标 → 确认绑定并允许读取**. Saving does not upload a paper. With a Fork attached, preparing or revising a draft reads GitHub. The destination is fixed for that newsroom.

Later, choose **办报设置 → 用一句话调整** when there is no pending review or delivery. Write only what you want to change. The prompt includes your current settings and sources, so inspect it before sharing. You can also use **编辑设置包**. Saving changes keeps the archive and pauses the local feed scheduler. Update or pause any external Agent schedule separately. To change chat providers, give the next prompt to your new AI. You do not need to rebuild your archive.

### Optional GitHub Pages setup

[Fork the project](https://github.com/montaneh/curiosity-press/fork) to your personal account as a public repository named `curiosity-press`, with `main` as the default branch. Enable **Actions** and choose **Settings → Pages → Build and deployment → Source → GitHub Actions**. Keep the default Pages URL and leave `PRESS_AUTO` off. Use the same version of the project on your computer. Git must already be able to push directly to your Fork's `main` with your own credentials. The editor never needs your password or token in a form. You can also keep the newsroom local and upload the approved website ZIP to another host.

## Get a draft

All modes use 1–12 sources. Pick the method in your setup paragraph. A daily paper runs every day and a weekly paper runs on Sunday, using your computer's local time. A scheduled run prepares a draft for you to review.

| Method | What to do | What leaves your computer |
|---|---|---|
| **自己的 AI 助手** (`agent`) | Use chat or an authorized Agent with public web pages, RSS or Atom. Choose up to 100 stories. | Sharing a brief gives that AI your interests, rules, sources and a limited list of recent titles and links. Revisions include the draft and feedback. |
| **订阅原文摘录** (`excerpt`) | Use public RSS or Atom. Select up to 25 items by date, keywords and archive history. Rewrite the automatic reading notes before publishing. | The service requests the feeds. It takes up to 140 characters from each selected feed summary and calls no model. |
| **订阅源 + 模型编辑** (`ai`) | Use the same feeds with an approved Chat Completions endpoint. The model can select, order and summarize up to 25 items. | The model receives your interests, rules and metadata with short excerpts for up to 32 candidates. The provider may charge you. |

**In a chat window**, open **今日审稿 → 复制本期备稿指令**. Paste it into your AI. Put the single reply containing `issue` and `coverage` in **粘贴本期答复** and click **生成待审稿**. You can import today's issue manually before its scheduled time. Repeat for each issue. A chat window alone cannot run a recurring job.

**With a scheduled Agent**, in **办报设置** use **复制「交给 Agent 定时备稿」指令**. Give the instruction to an Agent that can run Python in this project, use a private local file, check the approved sources and schedule work on the same computer. Ask it to follow [the Skill](../skills/curiosity-press/SKILL.md). Confirm the time, permissions and one active schedule in that product. Check that a draft arrives before relying on it. The Agent can use the local command line while the editor is closed. The computer and Agent must be available at run time. No permission to approve or publish is needed.

**With either feed mode**, check the [feed requirements](AUTOMATION.md) and permissions to use excerpts. For `ai`, set `PRESS_AI_URL`, `PRESS_AI_MODEL` and `PRESS_AI_KEY` in the service's environment before launch. Keep keys out of prompts and files. Click **启用自动备稿** to allow network access. Keep the service running. It checks roughly every 30 seconds and can catch up later on the same eligible day. **立即备稿** can start a run or retry on an eligible day. A retry may cost money. **暂停自动备稿** stops future automatic runs. Both modes read feed entries only.

If nothing qualifies, no empty edition is created. Check **备稿进度** for failed or skipped sources. Fix a broken feed before retrying. A failed or empty attempt does not keep retrying automatically that day.

## Review and sign off

1. In **今日审稿**, compare **来源覆盖** with the planned sources. Check **已查** (read), **受阻** (blocked) and **未查** (unattempted). An AI's report is a claim to verify. Click **核对原文** to open the original online. Check dates, numbers, claims, attribution and reuse rights. The local preview blocks remote images. The published site may load them from their hosts.
2. Use **编辑** to change the headline, summary or reason to read. Choose **设为头条** or **移除**. **恢复已保存版本** undoes unsaved changes. Click **保存修订**, then **预览完整网站** again. Each saved version has a new identifier.
3. To ask an authorized Agent for a correction, save your changes, open **让 AI 改稿**, write specific feedback and click **提交改稿请求**. This stores a local request. Ask the Agent to read `brief` again now if needed. Inspect the returned draft or use **撤销改稿请求**. For ordinary chat, ask for a corrected reply, keep a copy of the old draft, then use **丢弃待审稿** and import the corrected reply.
4. Verify the date, story count, version and destination. Local users choose **确认此版本并归档 → 确认本机归档**. Fork users check the changed file list and choose **确认并公开发布 → 确认公开发布**. The latter pushes public content to GitHub. Anyone may read it. Public Git history may persist even after removal.

You can have one pending draft and one approved edition per local date. After midnight, save a private copy of an expired draft, discard it and prepare today's issue. Approval freezes the issue. Finish delivery and verification before starting the next issue on a Fork.

- **已归档，待重送** means that the local issue is safe and the remote result is uncertain. Check your Fork and Actions before retrying. Select **重新发送已确认版本** for the unchanged version on the same day. If the branch or date changed, use **重新核对发布计划** and review again.
- **已送出，待校验** means the push succeeded and verification is pending. Use **校验线上版本** and open the reader URL shown next to **读者网址**. If deployment failed or was skipped, verify the current commit and run the Curiosity Press workflow on `main` with `collect` unchecked, then verify again. See [delivery and retries](DELIVERY.md).

## Keep or move your paper

Open **历史归档 → 检索文章与私人阅读笔记** to search the full text of archived stories, dates, sources and your own notes. Click **保存笔记** to keep a thought with an article. These notes stay out of AI prompts and the public site. Choose the download that matches your goal.

| Download | Contents and use |
|---|---|
| **下载最新一期 press.json** | On an unbound local paper, export only the last confirmed edition and the public paper settings from that approval. Use the [publishing guide](https://montaneh.github.io/curiosity-press/#github) for a manual upload. This excludes previous issues, pending drafts, private notes and source reports. |
| **下载已出刊网站 ZIP** | All locally approved issues as a static website. Verify the public base URL, rights and content before sharing or uploading the extracted site to your own host. |
| **下载完整私人备份** | Private settings, approved issue history, source reports, personal notes, the last paper settings and any ordinary saved draft with its coverage and feedback. Store securely outside any public repository. Never upload this file as a site or send it to an AI. |

The default newsroom lives under `~/.curiosity-press/room`. To create a second paper, start with a separate empty folder using `--home`. To **restore** on a trusted computer, use a fresh folder and the private JSON download. Run these commands from the project root, adjusting the paths. On Windows you can use `py -3` in place of `python3`.

```sh
python3 -B -m curiosity.newsroom --home "$HOME/press-restored" restore "$HOME/Downloads/curiosity-room-private.json"
python3 -B -m curiosity.newsroom --home "$HOME/press-restored" --open
```

Restore accepts a regular file up to 128 MiB. It rebuilds the archive with the current software. Recheck any saved local draft and feedback. Unsaved edits, delivery plans, verification status and external jobs are excluded. Local feed automation starts disabled. Use the same `--home` for future launches and Agent jobs.

To recover a previously published Fork, follow [the Fork recovery instructions](DELIVERY.md). A local backup does not transfer publishing authority. Use a new empty newsroom for a different destination. The editor blocks bundling unpublished older issues into a new public delivery.

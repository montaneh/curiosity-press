# Run your own private newsroom

Start with one paragraph. Your AI helps you find and draft stories. You choose the lead, check the originals and approve the version readers get. Your computer keeps the settings and archive, so you can bring a different AI next time.

**Try it offline first.** Download and unzip the [project](https://github.com/montaneh/curiosity-press/archive/refs/heads/main.zip). You need Python 3.10 or newer. No extra Python packages, model key or GitHub account are needed for the demo.

1. Double-click `Start-English.command` on macOS or `Start-English.bat` on Windows. On Linux, or if the launcher does not open, run the following from the unzipped folder.

   ```sh
   python3 -B -m curiosity.newsroom --lang en --open
   ```

2. Use the local address printed in the terminal if the browser doesn't open. Keep that link private. Leave the terminal running while using the desk. Press Ctrl+C to stop. Reopen the same way to continue.
3. Choose **Try the demo**. Pick a story as the lead with **Make lead**, then **Save changes → Preview website**. Try **Approve and archive → Archive locally** and open **Archive** to see two issues. Choose **Clear demo and exit → Clear demo** when you’re ready to start your own paper.

Opening `newsroom.html` directly will show launch instructions. For a single issue with just a browser, [desk.html](../desk.html) and the [online editor](https://montaneh.github.io/curiosity-press/?lang=en) use a separate workflow.

## Choose the interface and newspaper languages separately

- The language button at the top right switches the newsroom controls and messages between English and Simplified Chinese. Your draft, unsaved edits and notes stay in place. If you open the Chinese interface, choose **English**.
- **Newspaper language** sets the language for your reader website’s controls and future drafting prompts. For an English paper, choose **English** before copying the setup prompt. You can check it again under **Review settings**. Older settings without `paper.language` default to Simplified Chinese (`zh-CN`). Choose English (`en`) to update them before saving.

You can review a Chinese paper in an English newsroom or the other way around. Existing stories retain their original text in either language.

## Set up your paper once

Tell your AI which fields you follow, what questions you want to pursue and which sources you trust. An optional role, hobby or current project helps it group sources into useful sections. No real name is needed. Check that the public byline and description keep your background private. For example, add your source links to a paragraph like this.

> I’m a landscape designer interested in urban renewal and coastal ecology. How do cities protect bird habitats when converting old piers into parks? I want a Sunday paper at 08:30. Follow the field station and design journal I listed. Give me up to five pieces in English. Prefer original observations, skip advertising and give me one question to test on a walk. Suggest sources separately if you cannot verify mine. I'll use my usual AI chat.

1. Enter your paragraph in the newsroom. Open **Review the setup prompt** to check what you’ll share. Click **Copy setup prompt** and paste it into an AI you trust. If it cannot browse, supply material you may share. A normal chat needs no API setup. Copying a prompt does not send it.
2. Return to the newsroom. Click **Import settings**, paste the JSON settings object and click **Review settings**. Read the source URLs, sections, selection rules, schedule and byline. Check any support link. Ask the same AI to correct mistakes. The [settings and reply examples](BRIEFING.md) use fictional domains.
3. **Choose a destination before the first save.** For a local paper, select **Keep it local → Save locally**. For a public website, [prepare your GitHub fork](#optional-github-pages-setup), select **Publish to my website**, enter just your username and choose **Check destination → Connect and allow access**. Saving does not upload a paper. Once connected, the newsroom reads your fork when preparing or revising a draft. The destination is fixed for that newsroom.

Later, choose **Settings → Describe a change** when there is no pending review or delivery. Write only what you want to change and select **Copy change prompt**. The prompt includes your current settings and sources, so inspect it before sharing. To change the newspaper language without using AI, choose **Settings → Edit settings JSON → Review settings**, select **Newspaper language** and save. Saving changes keeps the archive and pauses the local feed scheduler. Update or pause any external agent schedule separately. To change chat providers, give the next prompt to your new AI. You do not need to rebuild your archive.

### Optional GitHub Pages setup

[Fork the project](https://github.com/montaneh/curiosity-press/fork) to your personal account as a public repository named `curiosity-press`, with `main` as the default branch. Enable **Actions** and choose **Settings → Pages → Build and deployment → Source → GitHub Actions**. Keep the default Pages URL and leave `PRESS_AUTO` off. Use the same version of the project on your computer. Git must already be able to push directly to your fork's `main` with your own credentials. The editor never needs your password or token in a form. You can also keep the newsroom local and upload the approved website ZIP to another host.

## Get a draft

All modes use 1–12 sources. Pick the method in your setup paragraph. A daily paper runs every day and a weekly paper runs on Sunday, using your computer's local time. A scheduled run prepares a draft for you to review.

| Method | What to do | What leaves your computer |
|---|---|---|
| **Your AI assistant** (`agent`) | Use chat or an authorized agent with public web pages, RSS or Atom. Choose up to 100 stories. | Sharing a brief gives that AI your interests, rules, sources and a limited list of recent titles and links. Revisions include the draft and feedback. |
| **Feed excerpts** (`excerpt`) | Use public RSS or Atom. Select up to 25 items by date, keywords and archive history. Rewrite the automatic reading notes before publishing. | The service requests the feeds. It takes up to 140 characters from each selected feed summary and calls no model. |
| **Feeds with AI editing** (`ai`) | Use the same feeds with an approved Chat Completions endpoint. The model can select, order and summarize up to 25 items. | The model receives your interests, rules and metadata with short excerpts for up to 32 candidates. The provider may charge you. |

**With a scheduled agent**, choose **Settings → Copy scheduling prompt**. Give the instructions to an agent that can run Python in this project, use a private local file, check the approved sources and schedule work on the same computer. Ask it to follow [the Skill](../skills/curiosity-press/SKILL.md). Confirm the time, permissions and one active schedule in that product. Check that a draft arrives in **Review** before relying on it. The agent can use the local command line while the editor is closed. The computer and agent must be available at run time. You retain sole authority to approve and publish.

**With a chat window**, open **Review**, expand **Using a chat window? Hand off this issue manually** and choose **Copy issue prompt**. Paste it into your AI. Put the single reply containing `issue` and `coverage` in **Paste your AI’s response** and click **Create draft**. You can import today's issue manually before its scheduled time. Repeat for each issue. A chat window alone cannot run a recurring job.

**With either feed mode**, check the [feed requirements (in Chinese)](AUTOMATION.md) and permissions to use excerpts. For `ai`, set `PRESS_AI_URL`, `PRESS_AI_MODEL` and `PRESS_AI_KEY` in the service's environment before launch. Keep keys out of prompts and files. Click **Enable scheduled drafts** to allow network access. Keep the service running. It checks roughly every 30 seconds and can catch up later on the same eligible day. **Prepare draft now** can start a run or retry on an eligible day. A retry may cost money. **Pause scheduled drafts** stops future automatic runs. Both modes read feed entries only.

If nothing qualifies, no empty edition is created. Check **Draft progress** for failed or skipped sources. Fix a broken feed before retrying. A failed or empty attempt does not keep retrying automatically that day.

## Review and sign off

1. In **Review**, compare **Source coverage** with your planned sources. Verify which sources the AI read (**Checked**), could not access (**Blocked**) or left out (**Skipped**). Click **Check source** to open the original online. Check dates, numbers, claims, attribution and reuse rights. The local preview blocks remote images. The published site may load them from their hosts.
2. Use **Edit** to change the headline, summary or reason to read. Choose **Make lead** or **Remove**. **Revert to saved draft** undoes unsaved changes. Click **Save changes**, then **Preview website** again. Each saved version has a new identifier.
3. To ask an authorized agent for a correction, save your changes, open **Request AI revisions**, write specific feedback and click **Send revision request**. This stores a local request. For an immediate revision, ask the agent to run `python3 -B -m curiosity.newsroom --lang en brief` in the same newsroom. Inspect the returned draft or use **Cancel revision request**. For ordinary chat, ask for a corrected reply, keep a copy of the old draft, then use **Discard draft** and import the corrected reply.
4. Verify the date, story count, version and destination. For a local paper, choose **Approve and archive → Archive locally**. For a connected fork, check the changed file list and choose **Approve and publish → Publish publicly**. This pushes public content to GitHub and triggers a site update that keeps past issues available. No ZIP upload is required. Anyone may read the site. Public Git history may persist even after removal.

You can have one pending draft and one approved edition per local date. After midnight, save a private copy of an expired draft, discard it and prepare today's issue. Approval freezes the issue. Finish delivery and verification before starting the next issue on a fork.

- **Archived, awaiting retry** means that the local issue is safe and the remote result is uncertain. Check your fork and Actions before retrying. Select **Resend approved version** for the unchanged version on the same day. If the branch or date changed, use **Recheck delivery plan** and review again.
- **Sent, awaiting verification** means the push succeeded and verification is pending. Use **Verify live site** and open the link under **Reader URL**. If deployment failed or was skipped, verify the current commit and run the Curiosity Press workflow on `main` with `collect` unchecked, then verify again. See [delivery and retries (in Chinese)](DELIVERY.md).

## Keep or move your paper

Open **Archive → Search stories and private notes** to search the full text of archived stories, dates, sources and your own notes. Click **Save note** to keep a thought with an article. These notes stay out of AI prompts and the public site. Choose the download that matches your goal.

| Download | Contents and use |
|---|---|
| **Download latest press.json** | On an unbound local paper, export only the last confirmed edition and the public paper settings from that approval. Use the [publishing guide](https://montaneh.github.io/curiosity-press/?lang=en#github) for a manual upload. This excludes previous issues, pending drafts, private notes and source reports. |
| **Download website ZIP** | All locally approved issues as a static website. Verify the public base URL, rights and content before sharing or uploading the extracted site to your own host. |
| **Download private backup** | Private settings, approved issue history, source reports, personal notes, the last paper settings and any ordinary saved draft with its coverage and feedback. Store securely outside any public repository. Never upload this file as a site or send it to an AI. |

The default newsroom lives under `~/.curiosity-press/room`. To create a second paper, start with a separate empty folder using `--home`. To **restore** on a trusted computer, use a fresh folder and the private JSON download. Run these commands from the project root, adjusting the paths. On Windows you can use `py -3` in place of `python3`.

```sh
python3 -B -m curiosity.newsroom --lang en --home "$HOME/press-restored" restore "$HOME/Downloads/curiosity-room-private.json"
python3 -B -m curiosity.newsroom --lang en --home "$HOME/press-restored" --open
```

Restore accepts a regular file up to 128 MiB. It rebuilds the archive with the current software. Recheck any saved local draft and feedback. Unsaved edits, delivery plans, verification status and external jobs are excluded. Local feed automation starts disabled. Use the same `--home` for future launches and agent jobs.

To recover a previously published fork, follow [the fork recovery instructions (in Chinese)](DELIVERY.md). A local backup does not transfer publishing authority. Use a new empty newsroom for a different destination. The editor blocks bundling unpublished older issues into a new public delivery.

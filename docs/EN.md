# Curiosity Press · Publishing in English

**Bring your own AI. Create your own curiosity daily.**

[English overview](../README.md#english) · [中文介绍](../README.md#简体中文) · [Read The Tidal Observer](https://montaneh.github.io/curiosity-press/sample/en/) · [Open the editor](https://montaneh.github.io/curiosity-press/?lang=en)

Your paper can follow the questions and sources you care about, with a new issue daily or every Sunday. The [illustrated walkthrough](../README.md#private-newsroom) shows how to connect a website, review a draft and keep past issues at the same address.

## Choose your publishing method

| Goal | Start here | What happens next |
|---|---|---|
| Approve each new issue from your computer | [Private newsroom](NEWSROOM.md) | Connect once. A scheduled agent or feed reader prepares drafts. Your approval updates your site and archives the issue. |
| Try one edition with a chat assistant | [Web editor](https://montaneh.github.io/curiosity-press/?lang=en) | Review and download a website ZIP. Replacing it on your host replaces the previous issue. |
| Publish manually with a searchable history | [GitHub Pages guide](https://montaneh.github.io/curiosity-press/?lang=en#github) | Upload each final `press.json` to an independent fork. Actions archives each date and rebuilds the site. |

### Approve and publish from the private newsroom

[Download and unzip the project](https://github.com/montaneh/curiosity-press/archive/refs/heads/main.zip). Install Python 3.10 or later. Open `Start-English.command` on macOS or `Start-English.bat` on Windows. From a terminal, use `python3 -B -m curiosity.newsroom --lang en --open`. Select **Try the demo** for offline practice, then **Clear demo and exit → Clear demo** before creating your paper.

![Set up once, have an agent draft each edition, approve the version you want and keep past issues at the same URL.](en-daily-workflow.svg)

1. Describe your interests, questions, sources and schedule. Use **Copy setup prompt**, send it to your AI, then **Import settings → Review settings**. Check your newspaper language and byline.
2. Before the first save, choose **Publish to my website**. [Connect your personal GitHub fork](NEWSROOM.md#optional-github-pages-setup). You need Git and permission to push to that public repository.
3. In **Settings**, use **Copy scheduling prompt** with an agent capable of local file access, Python and scheduling. Authorize one recurring task. Check that the first draft arrives. Ordinary chat needs manual delivery. [Compare drafting options](NEWSROOM.md#get-a-draft)
4. In **Review**, verify dates, sources, claims and permissions. Save edits and preview the website. Check the exact version and destination before selecting **Approve and publish → Publish publicly**. Wait for **Verified** and share the **Reader URL**. [Browse an example archive](https://montaneh.github.io/curiosity-press/sample/en/archive/)

Use only one delivery method per site. Keep `PRESS_AUTO` off and skip manual uploads for a connected newsroom. Keep local backups private.

### Publish a single website ZIP

Open the [editor](https://montaneh.github.io/curiosity-press/?lang=en) or open `desk.html` offline. Describe your paper, copy the prompt to your usual AI and paste back the full response. Choose **Build my newspaper**. Send the correction prompt back to the same conversation if needed. Use **Review and edit** to check each story, then **Save editable draft** for a local `press.json`.

Select **Publish → Download website ZIP**. [Upload the ZIP to your own Cloudflare Pages account](https://developers.cloudflare.com/pages/get-started/direct-upload/#drag-and-drop) and confirm deployment. Check the public URL before sharing it. For other static hosts, unzip the download and place `index.html` at the site root.

### Manually maintain an archive on GitHub Pages

Use this route only for an independent publication with no connected newsroom. [Fork the project](https://github.com/montaneh/curiosity-press/fork), enable Actions and set **Settings → Pages → Source** to **GitHub Actions**. The workflow needs permission to write `paper.json` and `issues/YYYY-MM-DD.json` to `main`.

Upload the reviewed public `press.json` to the root of `main`. **Committing that file triggers publication.** Wait for deployment, then choose **Settings → Pages → Visit site**. For each new issue, use the same filename with a new date and unique original URLs. Never upload your private backup.

## Interface and newspaper language

Use the language switch in the top bar, or open the [English](https://montaneh.github.io/curiosity-press/?lang=en) or [Chinese](https://montaneh.github.io/curiosity-press/?lang=zh-CN) editor directly. The interface can differ from the language of your newspaper. In a [public packet](../examples/press-en.json) or private profile, `paper.language` controls drafting instructions and the generated reader interface. It accepts `en` and `zh-CN`. Omit it to retain the original Chinese default. Supply your masthead, sections and stories in the intended language. Switching languages never translates existing articles.

The separate feed publisher reads `language` at the top level of `automation.json`. Match it to your paper. Excerpts retain the source wording. [Automation settings and publishing risks](../skills/curiosity-press/references/automation.md)

[Write your first brief](../START-HERE.md#english) · [Contribute](../CONTRIBUTING.md#english) · [Software license](../LICENSE) · [Content rights](../NOTICE.md)

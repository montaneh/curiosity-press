# Curiosity Press

**Bring your own AI. Create your own newspaper.**

Tell a chat assistant what you follow and which sources you trust. Review a daily or weekly issue and publish an independent, portable static newspaper. Your archive survives switching assistants. The current editor and built-in navigation use Simplified Chinese. Articles can be in your own language.

1. [Download the project](https://github.com/montaneh/curiosity-press/archive/refs/heads/main.zip) and open desk.html. Try the fictional edition, or give your AI [the issue contract](../skills/curiosity-press/references/issue.md) and [editorial prompts](../skills/curiosity-press/references/editorial.md). A file-capable agent can use [the Skill](../skills/curiosity-press/SKILL.md).
2. Paste the AI's JSON into step 02. Check original links, dates, reuse rights and summaries. Review every item before exporting press.json. No separate model key is needed for chat handoff.
3. [Fork](https://github.com/montaneh/curiosity-press/fork), enable GitHub Actions and set Settings → Pages → Source to GitHub Actions. Upload only the final public press.json at the root of main. This triggers publication. The workflow needs permission to write paper.json and issues/YYYY-MM-DD.json back to main. Use a different date for the next issue. Keep private notes and credentials out of all public commits.
4. For daily or Sunday runs, configure approved RSS/Atom sources via [automation.json](../skills/curiosity-press/references/automation.md) and set the Actions variable PRESS_AUTO to true only when ready to publish automatically. AI mode requires a trusted compatible endpoint and separate repository secrets. A chat alone cannot schedule a publication.

For offline previews run `python3 -B -m curiosity.press desk` with Python 3.10+ and open the local URL. To try a static site run `python3 -B -m curiosity.press build --input examples/press.json --output out`. Open out/index.html. On independent hosting configure your canonical base URL before building. Deploy only the resulting output directory.

[MIT](../LICENSE) permits commercial use. Respect [hosting limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) and the rights of content owners. Support links point to external services. No payment processing or access control is bundled. [Contribute a theme, module or idea](../CONTRIBUTING.md).

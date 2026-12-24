<p align="center">
  <img src="assets/banner.svg" alt="undecuple" width="660">
</p>

<h1 align="center">undecuple status</h1>

<p align="center"><b>Status page // Unofficial fan work</b><br>
A live status page for the undecuple GitHub projects.<br>
It shows what each project is doing: build state, last push, releases and open items.</p>

<p align="center">
  <a href="https://github.com/undecuple/me/actions/workflows/pages.yml"><img src="https://img.shields.io/github/actions/workflow/status/undecuple/me/pages.yml?label=pages&labelColor=161719&style=flat-square" alt="Pages deploy"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/undecuple/me?color=8288a0&labelColor=161719&style=flat-square" alt="Licence: MIT"></a>
  <a href="https://github.com/undecuple/me/commits/main"><img src="https://img.shields.io/github/last-commit/undecuple/me?color=997e95&labelColor=161719&style=flat-square" alt="Last commit"></a>
  <a href="https://github.com/undecuple/me/stargazers"><img src="https://img.shields.io/github/stars/undecuple/me?color=a7d8b0&labelColor=161719&style=flat-square" alt="Stars"></a>
</p>

<p align="center">
  <a href="https://undecuple.github.io/me/"><img src="https://img.shields.io/badge/site-live-8288a0?labelColor=161719&style=flat-square" alt="Site: live"></a>
  <a href="https://discord.gg/W8fMT78Q7k"><img src="https://img.shields.io/badge/Discord-join-5865F2?logo=discord&logoColor=white&labelColor=161719&style=flat-square" alt="Discord: join"></a>
  <img src="https://img.shields.io/badge/unofficial-fan%20work-997e95?labelColor=161719&style=flat-square" alt="Unofficial fan work">
</p>

<p align="center">
  <a href="https://undecuple.github.io/me/"><b>Open the site</b></a> ·
  <a href="https://undecuple.github.io/me/docs.html">Project docs</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#setup">Setup</a> ·
  <a href="https://github.com/undecuple">Profile</a>
</p>

<p align="center"><img src="assets/divider.svg" alt="" width="660"></p>

## What you get

- **A table of eligible public repositories** from the first page of up to 100 owned repositories returned by GitHub. The generator skips private, archived and disabled entries. The table shows CI state, last push, latest release, stars, forks, open pull requests and issues. It sorts by last push by default. You can also sort by name, stars, forks, CI, pull requests or release.
- **Contributions** shows up to 40 public pull requests and issues in other accounts' repositories, ordered by most recent update, with 10 per page.
- **Recent activity:** a feed of public events, newest first.
- **Project docs:** pages that explain the projects, with playable step-by-step diagrams. Today: how an open-net server introduces players, how a PS3 game becomes a native PC program with ps3recomp, and how Loom builds a native Godot port from the player's own disc dump.
- **Wiki:** `wiki/` holds the documentation of the projects listed in `projects.json`. `tools/pull_docs.py` reads each project's Markdown (public repositories, GET only) at build time, writes static pages and `wiki/search-index.json`; `wiki.js` searches that index in the browser with filters by project and type (the query and filters live in the URL hash, nothing is stored). Text is escaped, links go only to GitHub or other wiki pages, images are not fetched, and text that looks like a secret, a private path or an e-mail address fails the run, so the previous deployment stays. A project's wiki text is changed in that project's own repository.
- **Asset links:** the build adds `?v=<hash of the file>` to the style, script and icon links (`tools/stamp_assets.py`), so a cached old copy is never used after a change.
- **Manifest:** `manifest.json` in the built site lists every file with its size and sha256 (`tools/make_manifest.py`), so a server that mirrors the site can verify what it fetched. The build fails on an unexpected path or file type.
- **Comments** through giscus (GitHub Discussions in this repository).

The site uses an ANSI/NFO style with a block-letter banner, double-line frames and a palette based on guts.nvim.

<p align="center"><img src="assets/divider.svg" alt="" width="660"></p>

## How it works

- `tools/status.py` writes `status.json` using REST GETs and an optional read-only GraphQL POST for giscus.
- `.github/workflows/pages.yml` is the only automation. It builds `status.json`, copies the site files into the Pages artifact and deploys it. It runs on every push to `main`, by hand, and on a schedule of every hour. GitHub often delays or skips scheduled runs, so the page says when its data was generated.
- The home page keeps the snapshot if either live GitHub API request fails. When both succeed, it updates stars and forks for repositories in the snapshot and keeps the newer push time. It updates recent activity if the live feed has usable events. CI, issue counts, pull requests, releases and contributions come from the snapshot.
- The site renders text with DOM methods, including `textContent` and `createTextNode`. It restricts data-driven links to GitHub. Fixed links include the open-net project site, Ko-fi and Discord. The site fetches local JSON and uses the GitHub API and the optional giscus widget. It sets no cookies and loads no external fonts.
- [ARCHITECTURE.md](ARCHITECTURE.md) maps the code: layers, entry points, data and control flow, tests.
- `tests/test_status.py` checks `describe()`, the private/archived filter and the CI state with fake API answers; the workflow runs it on pushes: `python3 -m unittest discover -s tests`.
- The project docs pages use `play.js`, which plays the scenarios in `re-psn.json`, `ps3recomp.json` and `loom.json`.
- The workflow declares `permissions: {}` at the top level. The `build` job has `contents: read`, `discussions: read` and `pages: write`, and its checkout keeps no token. The `deploy` job has `pages: write` and `id-token: write`. The scheduled-only `snapshot` job, which runs after a successful deploy, has `contents: write` and `actions: write`. Actions are pinned by commit.
- Comments use giscus: one discussion for the whole site, titled "Site Discussions", in the category Announcements, so only the giscus bot opens threads. `status.py` reads the repository id and the category id with one GraphQL read query and puts them in `status.json`.

<p align="center"><img src="assets/divider.svg" alt="" width="660"></p>

## Setup

1. Settings, Pages: set Source to GitHub Actions.
2. Run the `pages` workflow once (Actions, Run workflow).
3. For comments: turn Discussions on and install the [giscus app](https://github.com/apps/giscus) for the repository.
4. For the social preview: Settings, General, Social preview, upload `assets/social-preview.png` (1280x640).

GitHub turns off scheduled workflows in a public repository after 60 days without activity. After the guard passes and the deploy succeeds, a scheduled run attempts to re-enable the workflow and commit `status.json` to `snapshot`. It skips both if the last snapshot commit is less than 20 hours old. Whether either action resets the 60-day timer is unconfirmed. If the page shows "status.json is N h old", re-enable the workflow under Actions or push to `main`.

The generator excludes private repositories from the listing in `status.json`. It accepts an optional `GITHUB_TOKEN` for API access.

<p align="center"><img src="assets/divider.svg" alt="" width="660"></p>

## Corrections, removal requests and bugs

This repository's GitHub issue chooser hosts the ps3rc-feed correction, removal and bug report forms. [Open an issue](https://github.com/undecuple/me/issues/new/choose) to correct a wrong label, ask for a listing to be removed, or report a bug on the page or feed. Do not put passwords, tokens, game files or private information in an issue.

Do not report a security problem in a public issue. Write to undecuple@proton.me.

<p align="center"><img src="assets/divider.svg" alt="" width="660"></p>

## How AI was used

This site was developed with AI agent assistance under the maintainer's direction. A person reads and approves the text before it is posted.

<p align="center"><img src="assets/divider.svg" alt="" width="660"></p>

## Licence

MIT, see [LICENSE](LICENSE).

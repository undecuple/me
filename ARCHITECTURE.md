# Code map

How the site is built, where each part lives and how to change it safely. The diagrams are Mermaid and render on GitHub. Facts here were read from the code at `main` (1d30e38) on 2026-12-02.

## Layers

```mermaid
flowchart TB
  subgraph build["Build time (GitHub Actions)"]
    wf[".github/workflows/pages.yml"]
    st["tools/status.py<br/>REST GETs and optional read-only GraphQL POST for giscus"]
    sj[("status.json")]
    wf --> st --> sj
  end
  subgraph site["Static site (served by GitHub Pages)"]
    pages["index.html, docs.html"]
    scenarios["re-psn.html, ps3recomp.html, loom.html"]
    missing["404.html (inline script)"]
    css["style.css"]
    app["app.js (five pages with shared markup)"]
    play["play.js (two project pages)"]
    data[("re-psn.json, ps3recomp.json, loom.json")]
  end
  sj --> site
  pages --> css
  scenarios --> css
  missing --> css
  pages --> app
  scenarios --> app
  scenarios --> play
  play --> data
  app -. "home-page live overlay, anonymous GET" .-> gh["api.github.com"]
  app -. "home-page comments, when enabled" .-> gi["giscus.app"]
```

| Layer | Files | Job |
|---|---|---|
| Automation | `.github/workflows/pages.yml` | the only workflow: build and guard, deploy, then the daily snapshot |
| Wiki build | `tools/pull_docs.py`, `projects.json`, `wiki.js` | pulls the projects' Markdown docs at build time into `_site/wiki` and a search index; the browser script searches it |
| Asset stamp | `tools/stamp_assets.py` | after the wiki step, adds `?v=<content hash>` to the style, script and icon links of every page in `_site` |
| Manifest | `tools/make_manifest.py` | after the wiki step, writes `_site/manifest.json` (path, size, sha256 of every file) for a mirror that serves the site elsewhere |
| Data build | `tools/status.py` | reads public repositories, CI, releases, pull requests, events; writes `status.json` |
| Pages | `*.html` | five pages load `app.js` with shared markup. The three scenario pages also load `play.js`. `404.html` loads `404.js`. |
| Behaviour | `app.js`, `play.js` | draws the tables, live numbers, comments, effects; plays the scenarios |
| Look | `style.css` | palette tokens on `:root`, page rules, the project-page diagrams, terminal extras |
| Scenario data | `re-psn.json`, `ps3recomp.json`, `loom.json` | steps, captions and drawing paths for the diagrams |
| Repository | `README.md`, `.github/ISSUE_TEMPLATE/*`, `.github/FUNDING.yml`, `assets/*`, `LICENSE` | description, forms, images |

## Entry points

| Entry | What starts there |
|---|---|
| Push to `main`, `workflow_dispatch`, schedule `17 * * * *` | starts `build` in `pages.yml`. The `deploy` job follows a successful build and artifact upload. On scheduled runs the `snapshot` job follows a successful deploy. |
| `python3 tools/status.py USER OUTFILE [OWNER/REPO]` | writes `OUTFILE` (the workflow passes `status.json`); `OWNER/REPO` is only for the giscus ids |
| `index.html` loads `app.js` | table, contributions, events, comments, live overlay, effects, command line |
| `docs.html` loads `app.js` | snapshot-based profile counts, generated timestamp, top button, shared effects |
| `re-psn.html`, `ps3recomp.html`, `loom.html` load `play.js` then `app.js`; `<body data-scenarios="NAME.json">` | player for that JSON file |
| `404.html` | message built from the path; loads `/me/style.css` |

## Data flow

```mermaid
sequenceDiagram
  participant W as build job
  participant S as tools/status.py
  participant A as api.github.com
  participant P as Pages artifact
  participant D as deploy job
  participant H as Deployed site
  participant B as Browser (app.js)
  W->>S: run with the built-in token
  S->>A: GET repos, check-runs, releases, pulls, events, search
  opt Token and repository provided
    S->>A: read-only GraphQL POST (giscus ids)
  end
  S-->>W: status.json (errors = count of failed calls)
  W->>W: stop a scheduled or manual run if errors > 3
  W->>P: collect site files and status.json, then upload
  Note over W,D: deploy starts after build succeeds
  D->>P: use the uploaded artifact
  D->>H: first deploy attempt
  opt First attempt fails
    Note right of D: wait 30 seconds
    D->>H: second deploy attempt
    opt Second attempt fails
      Note right of D: wait 90 seconds
      D->>H: third deploy attempt
    end
  end
  B->>H: GET status.json
  B->>B: draw using DOM methods, textContent and text nodes
  opt Home page
    B->>A: two anonymous GETs (stars, forks, last push, events)
    B->>B: on success, redraw projects, activity and profile totals
  end
```

`main()` in `tools/status.py` writes `status.json` with `generated`, `user`, `repos[]`, `events[]`, `contrib[]`, `giscus` (or `null`), `errors` and `build.sha`. Each repo has `name`, `full_name`, `url`, `fork`, `description`, `stars`, `forks`, `pushed_at` and `branch`. It also has `ci{state,total,summary}`, `release{tag,date,pre,url}`, `open_prs` and `open_issues`. The `release.unknown` field is optional. Each event has `at`, `what` and `repo`. Each contribution has `repo`, `number`, `title`, `pr`, `state`, `updated` and `url`.

Failure handling varies by call. CI can return `state: "unknown"` and `total: 0`. Releases can set `unknown: true`. Pull request and issue counts can be `null`. Events and contributions can be empty. An unhandled repository-list error stops generation and fails the build.

Scenario files: `{ "scenarios": [ { id, title, summary, steps: [ { from, to, message, caption, kind, path, lost } ] } ] }`. `path` is a list of `[x, y]` points in the diagram's coordinates; `lost` stops the packet part-way.

## Control flow in the browser

```mermaid
flowchart LR
  load["app.js page load"] --> fetch["fetch status.json"]
  fetch -->|ok| draw["draw the timestamp and profile totals<br/>home page also draws projects, contributions and activity and can load comments"]
  fetch -->|fail| err["error line in the table (index only)"]
  draw --> extras["extras(d) logs a console greeting<br/>the home page can also show a mood line"]
  extras --> live["live(d) on the home page<br/>if both GETs succeed, redraw projects, activity and profile totals"]
  key["home-page keydown"] -->|"? or : after data loads"| bar["command bar: runCommand()"]
  key -->|"Konami sequence"| ansi["ansi() toggles html.ansi"]
  controls["home-page controls"] --> sort["sorting and fork toggling"]
  controls --> pager["contribution paging"]
  sort --> projects["render() redraws projects"]
  pager --> contrib["renderContrib() redraws contributions"]
```

`app.js` is one IIFE shared by five pages. Shared handlers expect markup such as the top button. The table and live overlay require `rowsEl`, which exists on the home page. The file starts with helpers (`time`, `ago`, `el`, `link`, `num`), then covers the table and lists, comments, button handlers, scroll and top button, effects (bounce, confetti, banner ads, fall and restore), live overlay and mood line, and terminal extras.

`play.js` keeps the state machine (`create`, `play`, `pause`, `forward`, `back`, `jump`, `tick`) separate from the DOM builders (`mount` and the helpers). Its transitions update each scenario's playback state in place. The file is one IIFE that fetches the scenario file named on `<body>`. If the fetch fails, the static page stays as it is.

## Rules the code keeps

- Text goes in with DOM methods, including `textContent` and `createTextNode`.
- Data-driven links are restricted to GitHub. Fixed links include the open-net project site, Ko-fi and Discord. The site fetches `status.json` and scenario JSON locally and uses the GitHub API and the optional giscus widget.
- No cookies, no browser storage, no external fonts.
- Actions are pinned by commit. `build` is read-only for contents and keeps no token; `deploy` and `snapshot` hold their own write scopes.
- A scheduled or manual run that has more than 3 failed API calls fails on purpose, so the previous deployment stays.

## Build and test map

The build generates `status.json` and packages static files as-is. The repository has no committed test suite. Run these checks by hand before a change.

| Check | How | Covers |
|---|---|---|
| Workflow syntax | `actionlint` | `pages.yml` |
| Script syntax | Run `node --check app.js && node --check play.js` and `python3 -m py_compile tools/status.py`. | parse errors |
| Data | Run `python3 tools/status.py USER /tmp/status.json` for the REST check. Set `GITHUB_TOKEN` and append `OWNER/REPO` to exercise the giscus query. | REST calls, optional GraphQL query and file shape |
| Assets | `python3 tools/make_assets.py` rewrites `assets/banner.svg`, `assets/divider.svg` and `assets/social-preview.png` from fixed inputs; `git diff --exit-code assets` after a run shows no change; it refuses a zlib version it was not tested with | the images are reproducible |
| Local site | copy the files and a current `status.json` into one folder, `python3 -m http.server`, open `index.html` | rendering and live overlay |
| Browser behaviour | In headless Chromium over the DevTools protocol, check all five shipped pages for console errors. Exercise the home-page and scenario controls at 420 px and 1100 px. Verify that the 404 page displays the requested path. | the interactive parts and 404 path display |
| After a merge | the `pages` run is green, and `status.json` `build.sha` equals `main` | the deployment |

## Where to change what

| Want to | Edit |
|---|---|
| add a column or field | `tools/status.py` `main()`, then `render()` and the `<thead>` in `index.html` |
| change how often it runs | `cron` in `pages.yml` (GitHub may delay it) |
| add a project page | Create the `.html` and `.json` files. Add both to the `cp` line in "Collect the site" and list the new page in `docs.html`. |
| change colours | the tokens at the top of `style.css`; `html.ansi` has its own set |
| add a command-line command | the `COMMANDS` object in `app.js` and its help text |
| add a scenario | Add the scenario to the JSON and the matching HTML section with the same ID. Include an `svg.action-diagram` and one list item in `ol.steps` per step. |

## Not mapped

- The rules in `style.css` are grouped by comment headers only; they are not listed rule by rule here.
- The effects code (confetti, banner ads, fall and restore) is described by its place in the file, not step by step.
- Whether enabling the workflow through the API or committing a snapshot resets GitHub's 60-day inactivity timer is unconfirmed.

# The student website

A static website made from this repository: a page for every weekly lab, setup, fixing problems, the learning path and the projects, plus concept pages, case studies and a study plan. The build reads the Markdown, so the labs are written once.

## Build and look at it

| | macOS / Linux | Windows (PowerShell) |
| --- | --- | --- |
| Install the two packages | `python3 -m pip install -r site/requirements.txt` | `py -m pip install -r site\requirements.txt` |
| Build into `_site/` | `python3 tools/build_site.py` | `py tools\build_site.py` |
| Open http://localhost:8090 | `python3 -m http.server 8090 --bind 127.0.0.1 -d _site` | `py -m http.server 8090 --bind 127.0.0.1 -d _site` |

The build stops when a link is broken, a diagram is out of date, a macOS command has no Windows version, or a page shows something listed in `withhold.json`. Nothing here publishes the site.

## Where each part comes from

| On the website | Source |
| --- | --- |
| Lab pages | `labs/lessonNN/README.md` and each step's docstring. A new `lessonNN` folder gets a page by itself |
| Setup, fix a problem, learning path, projects | `docs/SETUP.md`, `docs/TROUBLESHOOTING.md`, `docs/LEARNING-PATH.md`, `projects/README.md` |
| Diagrams | `diagrams/*.svg`, drawn by `tools/site_diagrams.mjs` from the Mermaid in the Markdown |
| Sample output | `output/weekN-stepM.txt`, recorded by `tools/site_output.py`, which runs the real steps |
| Home, partitions and keys, flash sale | `pages/*.html` and `js/` |
| Other concept pages, companies, study plan, comparison tables and glossary | `content/*.json`. Every company entry links to the source it was written from |
| Moving figures on lab and concept pages | `js/figures.js`: one list of chapters for each page, drawn from the time so it can be paused and scrubbed |
| The film | `film/`, played by `js/yt-film.js`. To use YouTube, change `src="…"` to `video="ID"` in `POSTER` in `tools/build_site.py` |
| Screenshots for the pull request and this folder | `screenshots/`, not used by the site |
| Browser exercises | `playground/`, unchanged except for this site's header, footer and design files |
| Colours, type, components, icons | `design/`: the IS459 design system 1.0.0, copied without changes. Additions go in `site.css` |

## Rules

- **No answers.** Sample output shows the shape and blanks the values. `site_output.py` blanks first and keeps only what is listed as safe. When a README or docstring gives an answer away, add its wording to `withhold.json`.
- **No institution name, logo or label**, and no company logos. The website is independent.
- **No invented numbers.** Figures come from the labs or are worked out in the page.
- **Do not edit `design/`.** Replace it with a newer copy of the design system instead.
- **Nothing leaves the browser.** Finished steps, notes and the macOS or Windows choice stay in `localStorage` (`is459-steps`, `is459-notes`, `is459-os`, `is459-plan`, `is459-play-hdfs`, `is459-play-kafka`).

## After a change

- A step prints something new: start the simulator (see [AGENTS.md](../AGENTS.md)), run `python3 tools/site_output.py`, and read the files in `output/` before you commit them.
- A diagram changed: run `python3 tools/lab_docs.py`, then follow the instructions at the top of `tools/site_diagrams.mjs`.

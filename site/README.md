# panamalive.ai — the published site

This folder **is** the live site. Netlify watches it and redeploys whenever
anything in here changes on `main`.

## What is here

| File | What it is |
|---|---|
| `index.html` | The whole weekly page: markup, styles, data and translations in one self-contained file. Nothing is fetched at runtime except the vote counter. |
| `netlify.toml` | Build config. Publishes this folder as-is and skips builds when only the daily-post CI touched the repo. |
| `package.json` | Exists so Netlify installs `@netlify/blobs` for the function below. Without it the function 502s. |
| `netlify/functions/votes.mjs` | `/api/votes` — the rooftop vote counter, backed by Netlify Blobs. |

## The weekly flow

The page is rebuilt each Thursday for the Thursday–Wednesday week. To publish a
new week, replace `index.html` and push:

```bash
cp <new build>/pty-week.html site/index.html
git add site/index.html
git commit -m "Week of <start date>"
git push
```

Netlify builds on push. Confirm it took by checking that the deploy id changed
and that the masthead on https://panamalive.ai shows the new week — the deploy
UI has reported success on a build that never shipped before, so check the live
page, not the dashboard.

## Why this matters beyond the website

`scripts/fetch_site_events.py` reads `https://panamalive.ai/` to decide what the
daily Instagram post should say. **A stale site means stale Instagram posts.**
Publishing is not cosmetic.

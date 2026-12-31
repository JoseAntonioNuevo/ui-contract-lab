# UI Contract Lab

[**Try the four cases**](https://ui-lab.josenuevo.dev/) · [Screenshots and evidence](https://ui-lab.josenuevo.dev/evidence/) · [35-second replay](https://ui-lab.josenuevo.dev/media/replay.mp4) · [Coding agent review prompt](REVIEW.md)

An AI-generated dispatch screen showed a lost parcel in the same green as a delivered one. The original brief only named three statuses. When a fourth arrived, the component kept the label but silently inherited a positive style.

Change one input at a time and decide what should stay true. The website is an interactive reconstruction. The [browser harness](bench/README.md) runs the actual captured outputs offline.

| Try this | What to check |
|---|---|
| [Introduce a status](https://ui-lab.josenuevo.dev/#severity/lost/compare) | Does an unfamiliar label inherit a reassuring colour? |
| [Delay seven orders](https://ui-lab.josenuevo.dev/#hierarchy/7/compare) | Should all seven actions compete for attention? |
| [Repeat a customer name](https://ui-lab.josenuevo.dev/#names/same/compare) | Can you distinguish the invoice actions by their accessible names? |
| [Refresh under the pointer](https://ui-lab.josenuevo.dev/#position/long/compare) | Does the click still reach the intended ID? |

Press **1–4** to switch examples, **N** to advance, **O**, **R** or **B** for original, repaired or both, and **S** on desktop to toggle stage view. In the position case, **P** plays the sequence. Shortcuts can be disabled. All data is fictional.

## Run the application

Use Node.js 22.23.4 or newer compatible with Astro 7 and npm. The site uses static Astro pages, plain CSS and browser JavaScript. No API key, database or live model is needed.

```sh
npm ci
npm run dev
```

For a production build, run `npm run build` and serve `dist/`. Cloudflare Workers serves static files only. The custom hostname in `wrangler.jsonc` belongs to this project. Replace it with your own before deploying a fork.

## Verify the research

These commands verify the archived responses and observations with the Python standard library alone.

```sh
python3 bench/run.py --recorded
python3 replication/check.py
python3 ablation/check.py
```

For a fresh browser replay, use Python 3.12 from a non-root account. After installing the dependencies, the replay works offline. Run the site test after building the Astro app.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r bench/requirements.txt
python -m playwright install chromium
python -m unittest discover -s bench
python bench/run.py
python replication/check.py --browser
python ablation/check.py --browser
npm run build
python tests/site.py
```

The [original study](bench/README.md) contains 60 related Claude-generated components and 30 targeted repairs. All 60 initial variants passed the static checks. At 390 CSS pixels, a simulated click at its previous position reached the intended record 8 times, a different record 27 times and no action 25 times. Reacquiring the button by ID selected the correct record in all 60.

The [repair follow-up](ablation/README.md) asks what an agent needs to fix a UI that already passes its checks. Across 28 attempts on failing components, another audit repaired 0, one recorded failure repaired 20 and a written rule repaired 21.

The [seeded follow-up](replication/README.md) adds four other model routes. It includes 120 new generations and 20 repeats. Only five repeat pairs produced identical code. All experiments use synthetic data, with no participants or real transactions. A replay depends on fonts and browser geometry. The counts are not estimates of real-world error rates or a model leaderboard.

## Credits

Created by [Jose Antonio Nuevo](https://josenuevo.dev) with AI-assisted implementation and testing. The initial inspiration was [@gkurttech’s UI critique series](https://x.com/gkurttech/status/2136014514784989589). The examples, fixtures and browser replays here were created for this project.

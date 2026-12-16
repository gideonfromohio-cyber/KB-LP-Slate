# Kenny Beecham's League Pass Slate

A web tool for building the nightly League Pass Slate graphic. Pick the games (or hit **Autofill games**), give each a score and a short blurb, then download the PNG.

## What's in here

| File | What it does |
|---|---|
| `docs/index.html` | The whole tool. Fonts, logos, background and a backup copy of the schedule are built in. |
| `docs/schedule.json` | The NBA schedule that Autofill uses. Updated automatically every morning. |
| `docs/robots.txt` | Asks search engines not to list the site. The page also has a "noindex" tag. |
| `scripts/update_schedule.py` | Downloads the latest schedule from fixturedownload.com and rewrites `docs/schedule.json`. |
| `.github/workflows/update-schedule.yml` | Runs that script every day at 5:17 AM Eastern and saves the result. |
| `wrangler.jsonc` | Only used if you host on Cloudflare. Tells it to serve the `docs` folder. |

## Hosting option A: GitHub Pages (no login on the site)

1. Repository **Settings → Pages**.
2. Source: **Deploy from a branch**. Branch: **main**, folder: **/docs**. Save.
3. The site address appears after a minute (`https://<you>.github.io/<repo>/`).

On a free GitHub account the repository has to be public for this.

## Hosting option B: Cloudflare (repository can be private, site can require a login)

1. Create a free Cloudflare account, then go to **Workers & Pages → Create → Import a repository** and connect this GitHub repository.
2. Leave the build command empty and deploy. Cloudflare reads `wrangler.jsonc` and serves the `docs` folder at `https://league-pass-slate.<your-subdomain>.workers.dev`.
3. To require a login: open the project, go to **Settings → Domains & Routes**, and choose **Enable Cloudflare Access** for the workers.dev address (all traffic). Add the email addresses that should get in. Those people sign in with a one-time code sent to their email.

Every time the daily update saves a new schedule, Cloudflare redeploys the site automatically.

## Updating the schedule by hand

**Actions** tab → **Update NBA schedule** → **Run workflow**. The site picks up the new schedule a minute or two later.

## If the daily update stops

GitHub pauses scheduled workflows in public repositories after 60 days without activity. If that happens: **Actions** tab → **Update NBA schedule** → **Enable workflow**.

The script refuses to save a schedule that looks broken (too few games, or a team playing twice in one night), so a bad download never replaces a good schedule.

## Next season

Nothing to change: the script works out the season from the date (from August on, it fetches the season that starts that fall). Playoff games show up once fixturedownload.com adds them.

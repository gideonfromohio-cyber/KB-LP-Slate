"""Download the NBA schedule from fixturedownload.com and write docs/schedule.json for the slate generator.

Run by .github/workflows/update-schedule.yml every morning. Times in the source are UTC; games are
grouped by their Eastern-time date so late West Coast tips stay on the right night.
Usage: python scripts/update_schedule.py [local.json|local.csv]   (a local file skips the download, for testing)
"""
import csv, io, json, sys, time, urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
NAMES = {"Atlanta Hawks":"ATL","Boston Celtics":"BOS","Brooklyn Nets":"BKN","Charlotte Hornets":"CHA","Chicago Bulls":"CHI","Cleveland Cavaliers":"CLE","Dallas Mavericks":"DAL","Denver Nuggets":"DEN","Detroit Pistons":"DET","Golden State Warriors":"GSW","Houston Rockets":"HOU","Indiana Pacers":"IND","LA Clippers":"LAC","Los Angeles Lakers":"LAL","Memphis Grizzlies":"MEM","Miami Heat":"MIA","Milwaukee Bucks":"MIL","Minnesota Timberwolves":"MIN","New Orleans Pelicans":"NOP","New York Knicks":"NYK","Oklahoma City Thunder":"OKC","Orlando Magic":"ORL","Philadelphia 76ers":"PHI","Phoenix Suns":"PHX","Portland Trail Blazers":"POR","Sacramento Kings":"SAC","San Antonio Spurs":"SAS","Toronto Raptors":"TOR","Utah Jazz":"UTA","Washington Wizards":"WAS"}
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; league-pass-slate-schedule/1.0)", "Accept": "application/json,text/csv,*/*"}

now = datetime.now(ET)
season = now.year if now.month >= 8 else now.year - 1        # 2026-27 season -> "nba-2026"


def fetch(url):
    last = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=60) as r:
                return r.read().decode("utf-8-sig")
        except Exception as e:                      # network hiccup or refusal: wait and retry
            last = e
            print(f"  {url} attempt {attempt + 1} failed: {e}")
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"{url}: {last}")


def rows_from_json(text):
    for g in json.loads(text):
        yield g["HomeTeam"], g["AwayTeam"], datetime.strptime(g["DateUtc"], "%Y-%m-%d %H:%M:%SZ")


def rows_from_csv(text):
    for r in csv.DictReader(io.StringIO(text)):
        yield r["Home Team"], r["Away Team"], datetime.strptime(r["Date"].strip(), "%d/%m/%Y %H:%M")


def load():
    if len(sys.argv) > 1:
        text = open(sys.argv[1], encoding="utf-8-sig").read()
        return list(rows_from_json(text) if text.lstrip().startswith("[") else rows_from_csv(text))
    errors = []
    for url, parse in [(f"https://fixturedownload.com/feed/json/nba-{season}", rows_from_json),
                       (f"https://fixturedownload.com/download/csv/nba-{season}", rows_from_csv)]:
        try:
            text = fetch(url)
            rows = list(parse(text))
            print(f"Downloaded {url} ({len(rows)} rows)")
            return rows
        except Exception as e:
            errors.append(f"{url}: {e}")
    sys.exit("Could not download the schedule:\n  " + "\n  ".join(errors))


days, unknown = {}, 0
for home, away, utc in load():
    h, a = NAMES.get((home or "").strip()), NAMES.get((away or "").strip())
    if not h or not a:            # e.g. playoff or NBA Cup slots not decided yet
        unknown += 1
        continue
    t = utc.replace(tzinfo=timezone.utc).astimezone(ET)
    days.setdefault(t.strftime("%Y-%m-%d"), []).append((t.strftime("%H:%M"), a, h))

games = sum(len(v) for v in days.values())
# Refuse to publish something broken: keep yesterday's file instead.
if games < 900:
    sys.exit(f"Only {games} games parsed - not updating docs/schedule.json")
for d, v in days.items():
    teams = [x for _, a, h in v for x in (a, h)]
    if len(teams) != len(set(teams)):
        sys.exit(f"A team plays twice on {d} - not updating docs/schedule.json")

out = {"updated": now.strftime("%Y-%m-%d"), "days": {d: [[a, h] for _, a, h in sorted(v)] for d, v in sorted(days.items())}}
with open("docs/schedule.json", "w") as f:
    json.dump(out, f, separators=(",", ":"))
print(f"docs/schedule.json: {games} games over {len(days)} nights ({min(days)} to {max(days)}); {unknown} undecided slots skipped")

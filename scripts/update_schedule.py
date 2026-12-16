"""Download the NBA schedule from fixturedownload.com and write docs/schedule.json for the slate generator.

Run by .github/workflows/update-schedule.yml every morning. Times in the source are UTC; games are
grouped by their Eastern-time date so late West Coast tips stay on the right night.
Usage: python scripts/update_schedule.py [local.csv]   (a local CSV skips the download, for testing)
"""
import csv, io, json, sys, urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
NAMES = {"Atlanta Hawks":"ATL","Boston Celtics":"BOS","Brooklyn Nets":"BKN","Charlotte Hornets":"CHA","Chicago Bulls":"CHI","Cleveland Cavaliers":"CLE","Dallas Mavericks":"DAL","Denver Nuggets":"DEN","Detroit Pistons":"DET","Golden State Warriors":"GSW","Houston Rockets":"HOU","Indiana Pacers":"IND","LA Clippers":"LAC","Los Angeles Lakers":"LAL","Memphis Grizzlies":"MEM","Miami Heat":"MIA","Milwaukee Bucks":"MIL","Minnesota Timberwolves":"MIN","New Orleans Pelicans":"NOP","New York Knicks":"NYK","Oklahoma City Thunder":"OKC","Orlando Magic":"ORL","Philadelphia 76ers":"PHI","Phoenix Suns":"PHX","Portland Trail Blazers":"POR","Sacramento Kings":"SAC","San Antonio Spurs":"SAS","Toronto Raptors":"TOR","Utah Jazz":"UTA","Washington Wizards":"WAS"}

now = datetime.now(ET)
season = now.year if now.month >= 8 else now.year - 1        # 2026-27 season -> "nba-2026"
if len(sys.argv) > 1:
    text = open(sys.argv[1], encoding="utf-8-sig").read()
else:
    req = urllib.request.Request(f"https://fixturedownload.com/download/csv/nba-{season}", headers={"User-Agent": "league-pass-slate-schedule-updater"})
    text = urllib.request.urlopen(req, timeout=60).read().decode("utf-8-sig")

days, unknown = {}, 0
for r in csv.DictReader(io.StringIO(text)):
    h, a = NAMES.get(r["Home Team"].strip()), NAMES.get(r["Away Team"].strip())
    if not h or not a:            # e.g. playoff or NBA Cup slots not decided yet
        unknown += 1
        continue
    t = datetime.strptime(r["Date"].strip(), "%d/%m/%Y %H:%M").replace(tzinfo=timezone.utc).astimezone(ET)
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

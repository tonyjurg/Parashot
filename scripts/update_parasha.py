"""Generate Jekyll data for the coming Shabbat using Hebcal's calendar API."""

import argparse
import json
import os
import re
import time
import unicodedata
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

import yaml


ROOT = Path(__file__).resolve().parents[1]
def load_portions(root=ROOT):
    return yaml.safe_load((root / "_data" / "portion_facts.yml").read_text(encoding="utf-8"))


NAMES = tuple(portion["hebcal_name"] for portion in load_portions())
DOUBLES = [(22, 23), (27, 28), (29, 30), (32, 33),
           (39, 40), (42, 43), (51, 52)]


def normalize(text):
    text = unicodedata.normalize("NFKD", text).casefold()
    return re.sub(r"[^a-z0-9]", "", text)


def build_pages(root=ROOT):
    """Map Hebcal names to the clean routes from the shared portion data."""
    portions = load_portions(root)
    if [portion["number"] for portion in portions] != list(range(1, 55)):
        raise ValueError("Expected 54 numbered portions")
    pages = {}
    for portion in portions:
        if not (root / portion["folder"] / "README.md").is_file():
            raise ValueError(f'Missing page for {portion["name"]}')
        pages[normalize(portion["hebcal_name"])] = [{
            "name": portion["name"],
            "url": portion["url"],
        }]
    for first, second in DOUBLES:
        first_name = portions[first - 1]["hebcal_name"]
        second_name = portions[second - 1]["hebcal_name"]
        pages[normalize(f"{first_name}-{second_name}")] = (
            pages[normalize(first_name)] + pages[normalize(second_name)]
        )
    return pages


def upcoming_shabbat(today):
    # On Saturday, retain that day's reading until Sunday.
    return today + timedelta(days=(5 - today.weekday()) % 7)


def fetch_calendar(start, israel, end=None):
    params = {"v": "1", "cfg": "json", "s": "on", "maj": "on",
              "start": start.isoformat(), "end": (end or start).isoformat(),
              "i": israel, "lg": "s"}
    request = Request("https://www.hebcal.com/hebcal?" + urlencode(params),
                      headers={"User-Agent": "Parashot-GitHub-Pages"})
    for attempt in range(3):
        try:
            with urlopen(request, timeout=30) as response:
                return json.load(response)
        except (OSError, ValueError):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def build_reading(calendar, shabbat, israel, pages):
    items = calendar["items"]
    if not isinstance(items, list):
        raise ValueError("Unexpected Hebcal response")
    events = [item for item in items if item.get("date") == shabbat.isoformat()]
    portions = [item for item in events if item.get("category") == "parashat"]
    data = {
        "date": shabbat.isoformat(),
        "date_label": f"{shabbat.day} {shabbat:%B %Y}",
        "cycle": "Israel" if israel == "on" else "Diaspora",
        "portions": [],
        "torah": "",
    }
    if portions:
        if len(portions) != 1:
            raise ValueError("Expected one parasha event")
        event = portions[0]
        name = event["title"].removeprefix("Parashat ")
        key = normalize(name)
        if key not in pages:
            raise ValueError(f"Unmapped Hebcal portion: {name}")
        data["portions"] = pages[key]
        data["torah"] = event.get("leyning", {}).get("torah", "")
    else:
        festivals = [item for item in events if item.get("category") == "holiday"
                     and item.get("leyning", {}).get("torah")]
        if not festivals:
            raise ValueError(f"No Torah reading returned for {shabbat}")
        data["festival"] = "; ".join(item["title"] for item in festivals)
        data["torah"] = "; ".join(item["leyning"]["torah"] for item in festivals)
    return data


def next_dates(calendar, today, israel, pages):
    """Upcoming readings in date order for every portion, including Simchat Torah."""
    dates = {}
    for event in sorted(calendar["items"], key=lambda item: item["date"]):
        day = date.fromisoformat(event["date"])
        if day < today:
            continue
        category = event.get("category")
        title = event.get("title", "")
        if category == "parashat":
            key = normalize(title.removeprefix("Parashat "))
        elif category == "holiday" and (
            title == "Simchat Torah" or (israel == "on" and title == "Shmini Atzeret")
        ):
            key = normalize(NAMES[-1])
        else:
            continue
        if key not in pages:
            raise ValueError(f"Unmapped Hebcal portion: {title}")
        for portion in pages[key]:
            dates.setdefault(portion["url"], []).append({
                "date": day.isoformat(),
                "date_label": f"{day.day} {day:%B %Y}",
                "event": title,
            })
    if len(dates) != len(NAMES):
        raise ValueError(f"Hebcal calendar has only {len(dates)} of 54 upcoming readings")
    return dates


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", type=date.fromisoformat,
                        help="Override today's date (YYYY-MM-DD) for previews")
    args = parser.parse_args()
    israel = os.getenv("HEBCAL_ISRAEL", "off")
    if israel not in {"on", "off"}:
        raise ValueError("HEBCAL_ISRAEL must be 'on' or 'off'")
    today = args.date or datetime.now(
        ZoneInfo(os.getenv("SITE_TIMEZONE", "Europe/Amsterdam"))
    ).date()
    shabbat = upcoming_shabbat(today)
    pages = build_pages()
    calendar = fetch_calendar(today, israel, today + timedelta(days=420))
    data = build_reading(calendar, shabbat, israel, pages)
    data["next_dates"] = next_dates(calendar, today, israel, pages)
    output = ROOT / "_data" / "next_shabbat.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                      encoding="utf-8")
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

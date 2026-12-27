"""Check calendar boundaries, repository links, and exceptional readings."""

import unittest
from datetime import date
import yaml
from validate_readings import validate_editorial

from update_parasha import (
    DOUBLES, NAMES, ROOT, build_pages, build_reading, next_dates, upcoming_shabbat,
)


class ReadingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = build_pages()

    def reading(self, title, day=date(2026, 11, 14)):
        return build_reading({"items": [{
            "date": day.isoformat(), "category": "parashat",
            "title": "Parashat " + title,
        }]}, day, "off", self.pages)

    def test_every_link_has_a_repository_page(self):
        self.assertEqual(len(NAMES), 54)
        self.assertEqual(len(self.pages), 61)
        data = yaml.safe_load((ROOT / "_data/portion_facts.yml").read_text(encoding="utf-8"))
        by_url = {portion["url"]: portion for portion in data}
        for portions in self.pages.values():
            for portion in portions:
                path = ROOT / by_url[portion["url"]]["folder"] / "README.md"
                self.assertIn("permalink: " + portion["url"], path.read_text(encoding="utf-8"))
                self.assertTrue(path.is_file(), path)

    def test_editorial_query_range(self):
        reading = {"book": "Genesis", "start": "1:1", "end": "6:8"}
        raw = """meaning: In the beginning
summary: Creation
hebcal: ""
queries: |-
  Verse | Query | Short description
  --- | --- | ---
  Gen. 1:1 | Creation | The first verse
"""
        self.assertIn("Gen. 1:1", validate_editorial(raw, reading)["queries"])
        with self.assertRaisesRegex(ValueError, "falls outside"):
            validate_editorial(raw.replace("Gen. 1:1", "Gen. 7:1"), reading)

    def test_spelling_variants(self):
        for hebcal, local in [("Shmini", "Shemini"), ("Sh’lach", "Shlach Lecha"),
                              ("Vaera", "Va'era"), ("Beha’alotcha", "BehaAlotcha")]:
            self.assertEqual(self.reading(hebcal)["portions"][0]["name"], local)

    def test_all_double_portions_and_single_hyphenated_name(self):
        for first, second in DOUBLES:
            title = f"{NAMES[first - 1]}-{NAMES[second - 1]}"
            self.assertEqual(len(self.reading(title)["portions"]), 2)
        self.assertEqual(len(self.reading("Lech-Lecha")["portions"]), 1)

    def test_week_and_year_boundaries(self):
        for current, expected in [("2026-11-08", "2026-11-14"),
                                  ("2026-11-14", "2026-11-14"),
                                  ("2026-11-15", "2026-11-21"),
                                  ("2026-12-31", "2027-01-02")]:
            self.assertEqual(upcoming_shabbat(date.fromisoformat(current)).isoformat(),
                             expected)

    def test_festival_replaces_regular_portion(self):
        day = date(2026, 4, 4)
        data = build_reading({"items": [{
            "date": day.isoformat(), "category": "holiday", "title": "Pesach III (CH''M)",
            "leyning": {"torah": "Exodus 33:12-34:26"},
        }]}, day, "on", self.pages)
        self.assertEqual(data["portions"], [])
        self.assertIn("Pesach", data["festival"])
        self.assertEqual(data["cycle"], "Israel")

    def test_next_dates_include_combined_and_festival_readings(self):
        day = date(2026, 12, 21)
        combined = {number for pair in DOUBLES for number in pair}
        events = [{"date": "2027-01-02", "title": f"Parashat {name}", "category": "parashat"}
                  for number, name in enumerate(NAMES, 1)
                  if number not in combined and number != 54]
        events.extend({"date": "2027-02-06", "title": f"Parashat {NAMES[first-1]}-{NAMES[second-1]}",
                       "category": "parashat"} for first, second in DOUBLES)
        events.append({"date": "2027-10-24", "title": "Simchat Torah", "category": "holiday"})
        events.insert(0, {"date": "2028-01-01", "title": "Parashat Bereshit", "category": "parashat"})
        events.append({"date": "2026-12-19", "title": "Parashat Bereshit", "category": "parashat"})
        dates = next_dates({"items": events}, day, "off", self.pages)
        self.assertEqual(len(dates), 54)
        self.assertEqual([entry["date"] for entry in dates["/parashot/01-bereshit/"]],
                         ["2027-01-02", "2028-01-01"])
        self.assertEqual(dates["/parashot/22-vayakhel/"], dates["/parashot/23-pekudei/"])
        self.assertEqual(dates["/parashot/54-vezot-haberakhah/"][0]["date"], "2027-10-24")

    def test_missing_and_unknown_readings_fail(self):
        with self.assertRaises(ValueError):
            build_reading({"items": []}, date(2026, 11, 14), "off", self.pages)
        with self.assertRaises(ValueError):
            self.reading("Unknown portion")
        with self.assertRaises(ValueError):
            build_reading({"items": {}}, date(2026, 11, 14), "off", self.pages)


if __name__ == "__main__":
    unittest.main()

"""Check portion pages against the full readings from hebcal/hebcal-leyning
(src/aliyot.json, first through seventh aliyah), recorded in torah_readings.csv.
"""

import csv
import json
import re
import sys
import subprocess
import yaml
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
BOOKS = dict(Gen="Genesis", Ex="Exodus", Lev="Leviticus", Num="Numbers",
             Deut="Deuteronomy")
HTML_LINK = re.compile(r'<a\s+href="([^"]*)"[^>]*>([^<]*)</a>', re.I)
MD_LINK = re.compile(r'\[([^\]]+)\]\(([^)]+)\)')


def first_reference(cell):
    """Return the visible reference and its optional STEP link target."""
    cell = cell.strip()
    if html := HTML_LINK.fullmatch(cell):
        url, label = html.groups()
    elif markdown := MD_LINK.fullmatch(cell):
        label, url = markdown.groups()
    else:
        return cell, None
    target = re.search(r'reference=([^&]+)', unquote(url))
    if urlsplit(url).hostname != "www.stepbible.org" or not target:
        raise ValueError(f"Missing STEP reference in {url}")
    return label.strip(), target[1]


def coordinates(reference, book):
    match = re.fullmatch(r'([A-Za-z]+)\.?\s*(.+)', reference.strip())
    if not match or BOOKS.get(match[1], match[1]) != book:
        raise ValueError(f"Expected {book}, found {reference}")
    # Parentheses give alternate verse numbering in some query labels.
    body = re.sub(r'\s*\((?:KJV|BHS)\)', '', match[2])
    body = re.sub(r'\((\d+(?::\d+)?)(?: BHS)?\)', r',\1', body)
    if body.strip().isdecimal():
        return [(int(body), None)]
    chapter = None
    result = []
    for token in re.split(r'[,;&-]', body):
        token = token.strip()
        if ':' in token:
            chapter, verse = map(int, token.split(':'))
        elif chapter is None:
            raise ValueError(f"Missing chapter in {reference}")
        else:
            verse = int(token)
        result.append((chapter, verse))
    return result


def validate_hebrew_reading(portion, start, end):
    number = portion["number"]
    reader = json.loads((ROOT / "assets/data/hebrew" / f"{number}.json").read_text(encoding="utf-8"))
    latin_book = {"Numbers": "Numeri", "Deuteronomy": "Deuteronomium"}.get(portion["book"], portion["book"])
    verses = reader["verses"]
    refs = [(verse["chapter"], verse["verse"]) for verse in verses]
    words = [word for verse in verses for word in verse["words"]]
    if (reader["number"] != number or reader["book"] != portion["book"]
            or reader["version"] != "2021" or reader["shebanqBook"] != latin_book
            or len(refs) != portion["statistics"]["verses"]
            or refs != sorted(set(refs)) or refs[0] != start or refs[-1] != end
            or len(words) != portion["words"]):
        raise ValueError("Hebrew reader does not match the portion's range or statistics")
    for word in words:
        if (not all(isinstance(word.get(key), str) for key in ("text", "after", "gloss"))
                or not isinstance(word.get("ends"), list)
                or any(kind not in ("phrase", "clause", "sentence") for kind in word["ends"])):
            raise ValueError("Invalid annotation in Hebrew reader")


def check_reference(ref, book, start, last):
    for ch, verse in coordinates(ref, book):
        if verse is None:
            inside = start[0] <= ch <= last[0]
        else:
            inside = verse > 0 and start <= (ch, verse) <= last
        if not inside:
            raise ValueError(f"{ref} falls outside {book} {start[0]}:{start[1]}–{last[0]}:{last[1]}")


def validate_page(page, reading, portion):
    book = reading["book"]
    start, end = [tuple(map(int, reading[key].split(':'))) for key in ("start", "end")]
    expected = [start, end]
    number = reading["number"]
    if (portion["number"] != int(number) or portion["book"] != book
            or coordinates(f'{book} {portion["range"]}', book) != expected
            or portion["folder"] != page.parent.relative_to(ROOT).as_posix()):
        raise ValueError("Portion data differs from canonical reading")
    front = yaml.safe_load(page.read_text(encoding="utf-8").split("---")[1])
    if front["permalink"] != portion["url"] or front["parasha"] != int(number):
        raise ValueError("Page route does not match portion data")
    text = portion["torah"]
    torah = re.search(r'^Torah:\s*(<a\b[^>]+>[^<]+</a>|\[[^\]]+\]\([^)]+\))', text, re.M)
    if not torah:
        raise ValueError("Missing Torah reading link")
    for ref in first_reference(torah[1]):
        if not ref or coordinates(ref, book) != expected:
            raise ValueError(f"Incorrect Torah reading {ref}")

    for chart in portion["charts"]:
        if not chart["alt"] or not (page.parent / unquote(chart["file"])).is_file():
            raise ValueError(f'Missing chart or alternative text: {chart["file"]}')
    required_notebooks = ("hapax.ipynb", "lexical_parallels.ipynb",
                          "delta_mt_and_sp.ipynb", "parasha_analysis.ipynb")
    for notebook in required_notebooks:
        if not (page.parent / notebook).is_file() or notebook not in portion["notebooks"]:
            raise ValueError(f"Missing notebook or notebook link: {notebook}")
    required_analyses = ("hapax_legomena", "lexical_parallels", "differences_MT_SP",
                         "levenshtein_differences_MT_SP", "spelling_differences_SP_MT")
    for kind in required_analyses:
        filename = portion["analyses"].get(kind)
        if not filename or not (page.parent / filename).is_file():
            raise ValueError(f"Missing data sheet: {kind}")
    stats = portion["statistics"]
    if (stats["verses"] <= 0 or stats["phrases"] <= 0
            or stats["direct_speech_words"] + stats["narrative_words"] > portion["words"]
            or sum(stats["phrase_functions"].values()) > stats["phrases"]
            or not all(portion["haftarah"].get(tradition) for tradition in ("ashkenazi", "sephardi"))):
        raise ValueError("Missing or inconsistent key facts")
    if len(portion["top_terms"]) != 10 or portion["words"] <= 0:
        raise ValueError("Missing statistics")
    # BHS splits the Decalogue differently and numbers Yitro through Ex 20:26.
    bhs_end = (20, 26) if number == "17" else end
    validate_hebrew_reading(portion, start, bhs_end)
    for row in portion.get("hapax_markdown", "").splitlines()[2:]:
        link = HTML_LINK.match(row)
        if not link:
            raise ValueError(f"Unrecognized hapax row: {row}")
        for ref in first_reference(link[0]):
            check_reference(ref, book, start, bhs_end)
    for sheet in page.parent.glob("*.html"):
        data = sheet.read_text(encoding="utf-8")
        if sheet.name.startswith("lexical_parallels("):
            # Only the source heading belongs to this portion. Table rows are parallels.
            data = ''.join(re.findall(r'<h4>.*?</h4>', data, re.S))
        for link in HTML_LINK.finditer(data):
            if 'reference=' in link[1]:
                for ref in first_reference(link[0]):
                    check_reference(ref, book, start, bhs_end)


def validate_editorial(raw, reading):
    fields = yaml.safe_load(raw)
    expected = {"meaning", "summary", "queries", "hebcal"}
    if not isinstance(fields, dict) or set(fields) != expected:
        raise ValueError("Expected meaning, summary, queries and hebcal")
    if any(not isinstance(value, str) for value in fields.values()):
        raise ValueError("Each field must be text")
    if not fields["meaning"].strip() or not fields["summary"].strip():
        raise ValueError("Meaning and summary must contain text")

    book = reading["book"]
    start, end = [tuple(map(int, reading[key].split(":"))) for key in ("start", "end")]

    rows = fields["queries"].strip().splitlines()
    if rows and (len(rows) < 3 or not rows[0].startswith("Verse | Query |")
                 or not re.fullmatch(r"-+ *\| *-+ *\| *-+", rows[1].strip())):
        raise ValueError("Expected a query table with a header, separator and at least one row")
    for row in rows[2:]:
        row = row.strip().strip('|').strip()
        # A STEP URL itself can contain a vertical bar, even in an HTML link.
        link = HTML_LINK.match(row) or MD_LINK.match(row)
        cell = link[0] if link else row.partition('|')[0].strip()
        rest = row[len(cell):].strip()
        if not cell or not rest.startswith("|") or "|" not in rest[1:]:
            raise ValueError("Expected three columns in the query table")
        for ref in first_reference(cell):
            if ref:
                check_reference(ref, book, start, end)

    return fields


def editorial(portion, reading):
    path = Path("portions") / (portion["url"].strip("/").split("/")[-1] + ".yml")
    try:
        return validate_editorial((ROOT / path).read_text(encoding="utf-8"), reading)
    except (OSError, ValueError, yaml.YAMLError) as error:
        print(f"::warning file={path.as_posix()}::{error}", file=sys.stderr)

    # A bad edit must not prevent the other 53 pages from being published.
    for revision in ("HEAD", "HEAD^"):
        try:
            previous = subprocess.check_output(
                ["git", "show", f"{revision}:{path.as_posix()}"], cwd=ROOT, stderr=subprocess.DEVNULL
            )
            fields = validate_editorial(previous.decode("utf-8"), reading)
            print(f"Using {revision} for {path}", file=sys.stderr)
            return fields
        except (OSError, subprocess.CalledProcessError, ValueError, yaml.YAMLError):
            continue
    print(f"No valid previous file for {path}; using the portion's basic facts.", file=sys.stderr)
    return {"meaning": portion["name"], "summary": "", "queries": "", "hebcal": ""}


def main():
    portions = yaml.safe_load((ROOT / "_data/portion_facts.yml").read_text(encoding="utf-8"))
    if len(portions) != 54 or len({p["url"] for p in portions}) != 54:
        sys.exit("Expected 54 unique portion pages")
    with Path(__file__).with_name("torah_readings.csv").open(encoding="utf-8") as file:
        readings = list(csv.DictReader(file))
    if [int(row["number"]) for row in readings] != list(range(1, 55)):
        sys.exit("Expected canonical readings 1 through 54")
    errors = []
    for row, portion in zip(readings, portions):
        pages = list((ROOT / "WeeklyParasha").glob(f'{int(row["number"]):02d} - */README.md'))
        if len(pages) != 1:
            errors.append(f'Expected one page for portion {row["number"]}')
            continue
        try:
            validate_page(pages[0], row, portion)
            portion.update(editorial(portion, row))
        except ValueError as error:
            errors.append(f"{pages[0].parent.name}: {error}")
    if errors:
        sys.exit("\n".join(errors))
    output = ROOT / "_data/parashot.json"
    output.write_text(json.dumps(portions, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Validated all 54 Torah readings, query tables and data sheets.")


if __name__ == "__main__":
    main()

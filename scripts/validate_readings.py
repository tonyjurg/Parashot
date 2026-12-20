"""Check portion pages against the full readings from hebcal/hebcal-leyning
(src/aliyot.json, first through seventh aliyah), recorded in torah_readings.csv.
"""

import csv
import re
import sys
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


def validate_page(page, reading, index):
    book = reading["book"]
    start, end = [tuple(map(int, reading[key].split(':'))) for key in ("start", "end")]
    expected = [start, end]
    text = page.read_text(encoding="utf-8")
    number = reading["number"]
    pattern = rf'<a href="([^"]+)">#{number}: [^<]+? \(([^)]+)\)</a>'
    entry = re.search(pattern, index)
    if (not entry or unquote(entry[1]) != page.parent.relative_to(ROOT).as_posix()
            or coordinates(entry[2], book) != expected):
        raise ValueError("Index link or reading differs from canonical reading")
    torah = re.search(r'^Torah:\s*(<a\b[^>]+>[^<]+</a>|\[[^\]]+\]\([^)]+\))', text, re.M)
    if not torah:
        raise ValueError("Missing Torah reading link")
    for ref in first_reference(torah[1]):
        if not ref or coordinates(ref, book) != expected:
            raise ValueError(f"Incorrect Torah reading {ref}")

    def check(ref, last=end):
        for ch, verse in coordinates(ref, book):
            if verse is None:
                inside = start[0] <= ch <= last[0]
            else:
                inside = verse > 0 and start <= (ch, verse) <= last
            if not inside:
                raise ValueError(f"{ref} falls outside {book} {start[0]}:{start[1]}–{last[0]}:{last[1]}")

    if "## Related SHEBANQ queries" not in text:
        raise ValueError("Missing SHEBANQ query section")
    section = text.split("## Related SHEBANQ queries", 1)[1].split("\n##", 1)[0]
    for row in section.splitlines():
        row = row.strip().strip('|').strip()
        # A STEP URL itself can contain a vertical bar, even in an HTML link.
        link = HTML_LINK.match(row) or MD_LINK.match(row)
        cell = link[0] if link else row.partition('|')[0].strip()
        if cell and cell != "Verse" and not cell.startswith("---"):
            for ref in first_reference(cell):
                if ref:
                    check(ref)

    # BHS splits the Decalogue differently and numbers Yitro through Ex 20:26.
    bhs_end = (20, 26) if number == "17" else end
    for sheet in page.parent.glob("*.html"):
        data = sheet.read_text(encoding="utf-8")
        if sheet.name.startswith("lexical_parallels("):
            # Only the source heading belongs to this portion. Table rows are parallels.
            data = ''.join(re.findall(r'<h4>.*?</h4>', data, re.S))
        for link in HTML_LINK.finditer(data):
            if 'reference=' in link[1]:
                for ref in first_reference(link[0]):
                    check(ref, bhs_end)


def main():
    index = (ROOT / "parashot.md").read_text(encoding="utf-8")
    with Path(__file__).with_name("torah_readings.csv").open(encoding="utf-8") as file:
        readings = list(csv.DictReader(file))
    if [int(row["number"]) for row in readings] != list(range(1, 55)):
        sys.exit("Expected canonical readings 1 through 54")
    errors = []
    for row in readings:
        pages = list((ROOT / "WeeklyParasha").glob(f'{int(row["number"]):02d} - */README.md'))
        if len(pages) != 1:
            errors.append(f'Expected one page for portion {row["number"]}')
            continue
        try:
            validate_page(pages[0], row, index)
        except ValueError as error:
            errors.append(f"{pages[0].parent.name}: {error}")
    if errors:
        sys.exit("\n".join(errors))
    print("Validated all 54 Torah readings, query tables and data sheets.")


if __name__ == "__main__":
    main()

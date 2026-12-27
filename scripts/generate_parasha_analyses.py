"""Generate reproducible lexical, hapax and MT/SP reports from Text-Fabric.

The methods follow the original weekly notebooks and use the BHSaddons parasha
number feature, the ETCBC lexical cross-reference feature and SP 3.4.
"""

import argparse
from difflib import SequenceMatcher
from html import escape
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
HAPAX = "hapax_legomena"
PARALLELS = "lexical_parallels"
DIFF = "differences_MT_SP"
DISTANCE = "levenshtein_differences_MT_SP"
SPELLING = "spelling_differences_SP_MT"
COMPARISONS = (DIFF, DISTANCE, SPELLING)
REPORTS = (HAPAX, PARALLELS, *COMPARISONS)
POS = {
    "art": "article", "verb": "verb", "subs": "noun", "nmpr": "proper noun",
    "advb": "adverb", "prep": "preposition", "conj": "conjunction",
    "prps": "personal pronoun", "prde": "demonstrative pronoun",
    "prin": "interrogative pronoun", "intj": "interjection",
    "nega": "negative particle", "inrg": "interrogative particle", "adjv": "adjective",
}
SUBCLASS = {
    "nmdi": "distributive noun", "nmcp": "copulative noun", "padv": "potential adverb",
    "afad": "anaphoric adverb", "ppre": "potential preposition",
    "cjad": "conjunctive adverb", "ordn": "ordinal", "vbcp": "copulative verb",
    "mult": "noun of multitude", "focp": "focus particle", "ques": "interrogative particle",
    "gntl": "gentilic", "quot": "quotation verb", "card": "cardinal", "none": "",
}
NAME_TYPES = {
    "pers": "person", "mens": "measurement unit", "gens": "people",
    "topo": "place", "ppde": "demonstrative personal pronoun",
}


def load_portions(root=ROOT):
    return yaml.safe_load((root / "_data" / "portion_facts.yml").read_text(encoding="utf-8"))


def load_local_corpora(data_root, need_sp=True):
    """Use installed, pinned corpora without downloading any datasets."""
    from tf.fabric import Fabric

    mt_locations = [data_root / "etcbc/bhsa/tf/2021",
                    data_root / "tonyjurg/BHSaddons/tf/2021",
                    data_root / "etcbc/parallels/tf/2021"]
    mt = Fabric(locations=[str(path) for path in mt_locations], silent="deep").load(
        "parashanum g_cons g_cons_utf8 trailer sp lex gloss g_word_utf8 freq_lex ls nametype crossref",
        silent="deep",
    )
    sp = None
    if need_sp:
        sp = Fabric(locations=str(data_root / "DT-UCPH/sp/tf/3.4"), silent="deep").load(
            "g_cons g_cons_utf8 trailer sp lex", silent="deep",
        )
    if not mt or (need_sp and not sp):
        raise RuntimeError("Unable to load the required Text-Fabric corpora")
    return mt, sp


def load_notebook_corpora(need_sp=False):
    """Reuse an installed cache or fetch the source releases in a fresh Binder session."""
    from tf.app import use

    cache = Path.home() / "text-fabric-data/github"
    required = [cache / "etcbc/bhsa/tf/2021", cache / "tonyjurg/BHSaddons/tf/2021",
                cache / "etcbc/parallels/tf/2021"]
    if need_sp:
        required.append(cache / "DT-UCPH/sp/tf/3.4")
    if all(path.is_dir() for path in required):
        return load_local_corpora(cache, need_sp)
    mt = use("etcbc/bhsa", version="2021", checkout="v1.8", loadData="core",
             mod="tonyjurg/BHSaddons/tf/:79c84ec8b922c7d9632449b2d3a41324294cea03,etcbc/parallels/tf/:v2.1")
    sp = use("DT-UCPH/sp", version="3.4", checkout="v3.4.1", loadData="core") if need_sp else None
    if not mt or (need_sp and not sp):
        raise RuntimeError("Unable to load the pinned Text-Fabric datasets")
    return mt.api, sp.api if sp else None


def verse_link(section):
    book, chapter, verse = section
    return (f'<a href="https://www.stepbible.org/?q=version=NASB2020%7Creference='
            f'{escape(book)}.{chapter}:{verse}&amp;options=HNVUG" target="_blank">'
            f'{escape(book)} {chapter}:{verse}</a>')


def highlighted(base, comparison):
    chunks = []
    for tag, _, _, start, end in SequenceMatcher(None, base, comparison).get_opcodes():
        part = escape(comparison[start:end])
        chunks.append(part if tag == "equal" else f"<mark>{part}</mark>")
    return "".join(chunks)


def report_heading(title, portion):
    return f'<h2>{title} for parasha {escape(portion["name"])} ({portion["book"]} {portion["range"]})</h2>'


def table(headings, rows):
    if not rows:
        return "<p>No entries found in this analysis.</p>"
    headers = "".join(f"<th>{escape(heading)}</th>" for heading in headings)
    body = "".join("<tr>" + "".join(f"<td>{value}</td>" for value in row) + "</tr>" for row in rows)
    return f"<table><tr>{headers}</tr>{body}</table>"


def hapax_report(mt, verses, portion):
    rows = []
    F, L, T = mt.F, mt.L, mt.T
    for verse in verses:
        section = T.sectionFromNode(verse)
        for word in L.d(verse, "word"):
            if F.freq_lex.v(word) != 1:
                continue
            word_text = escape(F.g_word_utf8.v(word) or "")
            word_link = (f'<a href="https://learner.bible/text/show_text/ETCBC4/'
                         f'{section[0]}/{section[1]}/{section[2]}" target="_blank">{word_text}</a>')
            name_types = ", ".join(NAME_TYPES.get(value, value)
                                   for value in (F.nametype.v(word) or "").split(",") if value)
            rows.append((verse_link(section), word_link, escape(F.gloss.v(word) or ""),
                         escape(POS.get(F.sp.v(word), F.sp.v(word) or "")),
                         escape(SUBCLASS.get(F.ls.v(word), F.ls.v(word) or "")), escape(name_types)))
    return (report_heading("Hapax Legomena", portion)
            + table(("Verse", "Hebrew Word", "English Gloss", "Part of Speech", "Subclass", "Name Type"), rows)
            + f"<p>{len(rows)} hapaxes found.</p>")


def parallels_report(mt, verses, portion):
    parts = [report_heading("Lexical parallels", portion)]
    for verse in verses:
        crossrefs = mt.Es("crossref").f(verse)
        if not crossrefs:
            continue
        base = mt.T.text(verse)
        rows = [(verse_link(mt.T.sectionFromNode(target)), f"{confidence}%", highlighted(base, mt.T.text(target)))
                for target, confidence in crossrefs]
        parts.append(f"<h4>Cross-references for {verse_link(mt.T.sectionFromNode(verse))}</h4>"
                     f"<div style='text-align: right; font-weight: bold;'>{escape(base)}</div>"
                     + table(("Reference", "Match", "Text"), rows))
    if len(parts) == 1:
        parts.append("<p>No lexical parallels were recorded for this portion.</p>")
    return "".join(parts)


def reconstruct(api, verse):
    return "".join((api.F.g_cons.v(word) or "") + (api.F.trailer.v(word) or " ")
                   for word in api.L.d(verse, "word") if api.F.g_cons.v(word)).strip()


def clean_mt(text):
    for old, new in (("00_P", ""), ("00_S", ""), ("00", ""), ("&", " "),
                     ("ס ", ""), ("פ ", ""), ("׃", ""), ("־", " ")):
        text = text.replace(old, new)
    return text


def edit_distance(a, b):
    """Minimum single-character insertions, deletions and substitutions."""
    if a == b:
        return 0
    if len(a) < len(b):
        a, b = b, a
    previous = list(range(len(b) + 1))
    for index, char in enumerate(a, 1):
        current = [index]
        for column, other in enumerate(b, 1):
            current.append(min(current[-1] + 1, previous[column] + 1,
                               previous[column - 1] + (char != other)))
        previous = current
    return previous[-1]


def spelling_sets(api, verses):
    spellings = {}
    for verse in verses:
        if verse is None:
            continue
        for word in api.L.d(verse, "word"):
            if api.F.sp.v(word) == "nmpr":
                lexeme = api.F.lex.v(word)
                consonants = api.F.g_cons.v(word)
                if lexeme and consonants:
                    spellings.setdefault(lexeme, {}).setdefault(consonants, word)
    return spellings


def comparison_reports(mt, sp, verses, portion):
    differences = [report_heading("Differences between MT and SP", portion)]
    distances = [report_heading("Levenshtein distance >15 between MT and SP", portion)]
    spelling = [report_heading("Spelling differences in proper nouns between SP and MT", portion)]
    # Match the same book/chapter/verse coordinates, as in the original notebooks.
    sp_verses = []
    unmatched = []
    for verse in verses:
        section = mt.T.sectionFromNode(verse)
        other = sp.T.nodeFromSection(section)
        sp_verses.append(other)
        if other is None:
            unmatched.append(section)
            continue
        mt_raw, sp_raw = reconstruct(mt, verse), reconstruct(sp, other)
        # Match the original comparison criteria and raw edit-distance method.
        mt_text = clean_mt(mt.T.text(verse, "text-orig-plain"))
        sp_text = sp.T.text(other)
        block = (f"<h4>{verse_link(section)}</h4><p><b>SP:</b> {highlighted(mt_text, sp_text)}"
                 f"<br><b>MT:</b> {highlighted(sp_text, mt_text)}</p>")
        if clean_mt(mt_raw) != sp_raw:
            differences.append(block)
        distance = edit_distance(mt_raw, sp_raw)
        if distance > 15:
            distances.append(block + f"<p>Levenshtein Distance: {distance}</p>")
    mt_names, sp_names = spelling_sets(mt, verses), spelling_sets(sp, sp_verses)
    for lexeme, forms in mt_names.items():
        other = sp_names.get(lexeme, {})
        if set(forms) == set(other):
            continue
        word = next(iter(forms.values()))
        gloss = escape(mt.F.gloss.v(word) or lexeme)
        mt_spellings = ", ".join(escape(mt.F.g_cons_utf8.v(node) or "") for node in forms.values())
        sp_spellings = ", ".join(escape(sp.F.g_cons_utf8.v(node) or "") for node in other.values()) or "None"
        spelling.append(f"<h4>Word: <b>{gloss}</b> {verse_link(mt.T.sectionFromNode(word))}</h4>"
                        f"<ul><li><b>MT Spelling:</b> {mt_spellings}</li>"
                        f"<li><b>SP Spelling:</b> {sp_spellings}</li></ul>")
    if unmatched:
        note = ("<p>SP verse coordinates absent in the dataset and excluded from the comparison: "
                + ", ".join(verse_link(section) for section in unmatched) + ".</p>")
        for parts in (differences, distances, spelling):
            parts.append(note)
    for parts in (differences, distances, spelling):
        if len(parts) == 1:
            parts.append("<p>No entries found in this analysis.</p>")
    return {DIFF: "".join(differences), DISTANCE: "".join(distances), SPELLING: "".join(spelling)}


def write_reports(portion, mt, sp=None, kinds=REPORTS, root=ROOT):
    verses = [verse for verse in mt.F.otype.s("verse")
              if mt.F.parashanum.v(verse) == portion["number"]]
    if len(verses) != portion["statistics"]["verses"]:
        raise ValueError(f'{portion["name"]}: BHSaddons verse count differs from the saved analysis')
    outputs = {}
    if HAPAX in kinds:
        outputs[HAPAX] = hapax_report(mt, verses, portion)
    if PARALLELS in kinds:
        outputs[PARALLELS] = parallels_report(mt, verses, portion)
    if any(kind in kinds for kind in COMPARISONS):
        if sp is None:
            raise ValueError("Samaritan Pentateuch corpus is required for comparisons")
        outputs.update(comparison_reports(mt, sp, verses, portion))
    folder = root / portion["folder"]
    files = {}
    for kind in kinds:
        filename = portion["analyses"].get(kind, f'{kind}({portion["name"].replace(" ", "_")}).html')
        path = folder / filename
        path.write_text(outputs[kind], encoding="utf-8")
        files[kind] = path
    return files


class PortionDumper(yaml.SafeDumper):
    pass


def represent_string(dumper, value):
    multiline = "\n" in value and not any(line.endswith(" ") or "\t" in line for line in value.splitlines())
    return dumper.represent_scalar("tag:yaml.org,2002:str", value, style="|" if multiline else None)


PortionDumper.add_representer(str, represent_string)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, default=Path.home() / "text-fabric-data/github")
    args = parser.parse_args()
    portions = load_portions()
    missing = [(portion, [kind for kind in REPORTS if kind not in portion["analyses"] or not (ROOT / portion["folder"] / portion["analyses"][kind]).is_file()])
               for portion in portions]
    if not any(kinds for _, kinds in missing):
        print("All standard data sheets already exist.")
        return
    mt, sp = load_local_corpora(args.data_root, need_sp=any(
        any(kind in COMPARISONS for kind in kinds) for _, kinds in missing))
    for portion, kinds in missing:
        if not kinds:
            continue
        print(f'{portion["number"]:02d} {portion["name"]}: generating {", ".join(kinds)}', flush=True)
        for kind, path in write_reports(portion, mt, sp, kinds).items():
            portion["analyses"][kind] = path.name
        if HAPAX in kinds:
            portion.pop("hapax_markdown", None)
    destination = ROOT / "_data/portion_facts.yml"
    destination.write_text(yaml.dump(portions, Dumper=PortionDumper, sort_keys=False,
                                     allow_unicode=True, width=120), encoding="utf-8")
    print("All missing reports generated and catalogued.")


if __name__ == "__main__":
    main()

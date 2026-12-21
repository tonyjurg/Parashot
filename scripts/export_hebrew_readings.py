"""Export the BHSA 2021 Hebrew reading text and linguistic boundaries.

Run with an installed BHSA 2021 and BHSaddons Text-Fabric cache. The annotated
data are CC BY-NC 4.0, attribution DOI 10.17026/dans-z6y-skyh.
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from generate_parasha_analyses import ROOT, load_portions


BOUNDARIES = ("phrase", "clause", "sentence")


def export_readings(api, portions, destination):
    F, L, T, E = api.F, api.L, api.T, api.E
    # The last slot of a linguistic unit is its end, even for a unit crossing
    # verses or containing discontinuous slots.
    ends = {kind: {E.oslots.s(node)[-1] for node in F.otype.s(kind)}
            for kind in BOUNDARIES}
    readings = defaultdict(list)
    for verse in F.otype.s("verse"):
        number = F.parashanum.v(verse)
        if not number:
            continue
        _, chapter, verse_number = T.sectionFromNode(verse)
        book = F.book.v(L.u(verse, "book")[0])
        words = [
            {"text": F.g_word_utf8.v(word) or "", "after": F.trailer_utf8.v(word) or "",
             "gloss": F.gloss.v(word) or "", "ends": [kind for kind in BOUNDARIES if word in ends[kind]]}
            for word in L.d(verse, "word")
        ]
        readings[number].append((book, {"chapter": chapter, "verse": verse_number, "words": words}))

    destination.mkdir(parents=True, exist_ok=True)
    for portion in portions:
        number = portion["number"]
        reading = readings[number]
        verses = [verse for _, verse in reading]
        if len(verses) != portion["statistics"]["verses"] or sum(len(v["words"]) for v in verses) != portion["words"]:
            raise ValueError(f'{portion["name"]}: reader and saved verse/word statistics differ')
        metadata = {"number": number, "book": portion["book"], "shebanqBook": reading[0][0], "version": "2021"}
        # One verse per line makes the generated JSON easy to review.
        content = json.dumps(metadata, ensure_ascii=False)[:-1] + ',\n"verses":[\n'
        content += ",\n".join(json.dumps(v, ensure_ascii=False, separators=(",", ":")) for v in verses)
        content += "\n]}\n"
        (destination / f"{number}.json").write_text(content, encoding="utf-8")
    print(f"Exported {len(portions)} Hebrew readings with glosses and linguistic boundaries.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, default=Path.home() / "text-fabric-data/github")
    args = parser.parse_args()
    from tf.fabric import Fabric

    locations = [args.data_root / "etcbc/bhsa/tf/2021",
                 args.data_root / "tonyjurg/BHSaddons/tf/2021"]
    api = Fabric(locations=[str(path) for path in locations], silent="deep").load(
        "parashanum g_word_utf8 trailer_utf8 gloss book", silent="deep")
    if not api:
        raise RuntimeError("Unable to load BHSA 2021 and BHSaddons")
    export_readings(api, load_portions(), ROOT / "assets/data/hebrew")


if __name__ == "__main__":
    main()

"""Export the checked-in analysis results for the shared Jekyll layout."""

import json
import re
from pathlib import Path
from urllib.parse import quote

import yaml


ROOT = Path(__file__).resolve().parents[1]
LABELS = {
    "hapax_legomena": "Unique words (hapax legomena)",
    "differences_MT_SP": "Differences between MT and SP",
    "levenshtein_differences_MT_SP": "Differences by Levenshtein distance",
    "spelling_differences_SP_MT": "Spelling differences in proper names",
    "lexical_parallels": "Lexical parallels across the Tanakh",
}


def export_portion(portion):
    result = {"sheets": []}
    for kind, filename in portion["analyses"].items():
        path = ROOT / portion["folder"] / filename
        source = path.read_text(encoding="utf-8")
        result["sheets"].append({
            "kind": kind,
            "label": LABELS.get(kind, kind.replace("_", " ").removesuffix(".html").capitalize()),
            "url": "/" + quote(path.relative_to(ROOT).as_posix(), safe="/"),
        })
        if kind == "hapax_legomena":
            table = re.search(r"<table\b.*?</table>", source, re.S)
            if table and "<td>" in table[0]:
                result["hapax"] = table[0]
            else:
                result["hapax"] = "<p>No hapax legomena were found in this analysis.</p>"
        if kind == "differences_MT_SP":
            # The notebook exports one heading and one SP/MT paragraph per verse.
            rows = re.findall(r"<h4>(.*?)</h4>\s*<p>(.*?)</p>", source, re.S)
            if not rows:
                result["differences"] = "<p>No differences were found in this analysis.</p>"
                result["difference_count"] = 0
                continue
            table = ['<table><thead><tr><th scope="col">Verse</th><th scope="col">SP and MT</th></tr></thead><tbody>']
            table.extend(f"<tr><td>{verse}</td><td>{comparison}</td></tr>" for verse, comparison in rows)
            table.append("</tbody></table>")
            result["differences"] = "".join(table)
            result["difference_count"] = len(rows)
    return result


def main():
    portions = yaml.safe_load((ROOT / "_data/parashot.yml").read_text(encoding="utf-8"))
    results = [export_portion(portion) for portion in portions]
    path = ROOT / "_data/analysis_results.json"
    path.write_text(json.dumps(results, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Exported analyses for {len(results)} portions.")


if __name__ == "__main__":
    main()

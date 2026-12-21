"""Export the checked-in analysis results for the shared Jekyll layout."""

import json
from collections import Counter
from html import unescape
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


VERB_NAMES = {
    "wayq": "wayyiqtol (sequential past)", "perf": "perfect", "impf": "imperfect",
    "infc": "infinitive construct", "infa": "infinitive absolute",
    "ptca": "active participle", "ptcp": "passive participle", "impv": "imperative",
}
PHRASE_NAMES = {
    "Pred": "predicate", "Conj": "conjunction", "Subj": "subject", "Objc": "object",
    "Cmpl": "complement", "PreC": "predicate complement", "Time": "time",
    "Rela": "relative", "Adju": "adjunct", "Modi": "modifier", "Loca": "location",
    "PreO": "predicate object", "Intj": "interjection", "Nega": "negation", "Frnt": "fronted phrase",
}


def text(value):
    return unescape(re.sub(r"<[^>]*>", "", value)).strip()


def percent(numerator, denominator):
    return 100 * numerator / denominator if denominator else 0


def torah_totals(portions):
    totals = Counter()
    verbs = Counter()
    for portion in portions:
        stats = portion["statistics"]
        totals.update(words=portion["words"], speech=stats["direct_speech_words"],
                      classified=stats["direct_speech_words"] + stats["narrative_words"],
                      phrases=stats["phrases"],
                      top_terms=sum(term["count"] for term in portion["top_terms"]),
                      top_functions=sum(stats["phrase_functions"].values()))
        verbs.update(stats["verb_forms"])
    return totals, verbs


def chart_facts(portion, totals, all_verbs):
    stats = portion["statistics"]
    share = percent(stats["direct_speech_words"], stats["direct_speech_words"] + stats["narrative_words"])
    average = percent(totals["speech"], totals["classified"])
    first = portion["top_terms"][0]
    term_share = percent(sum(term["count"] for term in portion["top_terms"]), portion["words"])
    term_average = percent(totals["top_terms"], totals["words"])
    verb, count = max(stats["verb_forms"].items(), key=lambda item: item[1])
    verb_share = percent(count, sum(stats["verb_forms"].values()))
    verb_average = percent(all_verbs[verb], sum(all_verbs.values()))
    function, frequency = max(stats["phrase_functions"].items(), key=lambda item: item[1])
    function_share = percent(sum(stats["phrase_functions"].values()), stats["phrases"])
    function_average = percent(totals["top_functions"], totals["phrases"])
    return {
        "speech_share": round(share, 1),
        "captions": {
            "top_terms.png": f'{first["gloss"]} is the leading content lexeme ({first["count"]} occurrences). The ten leading terms account for {term_share:.1f}% of the words, versus a {term_average:.1f}% Torah-wide weighted average of each portion’s leading ten terms.',
            "speech_narrative_ratio.png": f'Direct speech accounts for {share:.1f}% of classified words ({stats["direct_speech_words"]:,} words), versus {average:.1f}% across the Torah.',
            "verbform_distribution.png": f'{VERB_NAMES[verb].capitalize()} is the most common verb form ({count} forms, {verb_share:.1f}% of verbs), versus {verb_average:.1f}% of verbs across the Torah.',
            "verbform_distribution%20%281%29.png": f'{VERB_NAMES[verb].capitalize()} is the most common verb form ({count} forms, {verb_share:.1f}% of verbs), versus {verb_average:.1f}% of verbs across the Torah.',
            "phrase_function_distribution.png": f'{PHRASE_NAMES[function].capitalize()} is the most frequent phrase function ({frequency} occurrences). The ten displayed functions account for {function_share:.1f}% of phrases, versus a {function_average:.1f}% Torah-wide weighted average of each portion’s ten leading functions.',
        }
    }


def finding(title, detail, anchor):
    return {"title": title, "detail": detail, "anchor": anchor}


def name_variant(source):
    for heading, mt, sp in re.findall(
        r"<h4>Word: (.*?)</h4><ul><li><b>MT Spelling:</b> (.*?)</li><li><b>SP Spelling:</b> (.*?)</li></ul>",
        source, re.S,
    ):
        name = re.search(r"<b>(.*?)</b>", heading)
        verse = re.search(r"<a [^>]+>(.*?)</a>", heading)
        if name and verse and text(name[1]) and text(mt) != text(sp) and text(mt) not in ("None", "") and text(sp) not in ("None", ""):
            return finding("Name spelling", f"{text(name[1])} in {text(verse[1])} appears as {text(mt)} in MT and {text(sp)} in SP.", "analysis-spelling_differences_SP_MT")
    return None


def lexical_example(source):
    candidates = []
    for heading, verse_text, table in re.findall(r"<h4>(.*?)</h4>\s*<div[^>]*>(.*?)</div>\s*(<table\b.*?</table>)", source, re.S):
        verse = re.search(r"<a [^>]+>(.*?)</a>", heading)
        if not verse:
            continue
        first = text(verse[1])
        for reference, score in re.findall(r"<tr><td><a [^>]+>(.*?)</a></td><td>(\d+)%</td>", table, re.S):
            other = text(reference)
            if first != other:
                # Favor substantive cross-book parallels over brief repeated formulae.
                matched_length = len(text(verse_text).split()) * int(score)
                candidates.append((first.split()[0] != other.split()[0], matched_length, int(score), first, other))
    if candidates:
        _, _, score, first, other = max(candidates)
        return finding("Lexical parallel", f"{first} and {other} have a {score}% match in the saved lexical comparison.", "analysis-lexical_parallels")
    return None


def hapax_rows(portion, result):
    if "hapax" in result:
        return [[text(cell) for cell in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
                for row in re.findall(r"<tr[^>]*>(.*?)</tr>", result["hapax"], re.S) if "<td" in row]
    return [[text(cell) for cell in row.split("|", 2)]
            for row in portion.get("hapax_markdown", "").splitlines()[2:] if row.strip()]


def export_portion(portion, totals, all_verbs):
    result = {"sheets": [], **chart_facts(portion, totals, all_verbs)}
    sources = {}
    for kind, filename in portion["analyses"].items():
        path = ROOT / portion["folder"] / filename
        source = path.read_text(encoding="utf-8")
        sources[kind] = source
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
    hapaxes = hapax_rows(portion, result)
    result["hapax_count"] = len(hapaxes)
    findings = []
    if "difference_count" in result:
        count = result["difference_count"]
        differences = f"The comparison sheet lists {count:,} verse entries with differences between the Masoretic Text and Samaritan Pentateuch."
        distances = re.findall(r"<h4>(.*?)</h4>\s*<p>.*?</p>\s*<p>Levenshtein Distance: (\d+)</p>", sources.get("levenshtein_differences_MT_SP", ""), re.S)
        if distances:
            verse, distance = max(distances, key=lambda item: int(item[1]))
            differences += f" The largest exported edit distance is {distance} in {text(verse)}."
        findings.append(finding("Textual differences", differences, "differences"))
    for example in (name_variant(sources.get("spelling_differences_SP_MT", "")),
                    lexical_example(sources.get("lexical_parallels", ""))):
        if example:
            findings.append(example)
    detail = f"{len(hapaxes)} hapax entries in the saved analysis."
    if hapaxes and len(hapaxes[0]) >= 3:
        verse, word, gloss = hapaxes[0][:3]
        detail += f" For example, {word} ({gloss}) in {verse}."
    findings.append(finding("Rare vocabulary", detail, "hapax"))
    term = portion["top_terms"][0]
    findings.append(finding("Repeated vocabulary", f'{term["hebrew"]} ({term["gloss"]}) occurs {term["count"]} times and leads the content-word list.', "terms"))
    if len(findings) < 3:
        findings.append(finding("Direct speech", result["captions"]["speech_narrative_ratio.png"], "statistics"))
    result["findings"] = findings
    return result


def main():
    portions = yaml.safe_load((ROOT / "_data/parashot.yml").read_text(encoding="utf-8"))
    totals, all_verbs = torah_totals(portions)
    results = [export_portion(portion, totals, all_verbs) for portion in portions]
    path = ROOT / "_data/analysis_results.json"
    path.write_text(json.dumps(results, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Exported analyses for {len(results)} portions.")


if __name__ == "__main__":
    main()

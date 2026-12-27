# Building the site

## Edit a portion

Open `portion.yml` alongside `README.md` in the relevant [WeeklyParasha folder](../WeeklyParasha/).
For example, see [Bereshit](../WeeklyParasha/01%20-%20Bereshit/portion.yml).
Edit the meaning, summary, SHEBANQ
queries or Hebcal links there. Indent each line under a `|-` by two spaces.
For queries, keep the heading and separator, then add a row per query. Use
the verse, the SHEBANQ link and a short description, separated by vertical bars.
For example, the table can contain Markdown links.

```yaml
queries: |-
  Verse | Query | Short description
  --- | --- | ---
  Gen. 1:1 | [Who is the subject of ברא?](https://shebanq.ancient-data.org/hebrew/text?iid=6282&version=2021&page=1&mr=r&qw=q) | Who creates?
```

Use `queries: ""` for a portion with no queries. The general query list lives in
[General/Shebanq.md](../General/Shebanq.md).

Run `python scripts/validate_readings.py` before building. It checks each
portion against its own reading range and combines the editable text with the
saved analysis and reading data in `_data/portion_facts.yml`. Jekyll reads the
generated `_data/parashot.json` in numerical order. If a portion has invalid YAML,
an invalid field or an out-of-range reference, the build prints a warning and
tries that file from the previous commit. If that version is unavailable or
invalid, the page still displays its reading, statistics and tools. Correct the
identified file and rebuild to restore the missing text.

Install Python dependencies and generate the inline analysis data before
building Jekyll:

```powershell
python -m pip install PyYAML
python scripts/validate_readings.py
python -m unittest discover -s scripts
python scripts/export_analyses.py
python scripts/update_parasha.py
```

The analysis exporter reads the checked-in HTML data sheets for hapax legomena
and SP/MT comparisons. All 54 portions now have standalone hapax, lexical-parallel, MT/SP, edit-distance and name-spelling data sheets. Top-term counts and the word count come from the captured statistics outputs. The notebooks are retained for
reproduction with their execution outputs cleared. When rerunning them, update
the data sheets and corresponding saved statistics before deployment.

The home page fetches the coming Saturday's Diaspora reading directly from
Hebcal, including combined and festival readings. The generated JSON is a
fallback if the API is unavailable. GitHub Actions builds on pull requests and
on pushes to main, runs HTMLProofer and empty-table checks, and deploys only
from non-pull-request builds. The Sunday schedule refreshes the fallback.

For a local Jekyll build using GitHub Pages gems, run the generated-data steps
above followed by `jekyll build`. With html-proofer 5.2.3 installed, run
`ruby scripts/proof_site.rb` to check the resulting `_site` directory.


## Key facts and captions

The verse, speech, verb and phrase statistics in the portion data were captured
from the saved BHSA notebook outputs before they were cleared. Re-run the
statistical notebook and update the corresponding record when changing these
counts. The analysis exporter derives hapax counts and concrete textual
findings from the saved data sheets (or saved hapax rows). Chart comparisons use
the word-weighted speech share among classified words, per-form verb totals,
and the weighted concentration of the top ten terms or phrase functions in
each portion. The latter comparisons measure concentration, not a corpus-wide
ranking of specific terms.

Regular Ashkenazi and Sephardi readings follow the Hebcal full-kriyah
[reading table](https://github.com/hebcal/hebcal-leyning/blob/main/src/aliyot.json);
when a separate Sephardi reading is absent the table uses the regular reading
for both. The calendar export covers the next 420 days so all 54 portions,
including combined portions and Vezot Haberakhah at Simchat Torah, have a date.
Each portion page selects the next date at local midnight.


## Reproduce the standard notebooks

Every portion has four standard notebooks: `parasha_analysis.ipynb`,
`hapax.ipynb`, `lexical_parallels.ipynb`, and `delta_mt_and_sp.ipynb`.
The completed notebook set uses the shared `generate_parasha_analyses.py`
implementation for its new reports. Run the cells from a checkout or open
the notebook via the Reproduce link in each analysis section. On a fresh
Binder session, the notebooks fetch the pinned versions of the corpora.

To fill missing reports locally from installed Text-Fabric corpora, run:

```powershell
python scripts/generate_parasha_analyses.py
python scripts/validate_readings.py
python scripts/export_analyses.py
```

The defaults use `~/text-fabric-data/github`; supply `--data-root` for
a different location. Data are BHSA version 2021 (release v1.8), BHSaddons
revision 79c84ec8b922c7d9632449b2d3a41324294cea03, ETCBC parallels
version 2021 (release v2.1), and SP version 3.4 (release v3.4.1).
The generator uses the BHSaddons parasha numbers and checks verse counts
against the existing statistics before writing a report. It compares SP
and MT by book, chapter and verse, exactly as the original notebooks do.
Unmatched coordinates are explicitly excluded and identified on the
portion page; this prevents treating versification differences as
calculated textual differences.


Binder links follow the [documented direct-file format](https://mybinder.readthedocs.io/en/latest/sample_repos.html#jupyterlab-binder)
with the URL-encoded repository-relative notebook path and `HEAD` as the
default-branch reference. JupyterLab and Notebook are explicit environment
dependencies. GitHub and NBviewer remain available on each portion page if a
hosted Binder session cannot start.


## Hebrew reader

The 54 JSON files in `assets/data/hebrew/` are generated from BHSA 2021 and
the BHSaddons parasha numbers. To regenerate from the installed Text-Fabric
data, run:

```powershell
python scripts/export_hebrew_readings.py
python scripts/validate_readings.py
```

The reader preserves the pointed written Hebrew forms and inter-word trailers,
adds the BHSA English lexical gloss, and marks the final slot of every
annotated phrase, clause and sentence, including units extending across verse
boundaries. Data attribution: [BHSA DOI 10.17026/dans-z6y-skyh](https://doi.org/10.17026/dans-z6y-skyh),
[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).

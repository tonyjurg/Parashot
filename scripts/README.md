# Building the site

The 54 records in `_data/parashot.yml` contain the portion names, ranges,
reading links, summaries, query tables, notebook links, available analyses and
saved statistics. Each numbered folder's README contains its clean permalink
and redirects from the former paths. Keep the original folders for assets and
notebooks.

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
and SP/MT comparisons. The older portions without a standalone hapax sheet use
the saved notebook result in the YAML. Top-term counts and the word count also
come from the captured statistics outputs. The notebooks are retained for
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

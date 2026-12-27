# JournalPilot 2.2.0 · 刊向

[中文说明](README.md) · [MIT license for the application](LICENSE) · [Model notices](data/minilm/NOTICE)

JournalPilot finds candidate journals for English, Chinese and bilingual manuscripts on your own computer. It compares publication topics, displays available journal rankings and tracks your submission history. It does not submit papers. The user interface, input language and publication-language filters are independent.

[Windows x64](https://github.com/zhangzhengcheng94-pixel/JournalPilot/releases/download/v2.2.0/JournalPilot-2.2.0-Windows-x64.zip) · [macOS Apple Silicon](https://github.com/zhangzhengcheng94-pixel/JournalPilot/releases/download/v2.2.0/JournalPilot-2.2.0-macOS-arm64.zip) · [Source with model](https://github.com/zhangzhengcheng94-pixel/JournalPilot/releases/download/v2.2.0/JournalPilot-2.2.0-source.zip) · [SHA-256](https://github.com/zhangzhengcheng94-pixel/JournalPilot/releases/download/v2.2.0/SHA256SUMS.txt)

**New in 2.2** · Look up related papers, verify DOIs, import references and compare two to four journals directly. The local title index covers **95,624 titles from 16,917 journals**. Known-venue recovery in the top ten grew from 69 to 89 out of 520 held-out titles across 26 fields. [Product comparison, field results and reproducible benchmarks](docs/COMPARISON.md)

The release includes model weights and source profiles. For CAS and JCR data, import an authorized table or opt in to a network update. Topic fit cannot predict individual acceptance.

![Bilingual workspace with a fictional urban transport example](docs/preview.png)

## Quick start

On Windows 10 or 11 x64, extract the entire archive to a short local path and run **JournalPilot.exe**. Keep the console open. Your default browser displays the local interface. Type R and press Enter to reopen it or press Enter on an empty line to stop the service. This build is unsigned. Keyword search works without the [Microsoft VC++ x64 runtime](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist). For semantic search, check Manage data, install the runtime if missing, then restart. See [Windows setup](windows/START.txt).

On Apple Silicon, open **刊向双语版.app**. The self-contained application includes Python, a quantized multilingual encoder, local metadata and a WebKit interface. The app is ad hoc signed locally and has not been notarized by Apple. A recipient may need to build it from source.

1. Start with a fictional example on public transport or select one of 29 paired examples across 26 fields. Choose **双语** for parallel labels, **中** for Chinese or **EN** for English. An example can also be loaded in a different language from the interface.
2. Paste a title, abstract and optional keywords. You can also import DOCX, text-based PDF, Markdown or TXT. Check the extracted sections. Use OCR first for scans. The app examines up to four PDF pages or 400 opening DOCX paragraphs. The upload limit is 25 MB.
3. Click **Find journals** or press Command+Enter or Ctrl+Enter. The **Why these results** panel displays research topics and four design signals. Review or change the article type and signals when automatic detection misses context. Research articles, reviews, qualitative or humanities work and theoretical work use different signals.
4. Use **Subjects** to browse selected fields, subfields and topics. Search by Chinese or English name, then view linked journals or filter the current match. **Journals** also has title, alias, ISSN, subject and publisher search.
5. Filters start with all indexes. Narrow to SCIE, SSCI, ESCI or AHCI if available. Specify a JCR category when disciplinary choices matter. Ranking data and fees can be missing. A price ceiling excludes unknown prices.
6. Click **Similar titles** or **Why this journal** to check shared topics, years and DOIs. Copy the rationale without the manuscript abstract. Compare two to four journals directly or save them for later. Sorting by price or impact factor preserves the shortlist. Export up to 100 results to CSV or HTML with supporting titles and DOIs.
7. **Add references** accepts UTF-8 RIS, BibTeX or up to 500 lines of journal names, ISSNs or DOIs. Only locally indexed DOIs can be resolved. Confirm the entries before applying. A cited candidate gets a 3–5 point ranking adjustment. Fit and quartiles stay unchanged. A new list replaces the old one. Clear the form between manuscripts.
8. Use **Log submission** to track a submission. Edit the same record as it progresses. The save icon stores manuscript text locally. The original file is not kept.

## Scope and limitations

The snapshot dated 2026-12-25 contains 31,422 source profiles. Of these, 6,843 have a recorded Chinese title or alias. Aliases can include abbreviations, romanizations and historical names. Confirm identity by ISSN.

The [OpenAlex taxonomy](https://openalex.org/aboutness/viewer) used here has 4 domains, 26 fields, 252 subfields and 4,516 topics. It is one classification system. Academic majors, CAS categories and JCR categories have separate definitions. The project supplies Chinese field and subfield labels. Chinese topic names are machine-assisted translations with some manual corrections. Use the original English label when uncertain.

There are 4,405 topics with direct journal associations. The remaining 111 have zero direct matches and offer semantic neighbors when the model is available. Bioengineering and Radiological and Ultrasound Technology lack direct child topics in this snapshot. The app marks them as using related tissue-engineering and imaging topics. Each source can be linked to multiple subjects.

Publication-language filters use OpenAlex article and review records by primary source from 2021-01-01 to 2026-12-25. The threshold is three records per language. There are 1,092 sources meeting it for Chinese and 23,263 for English, with overlap. Language detection, regional coverage and journal metadata are imperfect, particularly for Chinese-language and humanities publications. Historical records cannot establish current publication activity or submission policy.

## Interpreting results

- Topic fit combines [multilingual MiniLM](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2), English lexical normalization, Chinese character pairs, bilingual terminology, journal titles and topic concentration. Compare fit within a query. The score also uses journal name similarity and capped contributions from up to three related titles. A missing title sample carries no direct penalty.
- The overview shows the two most common tiers calculated separately over up to eight primary targets, or relevant candidates when primary targets are absent. These can come from different journals. Only journals receive official tiers. JCR category selection uses term overlap and source order to break ties.
- Scores under 48 are flagged for review. With zero to four confirmed signals, the reach cutoffs are the top 32%, 24.5%, 16%, 9.5% and 5.5% of the selected category. The app uses a quartile midpoint when rank is missing. CAS Top journals with fewer than three signals and tier 1 journals with fewer than two can also land in Reach. Backup candidates are at least 31 percentile points below the cutoff or meet the lower CAS and ranking criteria in [matcher.py](matcher.py). These planning rules have not been calibrated against acceptance.
- Feedback adjusts ordering within a topic by four points per vote. Desk rejection, revision and acceptance contribute −2, +1 and +2 respectively. The total change is capped at ±6 without changing the fit score. Feedback leaves model weights intact. Turn personalization off in the rationale panel.
- [Publisher statistics](data/decisions.json) cover 27 journals. First decisions can include desk rejections. After ten personal acceptance or rejection records at one journal, a personal proportion with a 95% Wilson interval appears. Neither source estimates the chance of acceptance for a particular paper.

## Updates, privacy and licensing

The app listens on a random loopback port and uses a session token. Keep the local URL private. Matching works offline. Manual updates and external links access the network. **Data** lists versions and local storage. A journal refresh sends its OpenAlex source ID and public query parameters to retrieve metadata and up to 100 recent English or Chinese records. Language counts, aliases, topic labels and model files ship with software releases.

CAS and JCR data are excluded from both distributions. **Update rankings** queries a [third-party mirror](https://github.com/hitfyd/ShowJCR), checks structure and minimum row counts and rebuilds the ISSN index before replacing local snapshots. A previous snapshot can be restored. You can also import data you have permission to use. Check [CAS](https://www.fenqubiao.com/), [JCR](https://jcr.clarivate.com/) and the [Master Journal List](https://mjl.clarivate.com/) before applying official requirements. These rankings are outside the MIT license. Keep private copies and reports containing proprietary metrics out of public repositories.

Download the bilingual template under **Data**. Use CSV or the first XLSX worksheet, with bilingual, Chinese or English headings. Each row requires one valid ISSN and a four-digit year. New journals need a title. Use 1–4 for CAS, semicolon-separated category and Q1–Q4 pairs for JCR, Yes or No for flags, USD for APC, and 0–100 for acceptance. A source is required for acceptance rates and decision times. An imported row replaces previous edits for the same journal. Empty fields fall back to the base data.

Plain-text local records reside under `~/Library/Application Support/JournalPilot` on macOS, `%LOCALAPPDATA%\JournalPilot` on Windows or the XDG data directory on Linux. Use `JOURNALPILOT_HOME` to isolate a test instance. Quit all editions before moving backups. Avoid editing in two versions simultaneously. The application does not automatically upload personal data.

OpenAlex metadata are [CC0](https://help.openalex.org/access/pricing/). The browsing sample includes 11,400 records from 114 journals. The 95,624-title local search index draws on an [OpenAlex mirror](https://huggingface.co/datasets/hilbium/openalex-works) and the earlier sample. The two collections overlap. Most titles are English. The multilingual model enables cross-language matching. Supplemental topic counts may use different time windows. The multilingual model and Tokenizers use Apache 2.0. See [Lucide notices](ui/LICENSE-lucide.txt) and the [model notice](data/minilm/NOTICE).

## Run and test

Use Python 3.12. Install dependencies once, then run offline. On Windows substitute `.venv\Scripts\python.exe` for `.venv/bin/python`.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python tools/download_model.py
.venv/bin/python main.py
```

Use the named `JournalPilot-2.2.0-source.zip` release asset for the full model. Automatic GitHub source archives omit the weights. The download helper verifies both files offline when present. For a Git clone it retrieves missing files from a pinned revision and checks their SHA-256 digests. Git ignores the large ONNX weight file. Use `python semantic.py` to rebuild vectors after changing topic descriptors. Run `python tools/build_vectors.py` after changing source names or the title index. Without the model or its optional dependencies, lexical retrieval remains available.

Run `python -m unittest discover -s tests -v` in the environment. All 44 tests passed on the development Mac. Run `python tests/benchmark.py --panel all --fields` for both public panels and bilingual examples without ranking data. A separate check using 109 SCIE journals with a local ranking snapshot found the original venue in the top ten for 176/436 titles with hybrid retrieval and 85/436 with keywords. This small group has unusually dense title coverage. See [reproduction instructions and limitations](docs/COMPARISON.md).

The Windows x64 binary was exercised under Wine on Apple Silicon. See [Windows packaging and testing](windows/README.md). The optional `python tests/browser_check.py` uses Playwright with Chromium and a temporary profile. The macOS build requires Xcode command line tools. Windows, Linux and Intel Macs have not been tested on hardware.

```bash
python3 -m venv .build
.build/bin/python -m pip install -r requirements-build.txt
.build/bin/python tools/download_model.py
PYTHON="$PWD/.build/bin/python" bash mac/build.sh
dist/刊向双语版.app/Contents/MacOS/JournalPilot --smoke-test
```

# Improvement of "Small cities face greater impact from automation" (Frank, Sun, Cebrian, Youn and Rahwan)

Journal of the Royal Society Interface 15 (2018), https://doi.org/10.1098/rsif.2017.0946 (also arXiv 1705.05875).

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written by the
census project from the paper, that computes the expected job impact of automation in each of 380 US metropolitan areas from public files and
fits the slope of Figure 1B (impact on log10 of city size), with tests on made-up files and planted errors. Everything is in `improved/`. It
holds none of the authors' materials and no input data. `improved/out/cities.tsv` holds our own score for each area, computed from the public
files below.

## Where to get the original materials

- **The paper**: https://doi.org/10.1098/rsif.2017.0946 (preprint: https://arxiv.org/abs/1705.05875). The authors published no code.
- **The authors' posted city results** (optional, used only for a side check reported as summary numbers): the data file of a public web map,
  https://nuitrcs.github.io/kellogg_insight_city_automation/scripts/data/data.js.
- **BLS Occupational Employment Statistics, May 2014, area files** (public): https://www.bls.gov/oes/special.requests/oesm14ma.zip. The BLS
  site refuses scripts, so download it in a browser.
- **Frey and Osborne, "The Future of Employment"**, working paper of September 2013 (public; its appendix table of probabilities is read at
  run time): https://www.oxfordmartin.ox.ac.uk/downloads/academic/The_Future_of_Employment.pdf.

Checksums of the copies used are in `improved/inputs/SOURCES.tsv`.

## Running

Python 3.11 with pandas, numpy, openpyxl and PyMuPDF. From `improved/`, with the files placed as `inputs/bls/oesm14ma.zip`,
`inputs/frey_osborne/frey_osborne_2013.pdf` and, optionally, `inputs/posted/data.js`:

    python3 test/test_chain.py      # tests on made-up files shaped like the BLS files
    python3 test/planted.py         # six planted errors, each must be caught
    python3 code/run_all.py inputs  # writes out/ (about 15 seconds)

**30 December 2026.** The mark "form chosen after the miss" was dropped: under the census project's match rule since 29 December 2026 (within 10 percent of the printed number, same direction) the form fixed before the run matches on its own, and the level, 5 of 6, rests on it. The form found afterwards stays on record as a diagnostic. See the note of 30 December 2026 in the report.

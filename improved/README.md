# Small cities face greater impact from automation: the city slope rebuilt from raw BLS data

This repository rebuilds the main result of Frank, Sun, Cebrian, Youn and Rahwan, "Small cities face greater impact from automation" (Journal of the Royal Society Interface, 2018, https://doi.org/10.1098/rsif.2017.0946). The result is the slope of a city's expected job impact from automation on log10 of city size: -3.215 in Figure 1B, about 3.2 percentage points less impact for each tenfold increase in size, over 380 US metropolitan areas.

The code computes the expected job impact of each area from the raw Bureau of Labor Statistics file of employment by occupation (May 2014) and the probabilities of computerisation of Frey and Osborne (2013), then fits the line. The full account is in [IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md).

## Result

- Form frozen before any run (city size = all-occupations employment of the area): slope -3.471 (standard error 0.279). A miss.
- Form found after the miss (city size = employment of the occupations that carry a probability, the denominator of the paper's employment shares): slope -3.224, Pearson correlation -0.531, R2 0.282. All three printed numbers are met.
- Our city scores agree with the authors' posted city scores: correlation 0.9999, mean absolute gap 0.04 percentage points.

## How to get the data

The repository holds no data. Put these files in one folder (here called `inputs/`):

| Path under inputs/ | Source |
|---|---|
| `bls/oesm14ma.zip` | BLS Occupational Employment Statistics, May 2014, metropolitan and nonmetropolitan area files, https://www.bls.gov/oes/special.requests/oesm14ma.zip (the site refuses scripts: download it in a browser). sha256 600f7064b993c72d73a39952179902dfe7440dc6354d62f29adcad2960565da7 |
| `frey_osborne/frey_osborne_2013.pdf` | Frey and Osborne, "The Future of Employment", working paper of September 2013, https://www.oxfordmartin.ox.ac.uk/downloads/academic/The_Future_of_Employment.pdf. sha256 1d0ef561ebef9ececda63403a40860aa172be953fe2b050d27de8987c9e852fc |
| `posted/data.js` (optional) | The authors' posted city results, https://nuitrcs.github.io/kellogg_insight_city_automation/scripts/data/data.js. Used only for a side check. sha256 7956ec90f2a241fbdff4c4d04e3e49556ea0dab4414d0ef57d53026075b5edfe |

## How to run

Python 3.11 with pandas, numpy, openpyxl and PyMuPDF. From the folder `improved/`:

```
python3 test/test_chain.py      # tests on made-up files shaped like the BLS files
python3 test/planted.py         # six planted errors, each must be caught
python3 code/run_all.py inputs  # writes out/ (about 15 seconds)
```

Outputs: `out/results.tsv` (slope, its standard error, correlation, R2, number of cities), `out/cities.tsv` (our score for each area), `out/variants.tsv` (variants named before the run), `out/diagnostics.tsv` (forms found after the miss), `out/checks.txt`, `out/choices.tsv`.

# Improvement report: Small cities face greater impact from automation

| | |
|---|---|
| Study | Small cities face greater impact from automation |
| Authors | Morgan R. Frank, Lijun Sun, Manuel Cebrian, Hyejin Youn and Iyad Rahwan, 2018 |
| Version used | Journal of the Royal Society Interface 15 (2018), https://doi.org/10.1098/rsif.2017.0946; read as arXiv 1705.05875 version 2, which prints the same slope |
| Census score before | 3 of 6: the authors posted their results by city, with no code |
| Census score after | 5 of 6: the form fixed before the run gives a slope of -3.47 against the printed -3.2, within 10 percent, the match rule since 29 December 2026 (note of 30 December 2026 below); a form chosen afterwards gives -3.224; marks "public raw employment and published probabilities by occupation" and "not blind about the slope" |
| Date | 29 December 2026 |
| Done by | Claude Opus, under the census project's improvement protocol |
| Cost | 5.04 dollars at API list prices: 2.55 for the searches, the code and its checks and 2.49 for the second check and this repository |

## 1. Summary
The authors posted the expected job impact of each of 380 cities but no code. The paper calls city size the city's job count or total employment, without saying which BLS rows it counts. This repository computes every city's score again from the raw BLS employment file and the Frey and Osborne probabilities, and fits the paper's line. Our city scores agree with the posted ones almost exactly; the slope matches the printed -3.2 only when city size is the employment of the occupations scored, a form found after the first form missed.

## 2. What the authors published
The paper and a public web map of the results (repository nuitrcs/kellogg_insight_city_automation on GitHub), whose data file gives, for each of the 380 cities, its name, location, an employment count and the two impact scores. No code. Searched on 29 December 2026: the GitHub listing of that repository (map files and the data file only) and three GitHub searches by title words and author names (nothing found).

## 3. What was improved
`code/` reads the BLS file of May 2014 straight from its zip, picks the 380 areas (369 areas that are not divisions, with the 8 in Puerto Rico, and the 11 large areas that BLS splits into divisions, taken whole from BLS's own file for them), weights each occupation's Frey and Osborne probability by its employment share, and fits expected job impact (percent) on log10 of city size by least squares. Every open choice is a switch in `code/settings.json`.

`test/` holds tests on made-up files with the same columns and marks as the BLS files, and six planted errors (no employment weight, natural log in place of log10, one division dropped from a large area, unmatched occupations counted as zero risk, a crosswalk on the first five characters of the code, the cells of the divisions counted again inside their large area). Each planted error is caught. The last two were added by the second check, after both had passed the first set of tests.

## 4. How it was checked
- Main number, form fixed before the run (city size = all-occupations employment): slope -3.471 (standard error 0.279) against -3.215 in Figure 1B and -3.2 in the text. Outside the 4 percent band: a miss.
- Side numbers of the same form: correlation -0.540 against -0.53 and R2 0.291 against 0.28 (both inside the band, neither rounds to the printed digits: misses); 380 cities (passed); every city between 50.8 and 73.1 percent (passed).
- Variants named before the run: a looser crosswalk (slope -3.421), suppressed cells filled from group totals (-3.049), city size as the sum of shown occupations (-3.246, inside the band and rounding to -3.2), large areas built from their divisions (-3.461), Puerto Rico left out (-3.347, 372 cities).
- Found after the miss: the posted employment count lies within 2 percent of the employment of the occupations that carry a probability, the denominator of the paper's employment shares. With that as city size the slope is -3.224 (standard error 0.265), correlation -0.531 and R2 0.282: all three printed numbers met. With the large areas also built from their divisions the slope is -3.215.
- Side check against the posted city scores (summary only): 380 of 380 names matched; correlation 0.9999; mean absolute gap 0.04 percentage points; largest gap 0.68 points, in a large split area. The 11 large areas add up to the sum of their divisions within BLS rounding.
- On the real file, no area shows more detailed employment than its all-occupations total beyond BLS rounding.
- What was seen before the run: the paper prints the slope, and the census score had fitted a line to the posted city file, so the build was not blind about the slope. While learning the format of the posted file, the values of three cities were seen; nothing else was read from it before the first run.
- A line fitted to the posted file itself (its impact on log10 of its employment count) gives the printed slope of -3.215. This supports the reading that the authors measured city size as the employment of the occupations scored.
- The whole run was repeated from a clean copy and gave identical files. A second agent, who had not built it, computed the 380 city scores and both slopes from the same inputs with code of its own before reading ours: identical city scores, slope -3.471 for the frozen form and -3.224 for the form found after the miss. It added two tests (above) and the comparison of the after-miss form with the printed numbers in `out/checks.txt`; no number moved.

## 5. What it does not do
It does not rebuild the inset of Figure 1B (the OECD probabilities), the specialization measures, or the regressions of Figure 3. It does not compute the Frey and Osborne probabilities; they are taken from their published table. The city-size measure that gives the printed numbers was chosen after the frozen one missed. It is the denominator of the paper's own employment shares, and the posted employment counts lie close to it, but the paper does not state it in so many words.

## 6. Choices the paper does not state
- City size: the paper labels the axis "City Job Count" and elsewhere calls it the city's total employment. Frozen: the all-occupations row of each area. After the miss: the employment of the occupations scored.
- Crosswalk: the paper describes none. Frozen: same SOC code in both files; about 90 percent of shown employment matches.
- Suppressed cells (marked "**" by BLS): left out.
- The 11 large areas: BLS's estimates for the whole area; the sum of divisions is a variant.
- Puerto Rico: kept, since 380 is reached only with its 8 areas and the posted file lists them.
Details: `out/choices.tsv` and `code/settings.json`.

## 7. How to get the data
BLS Occupational Employment Statistics, May 2014, area files (public; the BLS site refuses scripts, so a browser download is needed). Frey and Osborne's working paper of 2013 (public PDF; its appendix table is read at run time). The authors' posted city file (public, optional, side check only). Addresses and checksums are in the README. The repository holds no data.

## 8. How to run it
Python 3.11 with pandas, numpy, openpyxl and PyMuPDF. From the folder `improved/`, with the inputs placed as the README says: `python3 test/test_chain.py`, `python3 test/planted.py`, then `python3 code/run_all.py inputs`.

## 9. Files
All in `improved/`: `code/` (chain.py, run_all.py, settings.json), `test/` (tests on made-up files, planted errors, the comparison with the printed numbers), `out/` (results, city scores, variants, diagnostics, checks, choices), `log/frozen.txt` (the note written before the first run, with dated additions), `inputs/SOURCES.tsv` (addresses and checksums of the inputs, which are not included), `README.md`.

## Note of 30 December 2026: the mark "form chosen after the miss" dropped

On 30 December 2026 the project lead dropped the mark "form chosen after the miss" for this study. Under the census project's match rule in force since 29 December 2026 (within 10 percent of the printed number, same direction; rules stated earlier in this file are those of their date) the form fixed before the run matches on its own: the slope is -3.47 against the printed -3.2, 8.4 percent steeper, and the correlation (-0.540 against -0.531) and the share explained (0.291 against 0.282) are also within 10 percent. The level rests on that form. The form with city size as the employment of the occupations that carry a probability (-3.224, every printed main number), chosen after the earlier miss, stays on record as a diagnostic. The level, 5 of 6, does not change.

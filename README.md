# Did Switzerland's 2022 electricity savings last?

Individual semester project, Advanced Data Analytics, HEC Lausanne, autumn 2026. Author: Jay Madussi.

In August 2022 the Swiss government asked households and companies to save electricity. This project estimates, for each winter from 2022–23 to 2025–26, how far Swiss end-user electricity consumption fell below what weather, the calendar and pre-crisis habits predict. Models trained on 2015–2021 only (linear regression, an LSTM and a Gaussian process) give the counterfactual, and placebo tests on pre-crisis winters show how large a "saving" looks when there was none.

- **Paper:** [`paper/paper.pdf`](paper/paper.pdf)
- **Video presentation (about 15 minutes):** [watch the recording (UNIL OneDrive)](https://unils-my.sharepoint.com/:v:/r/personal/jay_madussi_unil_ch/_layouts/15/stream.aspx?id=%2Fpersonal%2Fjay_madussi_unil_ch%2FDocuments%2FEnregistrements%2FADA2026_Madussi_presentation.mp4&nav=eyJyZWZlcnJhbEluZm8iOnsicmVmZXJyYWxBcHAiOiJTdHJlYW1XZWJBcHAiLCJyZWZlcnJhbFZpZXciOiJTaGFyZURpYWxvZy1MaW5rIiwicmVmZXJyYWxBcHBQbGF0Zm9ybSI6IldlYiIsInJlZmVycmFsTW9kZSI6InZpZXcifX0%3D&share=cQr17ZrgxdglQo4rd1fiYdZYEgUD9UEp_P966sOAsup3kqcmVw)
  The link was created on 26 December 2026 and stays valid for 120 days, until about 25 April 2027. After that date, please contact the author for a new link.
- **Slides shown in the video:** [`paper/slides.pdf`](paper/slides.pdf)

## How to reproduce

The code runs in the course's Nuvolos workspace (Python 3.12) with no other resources. It also runs on a laptop with the same package versions.

1. Clone the repository and install the packages:
   ```
   git clone https://github.com/jaymadussi/swiss-electricity-savings.git
   cd swiss-electricity-savings
   pip install -r requirements.txt
   ```
2. Run the notebooks in `code/` in order, each with **Kernel > Restart Kernel and Run All Cells**:

   | Notebook | What it does | Main output | Time on Nuvolos |
   | --- | --- | --- | --- |
   | `01_get_data.ipynb` | Downloads raw data (optional, see below) and writes the extracts | `data/interim/` | under 10 s (about 5 min with downloads) |
   | `02_clean.ipynb` | Cleans and builds the daily table | `data/processed/daily.csv` | under 10 s |
   | `03_pca_features.ipynb` | Temperature index (PCA) and features | `data/processed/features.csv` | under 10 s |
   | `04_linear_models.ipynb` | Baseline M0, linear models M1 and M2 | `results/` | about 1.5 min |
   | `05_lstm.ipynb` | LSTM (M3) | `results/` | about 11 min |
   | `06_gaussian_process.ipynb` | Gaussian process (M4) | `results/` | about 30 s |
   | `07_counterfactual_checks.ipynb` | Savings per winter, placebo tests, robustness | `results/` | under 10 s |
   | `08_figures_tables.ipynb` | Every figure and table in the paper | `figures/`, `results/tables/` | under 10 s |

   Total running time: about 14 minutes on Nuvolos (1 vCPU, 4 GB). Random seeds are fixed in `code/helpers.py`. Nuvolos is the reference platform: repeated runs there give identical results. On another computer, every result is the same except the LSTM, whose savings can move by about 0.2 points (decision 30 in `DECISIONS.md`).

3. The figures in `figures/` and the numbers in `results/` are the ones in the paper.

## Data

| Source | Content | Terms |
| --- | --- | --- |
| [Swissgrid, Energy Statistic Switzerland](https://www.swissgrid.ch/en/home/operation/grid-data/balance.html), 2015–2026 | 15-minute "Summe endverbrauchte Energie Regelblock Schweiz" (energy drawn by end users at all grid levels) | Published by Swissgrid for the public; liability excluded. Source: Swissgrid AG |
| [MeteoSwiss open data, SwissMetNet](https://data.geo.admin.ch/browser/index.html#/collections/ch.meteoschweiz.ogd-smn) | Daily mean temperature and sunshine duration, stations Basel, Bern, Geneva, Lugano, Zurich-Fluntern | Open data; source: MeteoSwiss |
| `holidays` Python package | Public holidays of the 26 Swiss cantons | Library |

**What is committed and why.** The raw Swissgrid files weigh about 400 MB, and both sources revise their data. The repository therefore holds two small extracts in `data/interim/` with exactly the series the project uses, and `data/raw_manifest.csv` records the size and SHA-256 checksum of every raw file that produced them. Notebooks 02 to 08 read only these extracts. To rebuild them from fresh downloads, set `REFRESH = True` in `01_get_data.ipynb`. The numbers may then differ slightly from the paper because of revisions at the source.

## Repository layout

```
DECISIONS.md   every modelling decision, the alternatives considered and the reason
code/          helpers.py (shared code) and the notebooks, one per stage
data/interim/  committed extracts of the raw data
data/processed/ daily table and features
results/       predictions, metrics and tables
figures/       every figure in the paper (PDF and PNG)
paper/         paper.pdf, its LaTeX source (paper.tex, references.bib) and slides.pdf
```

## Tools and attribution

Generative AI was used for code drafting and editing; every use is listed in [`AI_LOG.md`](AI_LOG.md) and in the paper's appendix. Material from the course is identified where it is used. Code licence: MIT (see `LICENSE`). The data keep their own terms above.

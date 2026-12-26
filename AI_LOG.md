# Declaration of tools

Running log of every AI tool used and what it was used for (Requirement 5). It becomes the paper's appendix. Add a line whenever a tool is used; the author remains responsible for everything submitted.

| Date | Tool | What it was used for | Where |
| --- | --- | --- | --- |
| 2026-11 | Claude (Anthropic) | Drafted the first data-loading notebook for the proposal meeting | `code/01_get_data.ipynb` (origin) |
| 2026-12-11 | Claude (Anthropic) | Reviewed the proposal against the course requirements; drafted the project outline, decision log and validation design, which the author reviewed and adapted | Paper sections 3–4 (design) |
| 2026-12-20 | Claude (Anthropic) | Drafted the repository skeleton: `helpers.py`, notebook structure, `01_get_data.ipynb`, README, `.gitignore`, `requirements.txt` | `code/`, repository root |
| 2026-12-20 | Claude (Anthropic) | Drafted and ran `02_clean.ipynb` and the helper functions it uses; found the 2025 change in the Swissgrid timestamp convention. Results reviewed by the author | `code/02_clean.ipynb`, `code/helpers.py` |
| 2026-12-20 | Claude (Anthropic) | Drafted and ran `03_pca_features.ipynb` (station PCA, feature table). Results reviewed by the author | `code/03_pca_features.ipynb` |
| 2026-12-20 | Claude (Anthropic) | Drafted and ran `04_linear_models.ipynb` (baseline, ridge regressions, year-fold cross-validation, residual checks) and refined the calendar features in 02 after the residual check. Results reviewed by the author | `code/04_linear_models.ipynb`, `code/02_clean.ipynb`, `code/helpers.py` |
| 2026-12-20 | Claude (Anthropic) | Drafted and ran `05_lstm.ipynb` (LSTM with year-fold cross-validation, seeds, final models). Results reviewed by the author | `code/05_lstm.ipynb` |
| 2026-12-20 | Claude (Anthropic) | Drafted and ran `06_gaussian_process.ipynb` (GP over time on M2 errors, calibration, winter bands). Results reviewed by the author | `code/06_gaussian_process.ipynb` |
| 2026-12-21 | Claude (Anthropic) | Drafted and ran `07_counterfactual_checks.ipynb` (savings per winter, placebo, forward, night-time, solar fingerprint, sensitivity). Results reviewed by the author | `code/07_counterfactual_checks.ipynb` |
| 2026-12-21 | Claude (Anthropic) | Drafted and ran `08_figures_tables.ipynb` (figures F1-F7, LaTeX tables T1-T4) and the plotting style in `helpers.py`; corrected one statement in notebook 06 after figure F4. Results reviewed by the author | `code/08_figures_tables.ipynb`, `figures/`, `results/tables/` |
| 2026-12-21 | Claude (Anthropic) | Teacher-style review of notebooks 02-08: rewrote every explanation cell in full sentences with proper notation, added figure captions, the ElCom tariff source and the six-placebo-winter caveat, and wrote `DECISIONS.md`. Results unchanged. Reviewed by the author | `DECISIONS.md`, `code/02_clean.ipynb` to `code/08_figures_tables.ipynb` |
| 2026-12-21 | Claude (Anthropic) | Compared the reference run on Nuvolos with the earlier run, updated the LSTM numbers in notebook 05 and `DECISIONS.md` (decision 30), filled the running times in the README and rewrote the text of notebook 01 in the same style as 02-08. Reviewed by the author | `code/01_get_data.ipynb`, `code/05_lstm.ipynb`, `DECISIONS.md`, `README.md` |
| 2026-12-21 | Claude (Anthropic) | Drafted the paper (`paper/paper.tex`, `paper/references.bib`) from the outline approved by the author, after checking every reference online. Improved the LaTeX table formatting in `helpers.latex_table` and notebook 08 (numbers unchanged). Reviewed by the author | `paper/`, `code/helpers.py`, `code/08_figures_tables.ipynb`, `results/tables/` |
| 2026-12-26 | Claude (Anthropic) | Helped prepare the slides and the script of the video presentation, which the author recorded himself. Updated the README with the video link and the slides. Reviewed by the author | `paper/slides.pdf`, `README.md` |

"""Shared code for the project: paths, constants, readers and plot style.

Every function used in more than one notebook lives here (Requirement 4.9).
Drafted with Claude (Anthropic); reviewed and adapted by the author.
See the paper's appendix and AI_LOG.md.
"""

from __future__ import annotations

import hashlib
import re
import random
from pathlib import Path

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Paths: always relative to the repository, so the code runs on any computer.
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW_SG = DATA / "raw" / "swissgrid"
RAW_MS = DATA / "raw" / "meteoswiss"
INTERIM = DATA / "interim"
PROCESSED = DATA / "processed"
RESULTS = ROOT / "results"
FIGURES = ROOT / "figures"

# ---------------------------------------------------------------------------
# Project constants (one place, so every notebook uses the same values).
# ---------------------------------------------------------------------------
SEED = 2026

START = "2015-01-01"
TRAIN_END = "2021-12-31"        # nothing after this date is used to fit or tune
PRE_CAMPAIGN_END = "2022-08-31"  # out-of-sample window before the campaign
CAMPAIGN_START = "2022-08-31"    # federal saving campaign launched
MAIN_END = "2026-03-31"          # end of winter 2025-26; later data is provisional

# MeteoSwiss SwissMetNet stations: Basel, Bern, Geneva, Lugano, Zurich
STATIONS = ["BAS", "BER", "GVE", "LUG", "SMA"]
WEATHER_COLUMNS = {"tre200d0": "temp_c", "sre000d0": "sunshine_min"}

# Swissgrid yearly files ("Energy Statistic Switzerland"), links copied from
# https://www.swissgrid.ch/en/home/operation/grid-data/balance.html on 2026-12-20.
# Swissgrid may change a link when it updates a file: see 01_get_data.ipynb.
SWISSGRID_URLS = {
    2015: "https://www.swissgrid.ch/dam/jcr:7a201a6b-02cb-456e-ac9b-7dcdd033f592/EnergieUebersichtCH-2015.xls",
    2016: "https://www.swissgrid.ch/dam/jcr:7d2a26a1-26a4-41de-8920-be0d8b8b7c4f/EnergieUebersichtCH-2016.xls",
    2017: "https://www.swissgrid.ch/dam/jcr:9bcd738b-9444-4476-b295-8e29faaac462/EnergieUebersichtCH-2017.xls",
    2018: "https://www.swissgrid.ch/dam/jcr:1f3dadea-e71d-44f8-b845-abc335199c29/EnergieUebersichtCH-2018.xls",
    2019: "https://www.swissgrid.ch/dam/jcr:d8e15a7e-6575-46c3-b46d-f2ddd4a6b890/EnergieUebersichtCH-2019.xls",
    2020: "https://www.swissgrid.ch/dam/jcr:a6deeecb-74e8-4d67-a8ad-8c53c9dfbdd3/EnergieUebersichtCH-2020.xlsx",
    2021: "https://www.swissgrid.ch/dam/jcr:26fa6b22-5e81-44eb-abbd-4280c59c3697/EnergieUebersichtCH-2021.xlsx",
    2022: "https://www.swissgrid.ch/dam/jcr:e3af783a-6c00-40d9-bb3e-a630fb492dfb/EnergieUebersichtCH-2022.xlsx",
    2023: "https://www.swissgrid.ch/dam/jcr:32576046-3686-4a62-bc32-9b55a89a2142/EnergieUebersichtCH-2023.xlsx",
    2024: "https://www.swissgrid.ch/dam/jcr:4d4ca899-395d-4d3d-9958-5ace16ecbfbf/EnergieUebersichtCH-2024.xlsx",
    2025: "https://www.swissgrid.ch/dam/jcr:bbbbadc6-3656-4dfe-b81e-bbb9ad01be79/EnergieUebersichtCH-2025.xlsx",
    2026: "https://www.swissgrid.ch/dam/jcr:805e525c-44fe-4701-a227-6144193257ac/EnergieUebersichtCH-2026.xlsx",
}
SG_SHEET = "Zeitreihen0h15"                  # the 15-minute sheet
SG_COLUMN_START = "Summe endverbrauchte Energie"  # end-user consumption column

SWISSGRID_EXTRACT = INTERIM / "swissgrid_enduse_15min.csv.gz"
WEATHER_EXTRACT = INTERIM / "meteoswiss_daily_by_station.csv"
DAILY = PROCESSED / "daily.csv"

# Swissgrid timestamp convention, found in notebook 02: files up to 2024 stamp the END
# of each quarter-hour (first row 00:15, last row 00:00 of the next year); files from
# 2025 stamp its START (first row 00:00, last row 23:45).
SG_FIRST_START_STAMPED_YEAR = 2025

# First COVID-19 lockdown: "extraordinary situation" declared by the Federal Council on
# 16 March 2020; shops, restaurants and schools reopened on 11 May 2020.
COVID_LOCKDOWN = ("2020-03-16", "2020-05-10")

# Cantons used for the holiday share (the 26 cantons; "Stadt Zurich" is not a canton)
CANTONS = ["AG", "AI", "AR", "BE", "BL", "BS", "FR", "GE", "GL", "GR", "JU", "LU", "NE",
           "NW", "OW", "SG", "SH", "SO", "SZ", "TG", "TI", "UR", "VD", "VS", "ZG", "ZH"]


# ---------------------------------------------------------------------------
# Reproducibility
# ---------------------------------------------------------------------------
def set_seed(seed: int = SEED) -> None:
    """Fix the random seeds of Python, NumPy and, if the notebook already imported it, TensorFlow."""
    import sys
    random.seed(seed)
    np.random.seed(seed)
    if "tensorflow" in sys.modules:  # only the LSTM notebook imports TensorFlow
        sys.modules["tensorflow"].random.set_seed(seed)


def sha256(path: Path) -> str:
    """Checksum of a file, to record exactly which data version was used."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


# ---------------------------------------------------------------------------
# Readers
# ---------------------------------------------------------------------------
def parse_timestamps(col: pd.Series) -> pd.Series:
    """Swissgrid timestamps: real Excel dates in some years, 'dd.mm.yyyy hh:mm' text in others."""
    if pd.api.types.is_datetime64_any_dtype(col):
        return col
    ts = pd.to_datetime(col, format="%d.%m.%Y %H:%M", errors="coerce")
    if ts.isna().mean() > 0.5:
        ts = pd.to_datetime(col, dayfirst=True, errors="coerce", format="mixed")
    return ts


def read_swissgrid_file(path: Path) -> pd.DataFrame:
    """Read one yearly Swissgrid file and return its 15-minute end-user consumption.

    Returns columns: timestamp (end of the quarter-hour, local time as published), kwh, source_file.
    Rows keep the file's order, so the repeated hour at the autumn clock change stays visible.
    """
    sheet = pd.read_excel(path, sheet_name=SG_SHEET, header=0)
    matches = [c for c in sheet.columns if str(c).startswith(SG_COLUMN_START)]
    if len(matches) != 1:
        raise ValueError(f"{path.name}: expected one end-use column, found {matches}")
    out = pd.DataFrame({
        "timestamp": parse_timestamps(sheet.iloc[:, 0]),
        "kwh": pd.to_numeric(sheet[matches[0]], errors="coerce"),
    })
    out = out.dropna(subset=["timestamp", "kwh"])  # drops the units row ('kWh') under the header
    out["source_file"] = path.name
    return out.reset_index(drop=True)


def read_meteoswiss_file(path: Path) -> pd.DataFrame:
    """Read one MeteoSwiss daily file (';'-separated; the encoding varies)."""
    for enc in ("utf-8", "latin-1"):
        try:
            df = pd.read_csv(path, sep=";", encoding=enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise ValueError(f"Cannot read {path}")
    df["date"] = pd.to_datetime(df["reference_timestamp"], dayfirst=True).dt.normalize()
    df["source_file"] = path.name
    return df


def interval_start(sg: pd.DataFrame) -> pd.Series:
    """Start time of each Swissgrid quarter-hour, whatever convention its source file uses."""
    year = sg["source_file"].str.extract(r"(\d{4})")[0].astype(int)
    shift = np.where(year >= SG_FIRST_START_STAMPED_YEAR, 0, 15)
    return sg["timestamp"] - pd.to_timedelta(shift, unit="min")


# ---------------------------------------------------------------------------
# Periods and winters (the same definitions in every notebook)
# ---------------------------------------------------------------------------
def period_of(dates: pd.Series | pd.DatetimeIndex) -> np.ndarray:
    """training (to 2021), pre_campaign (Jan-Aug 2022), post_campaign (to Mar 2026), provisional (after)."""
    d = pd.to_datetime(pd.Series(dates))
    return np.select(
        [d <= TRAIN_END, d <= PRE_CAMPAIGN_END, d <= MAIN_END],
        ["training", "pre_campaign", "post_campaign"],
        default="provisional",
    )


def winter_of(dates: pd.Series | pd.DatetimeIndex) -> pd.Series:
    """Winter label for October-March days, named by the year it starts ('2022-23'); NaN otherwise."""
    d = pd.to_datetime(pd.Series(dates)).reset_index(drop=True)
    start = d.dt.year - (d.dt.month <= 3).astype(int)
    label = start.astype(str) + "-" + (start + 1).astype(str).str[-2:]
    return label.where(d.dt.month.isin([10, 11, 12, 1, 2, 3]))


# ---------------------------------------------------------------------------
# Linear counterfactual models (notebooks 04, 06, 07)
# ---------------------------------------------------------------------------
FEATURES = PROCESSED / "features.csv"
WEEKDAY_COLS = ["dow_1", "dow_2", "dow_3", "dow_4", "dow_5", "dow_6"]
CALENDAR = {
    # first version: one holiday share for every day type
    "simple": WEEKDAY_COLS + ["holiday_share", "christmas_break", "covid_lockdown"],
    # after the residual check in notebook 04: holidays by day type, bridge days
    "refined": WEEKDAY_COLS + ["holiday_weekday", "holiday_saturday", "bridge_day",
                               "christmas_break", "covid_lockdown"],
}


def load_features() -> pd.DataFrame:
    return pd.read_csv(FEATURES, parse_dates=["date"], index_col="date")


def fourier(index: pd.DatetimeIndex, K: int) -> pd.DataFrame:
    """Seasonal terms sin/cos(2 pi k day_of_year / 365.25), k = 1..K."""
    doy = index.dayofyear.values
    cols = {}
    for k in range(1, K + 1):
        cols[f"sin{k}"] = np.sin(2 * np.pi * k * doy / 365.25)
        cols[f"cos{k}"] = np.cos(2 * np.pi * k * doy / 365.25)
    return pd.DataFrame(cols, index=index)


def design_matrix(f: pd.DataFrame, spec: dict) -> pd.DataFrame:
    """Inputs of the linear models, built from weather and calendar only.

    spec keys: tau_h, tau_c (hinge knots, deg C), K (seasonal harmonics), trend (bool),
    lags ('none' | 'prev3' | 'lag1-7'), north_south (bool), calendar ('simple' | 'refined').
    """
    X = pd.DataFrame(index=f.index)
    X["heat"] = np.maximum(0, spec["tau_h"] - f["temp"])   # heating degrees below the knot
    X["cool"] = np.maximum(0, f["temp"] - spec["tau_c"])   # cooling degrees above the knot
    X["sun"] = f["sun"]
    if spec.get("lags", "none") == "prev3":
        X["heat_prev3"] = np.maximum(0, spec["tau_h"] - f["temp_prev3"])
        X["cool_prev3"] = np.maximum(0, f["temp_prev3"] - spec["tau_c"])
    elif spec.get("lags", "none") == "lag1-7":
        for k in range(1, 8):
            X[f"heat_lag{k}"] = np.maximum(0, spec["tau_h"] - f[f"temp_lag{k}"])
    if spec.get("north_south", False):
        X["north_south"] = f["north_south"]
    X = X.join(fourier(f.index, spec["K"]))
    cols = CALENDAR[spec.get("calendar", "refined")]
    X[cols] = f[cols]
    if spec.get("trend", False):
        X["trend"] = f["trend"]
    return X


def ridge_model(alpha: float):
    """Standardise the inputs, then ridge regression (Lecture 4)."""
    from sklearn.linear_model import Ridge
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    return make_pipeline(StandardScaler(), Ridge(alpha=alpha))


def fit_predict_linear(f_train, f_pred, spec, target="consumption_gwh"):
    """Fit the linear model on f_train and predict f_pred; returns (predictions, fitted model)."""
    model = ridge_model(spec["alpha"]).fit(design_matrix(f_train, spec), f_train[target])
    return pd.Series(model.predict(design_matrix(f_pred, spec)), index=f_pred.index), model


def seasonal_baseline(f_train, f_pred, target="consumption_gwh"):
    """M0: mean of the training days with the same ISO week and weekday."""
    def key(d):  # one integer per (ISO week, weekday); week 53 is merged into week 52
        return d.index.isocalendar().week.clip(upper=52).values.astype(int) * 10 + d.index.dayofweek.values

    means = f_train[target].groupby(key(f_train)).mean()
    return pd.Series(means.reindex(key(f_pred)).values, index=f_pred.index)


def year_folds(index: pd.DatetimeIndex, years=range(2015, 2022)):
    """Cross-validation by calendar year: train on the other training years, test on one."""
    for y in years:
        test = index.year == y
        train = (~test) & (index.year >= min(years)) & (index.year <= max(years))
        yield y, train, test


def oof_predictions(f_train: pd.DataFrame, fit_predict, years=range(2015, 2022)) -> pd.Series:
    """Out-of-fold predictions: each training day predicted by a model that never saw its year.

    fit_predict(f_fit, f_pred) -> pd.Series of predictions for f_pred.
    """
    oof = pd.Series(np.nan, index=f_train.index)
    for _, fit, test in year_folds(f_train.index, years):
        oof[test] = fit_predict(f_train[fit], f_train[test]).values
    return oof


def metrics(actual: pd.Series, pred: pd.Series) -> dict:
    err = actual - pred
    winter = actual.index.month.isin([10, 11, 12, 1, 2, 3])
    return {
        "rmse_gwh": float(np.sqrt((err ** 2).mean())),
        "mape_pct": float((err.abs() / actual).mean() * 100),
        "bias_pct": float(err.sum() / pred.sum() * 100),
        "winter_total_error_pct": float(err[winter].sum() / pred[winter].sum() * 100),
    }


def acf(x: pd.Series, nlags: int = 14) -> pd.Series:
    """Sample autocorrelation of a series, lags 1 to nlags."""
    x = x - x.mean()
    denom = (x ** 2).sum()
    return pd.Series([(x.iloc[k:].values * x.iloc[:-k].values).sum() / denom for k in range(1, nlags + 1)],
                     index=range(1, nlags + 1))


# ---------------------------------------------------------------------------
# Figures: one style for every figure in the paper
# ---------------------------------------------------------------------------
# Colours: a validated categorical palette (blue, orange, aqua in that order), grey for
# "normal variation", near-black and grey inks for text. Identity is never colour alone:
# every series is also labelled or distinguished by marker or line style.
COLORS = {
    "blue": "#257de0", "orange": "#f47230", "aqua": "#00b894",
    "ink": "#191919", "ink_quiet": "#666666", "grid": "#e5e5e5", "band": "#d9d9d9",
}
FIG_WIDTH = 6.3  # inches: the text width of the SIAM article style


def set_plot_style() -> None:
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "figure.dpi": 110,
        "savefig.dpi": 300,
        "font.size": 9,
        "axes.titlesize": 10,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.labelsize": 9,
        "axes.labelcolor": COLORS["ink"],
        "axes.edgecolor": COLORS["ink_quiet"],
        "axes.linewidth": 0.6,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.color": COLORS["grid"],
        "grid.linewidth": 0.6,
        "xtick.color": COLORS["ink_quiet"],
        "ytick.color": COLORS["ink_quiet"],
        "xtick.labelcolor": COLORS["ink"],
        "ytick.labelcolor": COLORS["ink"],
        "text.color": COLORS["ink"],
        "legend.frameon": False,
        "legend.fontsize": 8,
        "lines.linewidth": 1.6,
        "pdf.fonttype": 42,
    })


def latex_table(df: pd.DataFrame, path: Path, caption: str, label: str, fmt="{:.2f}") -> Path:
    """Write a DataFrame as a plain LaTeX table (no extra package needed) for the paper.

    `fmt` is one format string for every number, or a dict {column: format} (columns not
    listed use "{:.2f}"). Year ranges such as 2015-2021 get an en dash, and the symbols
    %, ±, °C, _ and & are escaped for LaTeX.
    """
    def text(v):
        s = str(v)
        s = re.sub(r"(?<=\d)-(?=\d)", "--", s)
        for a, b in [("%", r"\%"), ("_", r"\_"), ("&", r"\&"),
                     ("±", r"$\pm$"), (" °C", r"\,$^\circ$C"), ("°C", r"$^\circ$C")]:
            s = s.replace(a, b)
        return s

    def cell(v, col=None):
        if isinstance(v, (bool, np.bool_)):
            return "yes" if v else "no"
        if isinstance(v, (float, np.floating, int, np.integer)):
            if isinstance(v, (float, np.floating)) and np.isnan(v):
                return "--"
            f = fmt.get(col, "{:.2f}") if isinstance(fmt, dict) else fmt
            return f.format(v).replace("-", "$-$", 1) if v < 0 else f.format(v)
        return text(v)

    cols = [df.index.name or ""] + [str(c) for c in df.columns]
    lines = [r"\begin{table}[htbp]", r"\centering", r"\small",
             rf"\caption{{{caption}}}", rf"\label{{{label}}}",
             r"\begin{tabular}{@{}l" + "r" * df.shape[1] + "@{}}", r"\hline",
             " & ".join(text(c) for c in cols) + r" \\", r"\hline"]
    for idx, row in df.iterrows():
        lines.append(" & ".join([cell(idx)] + [cell(v, c) for c, v in row.items()]) + r" \\")
    lines += [r"\hline", r"\end{tabular}", r"\end{table}"]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")
    return path


def save_fig(fig, name: str) -> Path:
    """Save a figure as PDF (for the paper) and PNG (for the video) in figures/."""
    FIGURES.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(FIGURES / f"{name}.{ext}", bbox_inches="tight")
    return FIGURES / f"{name}.pdf"

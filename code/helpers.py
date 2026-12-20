"""Shared code for the project: paths, constants, readers and plot style.

Every function used in more than one notebook lives here (Requirement 4.9).
Drafted with Claude (Anthropic); reviewed and adapted by the author.
See the paper's appendix and AI_LOG.md.
"""

from __future__ import annotations

import hashlib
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


# ---------------------------------------------------------------------------
# Reproducibility
# ---------------------------------------------------------------------------
def set_seed(seed: int = SEED) -> None:
    """Fix the random seeds of Python, NumPy and (if loaded) TensorFlow."""
    random.seed(seed)
    np.random.seed(seed)
    try:
        import tensorflow as tf  # imported only where the LSTM needs it
        tf.random.set_seed(seed)
    except ImportError:
        pass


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


# ---------------------------------------------------------------------------
# Figures: one style for every figure in the paper
# ---------------------------------------------------------------------------
def set_plot_style() -> None:
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "figure.dpi": 110,
        "savefig.dpi": 300,
        "font.size": 10,
        "axes.titlesize": 11,
        "axes.labelsize": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.3,
        "legend.frameon": False,
    })


def save_fig(fig, name: str) -> Path:
    """Save a figure as PDF (for the paper) and PNG (for the video) in figures/."""
    FIGURES.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(FIGURES / f"{name}.{ext}", bbox_inches="tight")
    return FIGURES / f"{name}.pdf"

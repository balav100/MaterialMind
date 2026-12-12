"""Convert the original UCI workbook to a tidy CSV."""
import argparse
import io
from pathlib import Path
from urllib.request import urlopen
import zipfile

import pandas as pd

URL = "https://archive.ics.uci.edu/static/public/165/concrete+compressive+strength.zip"
COLUMNS = ["cement", "slag", "fly_ash", "water", "superplasticizer", "coarse", "fine", "age", "strength"]

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    content = args.archive.read_bytes() if args.archive else urlopen(URL, timeout=30).read()
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        workbook = pd.read_excel(io.BytesIO(archive.read("Concrete_Data.xls")), engine="xlrd")
    if workbook.shape != (1030, 9):
        raise ValueError(f"Unexpected source dimensions {workbook.shape}.")
    workbook.columns = COLUMNS
    output = Path(__file__).resolve().parents[1] / "material" / "data" / "concrete.csv"
    workbook.to_csv(output, index=False, float_format="%.8g", lineterminator="\n")

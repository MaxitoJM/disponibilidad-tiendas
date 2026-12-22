"""ETL: los CSV originales (formato ancho, 1 columna por instante) -> data/availability.csv.gz.

Uso: python prepare_data.py ruta/Archivo.zip
"""
import csv
import gzip
import io
import sys
import zipfile
from datetime import datetime
from pathlib import Path

OUT = Path(__file__).parent / "data" / "availability.csv.gz"


def parse(zip_path: str) -> tuple[dict[datetime, int], int, int]:
    points: dict[datetime, int] = {}
    duplicates = conflicts = 0
    with zipfile.ZipFile(zip_path) as z:
        for name in z.namelist():
            if not name.endswith(".csv") or name.startswith("__MACOSX"):
                continue
            header, row = list(csv.reader(io.TextIOWrapper(z.open(name), "utf-8-sig", errors="replace")))[:2]
            for head, value in zip(header[4:], row[4:]):
                # "Sun Feb 01 2026 06:59:40 GMT-0500 (...)" -> hora local de Colombia
                moment = datetime.strptime(head[4:24], "%b %d %Y %H:%M:%S")
                number = int(float(value))
                if moment in points:
                    duplicates += 1
                    conflicts += points[moment] != number
                points[moment] = number
    return points, duplicates, conflicts


if __name__ == "__main__":
    points, duplicates, conflicts = parse(sys.argv[1])
    OUT.parent.mkdir(exist_ok=True)
    with gzip.open(OUT, "wt", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "visible_stores"])
        writer.writerows((t.isoformat(), v) for t, v in sorted(points.items()))
    print(f"{len(points)} puntos, {duplicates} duplicados, {conflicts} conflictos")

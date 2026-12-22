"""Todas las cifras salen de aqui. La IA nunca calcula numeros."""
import csv
import gzip
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from statistics import mean, median

FILE = Path(__file__).parent / "data" / "availability.csv.gz"

# Deteccion de incidentes
DROP = 0.80           # por debajo del 80 % de lo esperado
MIN_MINUTES = 5       # sostenido al menos 5 minutos
MIN_EXPECTED = 1_000_000
HOURS = range(8, 23)  # horario operativo analizado


@lru_cache
def minutes() -> dict[tuple[str, int], float]:
    """(fecha, minuto del dia) -> promedio de tiendas visibles."""
    buckets = defaultdict(list)
    with gzip.open(FILE, "rt", newline="") as f:
        for row in csv.DictReader(f):
            t = row["timestamp"]
            buckets[t[:10], int(t[11:13]) * 60 + int(t[14:16])].append(int(row["visible_stores"]))
    return {k: mean(v) for k, v in sorted(buckets.items())}


def dates() -> list[str]:
    return sorted({d for d, _ in minutes()})


def clock(minute: int) -> str:
    return f"{minute // 60:02d}:{minute % 60:02d}"


def select(date_from: str, date_to: str, hour_from: int = 0, hour_to: int = 23):
    return [(d, m, v) for (d, m), v in minutes().items()
            if date_from <= d <= date_to and hour_from <= m // 60 <= hour_to]


def summary(date_from: str, date_to: str, hour_from: int = 0, hour_to: int = 23) -> dict | None:
    rows = select(date_from, date_to, hour_from, hour_to)
    if not rows:
        return None
    # El minimo se toma de 10:00 a 22:59: fuera de eso la metrica esta subiendo o bajando y el minimo no dice nada.
    operating = [r for r in rows if 10 <= r[1] // 60 <= 22] or rows
    top, low = max(rows, key=lambda r: r[2]), min(operating, key=lambda r: r[2])
    return {
        "promedio": round(mean(r[2] for r in rows)),
        "maximo": round(top[2]), "momento_maximo": f"{top[0]} {clock(top[1])}",
        "minimo": round(low[2]), "momento_minimo": f"{low[0]} {clock(low[1])}",
        "minutos_con_datos": len(rows),
    }


@lru_cache
def incidents() -> tuple[dict, ...]:
    """Caidas frente a lo esperado = mediana de los otros dias a ese minuto, ajustada al nivel del dia."""
    series = minutes()
    by_minute = defaultdict(dict)
    for (d, m), v in series.items():
        by_minute[m][d] = v
    found = []
    for day in dates():
        base = {}
        for m, values in by_minute.items():
            others = [v for d, v in values.items() if d != day]
            if day in values and m // 60 in HOURS and others and median(others) >= MIN_EXPECTED:
                base[m] = median(others)
        if not base:
            continue
        level = median(series[day, m] / base[m] for m in base)
        low = [(m, series[day, m], base[m] * level) for m in sorted(base)
               if series[day, m] < DROP * base[m] * level]
        groups: list[list] = []
        for point in low:
            if groups and point[0] - groups[-1][-1][0] <= 3:
                groups[-1].append(point)
            else:
                groups.append([point])
        for g in groups:
            if g[-1][0] - g[0][0] + 1 >= MIN_MINUTES:
                found.append({
                    "fecha": day, "inicio": clock(g[0][0]), "fin": clock(g[-1][0]),
                    "duracion_min": g[-1][0] - g[0][0] + 1,
                    "caida_maxima_pct": round(100 * max(1 - v / e for _, v, e in g), 1),
                    "tienda_minutos_perdidos": round(sum(e - v for _, v, e in g)),
                })
    return tuple(sorted(found, key=lambda i: -i["tienda_minutos_perdidos"]))


def dashboard(date_from: str, date_to: str, hour_from: int = 0, hour_to: int = 23) -> dict:
    rows = select(date_from, date_to, hour_from, hour_to)
    step = 1 if date_from == date_to else 10
    chart, heat = defaultdict(list), defaultdict(list)
    for d, m, v in rows:
        chart[d, m - m % step].append(v)
        heat[d, m // 60].append(v)
    return {
        "summary": summary(date_from, date_to, hour_from, hour_to),
        "series": [{"t": f"{d[5:]} {clock(m)}", "v": round(mean(v))} for (d, m), v in chart.items()],
        "heatmap": [{"date": d, "hour": h, "v": round(mean(v))} for (d, h), v in heat.items()],
        "incidents": [i for i in incidents() if date_from <= i["fecha"] <= date_to
                      and hour_from <= int(i["inicio"][:2]) <= hour_to],
    }

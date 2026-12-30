import csv
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from sklearn.neighbors import BallTree

EARTH_RADIUS_M = 6371000.0
MAX_DISTANCE_M = 200.0  # each sensor has 100m accuracy -> up to 200m apart

BASE_DIR = Path(__file__).resolve().parent
CSV_FILE = BASE_DIR / "SensorData1.csv"
JSON_FILE = BASE_DIR / "SensorData2.json"
OUTPUT_FILE = BASE_DIR / "Output.json"


@dataclass
class Reading:
    id: int
    lat: float
    lon: float


def is_valid_coord(lat: float, lon: float) -> bool:
    return (
        math.isfinite(lat)
        and math.isfinite(lon)
        and -90.0 <= lat <= 90.0
        and -180.0 <= lon <= 180.0
    )


def load_csv(path: Path) -> list[Reading]:
    readings: list[Reading] = []
    with path.open("r", encoding="utf-8", newline="") as f:
        for row_num, row in enumerate(csv.DictReader(f), start=2):
            try:
                rid = int(row["id"])
                lat = float(row["latitude"])
                lon = float(row["longitude"])
            except (KeyError, TypeError, ValueError):
                print(f"Skipping bad CSV row {row_num}", file=sys.stderr)
                continue

            if not is_valid_coord(lat, lon):
                print(
                    f"Skipping out-of-range CSV row {row_num} (id={rid}): ({lat}, {lon})",
                    file=sys.stderr,
                )
                continue
            readings.append(Reading(rid, lat, lon))
    return readings


def load_json(path: Path) -> list[Reading]:
    with path.open("r", encoding="utf-8") as f:
        raw_items = json.load(f)

    readings: list[Reading] = []
    for idx, item in enumerate(raw_items):
        try:
            rid = int(item["id"])
            lat = float(item["latitude"])
            lon = float(item["longitude"])
        except (KeyError, TypeError, ValueError):
            print(f"Skipping bad JSON entry {idx}", file=sys.stderr)
            continue

        if not is_valid_coord(lat, lon):
            print(
                f"Skipping out-of-range JSON entry {idx} (id={rid}): ({lat}, {lon})",
                file=sys.stderr,
            )
            continue
        readings.append(Reading(rid, lat, lon))
    return readings


def find_matches(
    sensor1: list[Reading],
    sensor2: list[Reading],
    max_distance_m: float = MAX_DISTANCE_M,
) -> list[tuple[int, int, float]]:
    if not sensor1 or not sensor2:
        return []

    s1_rad = np.radians([[r.lat, r.lon] for r in sensor1])
    s2_rad = np.radians([[r.lat, r.lon] for r in sensor2])

    tree = BallTree(s1_rad, metric="haversine")
    indices, distances = tree.query_radius(
        s2_rad,
        r=max_distance_m / EARTH_RADIUS_M,
        return_distance=True,
    )

    candidates: list[tuple[float, int, int]] = []
    for s2_idx, (s1_idxs, dist_rads) in enumerate(zip(indices, distances)):
        for s1_idx, dist_rad in zip(s1_idxs, dist_rads):
            candidates.append((float(dist_rad * EARTH_RADIUS_M), int(s1_idx), s2_idx))

    # Closest pairs first; break exact-distance ties by sensor IDs
    candidates.sort(key=lambda c: (c[0], sensor1[c[1]].id, sensor2[c[2]].id))

    used_s1: set[int] = set()
    used_s2: set[int] = set()
    matches: list[tuple[int, int, float]] = []

    for dist_m, s1_idx, s2_idx in candidates:
        if s1_idx in used_s1 or s2_idx in used_s2:
            continue
        used_s1.add(s1_idx)
        used_s2.add(s2_idx)
        matches.append((sensor1[s1_idx].id, sensor2[s2_idx].id, dist_m))

    return matches


def main() -> None:
    sensor1 = load_csv(CSV_FILE)
    sensor2 = load_json(JSON_FILE)
    matches = find_matches(sensor1, sensor2)

    result = {str(csv_id): json_id for csv_id, json_id, _ in matches}
    output_text = json.dumps(result, indent=2)

    OUTPUT_FILE.write_text(output_text + "\n", encoding="utf-8")
    print(output_text)


if __name__ == "__main__":
    main()
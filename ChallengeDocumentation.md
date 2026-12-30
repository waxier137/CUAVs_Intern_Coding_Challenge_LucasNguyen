# CUAVs Sensor Correlation

Matches anomaly readings between `SensorData1.csv` and `SensorData2.json` to filter out single-sensor false positives, plus a small Leaflet viewer (`plot_map.py`) to sanity-check the pairs.

## Setup

Requires Python 3.9+ with `numpy` and `scikit-learn`:

```bash
pip install numpy scikit-learn
```

Put `SensorData1.csv` and `SensorData2.json` in the same folder as `main.py`.

## Running

Run the correlation script:

```bash
python main.py
```

This prints the matched pairs (`"csv_id": json_id`) and writes them to `Output.json`. Invalid or out-of-range rows are skipped and logged to `stderr`.

Output on the provided data:

```json
{
  "19": 13,
  "11": 37,
  "16": 33,
  "12": 17,
  "23": 40,
  "15": 23,
  "6": 19,
  "2": 9,
  "8": 12,
  "21": 29,
  "17": 5
}
```

To build the map:

```bash
python plot_map.py
```

Open `anomaly_map.html` in a browser. CSV points are blue, JSON points are orange, and matched pairs are connected in green with dashed 100 m circles around each point. Clicking a pair in the sidebar zooms straight to it, and the top-right layer switcher toggles between Street, Satellite, and Topo views.

## Files

- `main.py` - loads the inputs, finds matched pairs, writes `Output.json`
- `plot_map.py` - generates `anomaly_map.html`
- `SensorData1.csv`, `SensorData2.json` - input readings (`id`, `latitude`, `longitude`)
- `Output.json` - matched ID mapping
- `anomaly_map.html` - generated Leaflet map

## Implementation Notes

**Why 200 m instead of 100 m**  
Each sensor has a 100 m accuracy radius around the true anomaly, not around the other sensor's reading. Two valid detections of the same event can be up to 200 m apart, so cutting off at 100 m drops real matches in the dataset (like `21`/`29` at ~140 m and `17`/`5` at ~160 m).

**Distance & spatial lookup**  
I used `scikit-learn`'s `BallTree` with the `haversine` metric (`R = 6,371,000 m`) instead of plain lat/lon subtraction, since longitude spacing shrinks away from the equator and wraps at +/-180 degrees. At 200 m, spherical haversine is within ~1 m of WGS 84 ellipsoidal distance—close enough for this problem while keeping the code simple and fast if the input grows.

**1-to-1 matching**  
All candidate pairs within 200 m are sorted by `(distance, csv_id, json_id)` and matched greedily so the closest pair wins and ties break consistently. Sensor 1 and Sensor 2 indices are tracked separately so identical IDs across the two files don't collide.

**Data quirks handled**  
- Both input files include 10 rows with invalid coordinates (`|lat| > 90` or `|lon| > 180`), which get logged to `stderr` and ignored.
- `SensorData2.json` has duplicate coordinates under different IDs (for example, IDs `29` and `39` sit at the same spot near CSV ID `21`). The tie-breaker pairs `"21": 29` and leaves `39` unmatched.
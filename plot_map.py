import json

from main import (
    BASE_DIR,
    CSV_FILE,
    JSON_FILE,
    find_matches,
    load_csv,
    load_json,
)

MAP_FILE = BASE_DIR / "anomaly_map.html"


def build_map_data() -> dict:
    sensor1 = load_csv(CSV_FILE)
    sensor2 = load_json(JSON_FILE)
    matches = find_matches(sensor1, sensor2)

    s1_map = {r.id: r for r in sensor1}
    s2_map = {r.id: r for r in sensor2}
    matched_s1 = {csv_id for csv_id, _, _ in matches}
    matched_s2 = {json_id for _, json_id, _ in matches}

    return {
        "sensor1": [
            {"id": r.id, "lat": r.lat, "lon": r.lon, "matched": r.id in matched_s1}
            for r in sensor1
        ],
        "sensor2": [
            {"id": r.id, "lat": r.lat, "lon": r.lon, "matched": r.id in matched_s2}
            for r in sensor2
        ],
        "connections": [
            {
                "csv_id": csv_id,
                "json_id": json_id,
                "lat1": s1_map[csv_id].lat,
                "lon1": s1_map[csv_id].lon,
                "lat2": s2_map[json_id].lat,
                "lon2": s2_map[json_id].lon,
                "distance_m": round(dist_m, 2),
            }
            for csv_id, json_id, dist_m in matches
        ],
    }


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Sensor Anomaly Map</title>
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
  <style>
    body { margin: 0; font-family: Arial, Helvetica, sans-serif; }
    #map { width: 100vw; height: 100vh; background: #ddd; }
    .panel {
      position: absolute;
      top: 12px;
      left: 52px;
      z-index: 1000;
      width: 255px;
      max-height: calc(100vh - 24px);
      display: flex;
      flex-direction: column;
      background: white;
      border: 1px solid #bbb;
      border-radius: 6px;
      box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
      overflow: hidden;
    }
    .header { padding: 10px 12px; border-bottom: 1px solid #ddd; }
    .header h1 { margin: 0 0 4px 0; font-size: 14px; color: #222; }
    .header p { margin: 0; font-size: 11px; color: #555; }
    .legend {
      padding: 8px 12px;
      border-bottom: 1px solid #ddd;
      background: #f5f5f5;
      font-size: 11px;
      color: #333;
      display: flex;
      flex-wrap: wrap;
      gap: 6px 10px;
    }
    .legend span { display: inline-flex; align-items: center; gap: 4px; }
    .dot { width: 9px; height: 9px; border-radius: 50%; display: inline-block; }
    .line { width: 14px; height: 3px; display: inline-block; }
    .reset-btn {
      margin: 6px;
      padding: 6px;
      border: 1px solid #bbb;
      border-radius: 4px;
      background: #eee;
      color: #222;
      font-size: 12px;
      cursor: pointer;
    }
    .reset-btn:hover { background: #e0e0e0; }
    .list { overflow-y: auto; padding: 0 6px 6px; }
    .pair-btn {
      width: 100%;
      display: flex;
      justify-content: space-between;
      padding: 6px 8px;
      margin-bottom: 4px;
      background: white;
      border: 1px solid #ddd;
      border-radius: 4px;
      font-size: 12px;
      color: #222;
      cursor: pointer;
    }
    .pair-btn:hover { background: #eef6ff; border-color: #1f77b4; }
    .dist { color: #2ca02c; font-weight: bold; }
  </style>
</head>
<body>
  <div id="map"></div>
  <div class="panel">
    <div class="header">
      <h1>Sensor Anomaly Map</h1>
      <p id="summary"></p>
    </div>
    <div class="legend">
      <span><i class="dot" style="background:#1f77b4"></i>Sensor 1 (CSV)</span>
      <span><i class="dot" style="background:#ff7f0e"></i>Sensor 2 (JSON)</span>
      <span><i class="line" style="background:#2ca02c"></i>Matched Pair</span>
    </div>
    <button class="reset-btn" id="reset-view">Reset World View</button>
    <div class="list" id="pair-list"></div>
  </div>

  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
  <script>
    const DATA = __DATA_JSON__;

    const street = L.tileLayer(
      "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
      { attribution: "Tiles &copy; Esri", maxZoom: 19 }
    );
    const satellite = L.tileLayer(
      "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
      { attribution: "Tiles &copy; Esri", maxZoom: 19 }
    );
    const topo = L.tileLayer(
      "https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}",
      { attribution: "Tiles &copy; Esri", maxZoom: 19 }
    );

    const map = L.map("map", {
      center: [20, 0],
      zoom: 2,
      layers: [street],
      worldCopyJump: true
    });

    L.control.layers(
      { "Street": street, "Satellite": satellite, "Topo": topo },
      null,
      { position: "topright" }
    ).addTo(map);
    L.control.scale({ metric: true, imperial: false }).addTo(map);

    document.getElementById("summary").textContent =
      `${DATA.sensor1.length} CSV, ${DATA.sensor2.length} JSON, ${DATA.connections.length} pairs`;

    const allCoords = [];

    DATA.sensor1.forEach((p) => {
      allCoords.push([p.lat, p.lon]);
      L.circleMarker([p.lat, p.lon], {
        radius: p.matched ? 7 : 5,
        color: "white",
        weight: 1.5,
        fillColor: "#1f77b4",
        fillOpacity: p.matched ? 1 : 0.55
      })
        .bindPopup(
          `<b>Sensor 1 (CSV) #${p.id}</b><br>` +
          `Lat: ${p.lat.toFixed(6)}<br>Lon: ${p.lon.toFixed(6)}<br>` +
          `Status: ${p.matched ? "Matched" : "Unmatched"}`
        )
        .addTo(map);
    });

    DATA.sensor2.forEach((p) => {
      allCoords.push([p.lat, p.lon]);
      L.circleMarker([p.lat, p.lon], {
        radius: p.matched ? 7 : 5,
        color: "white",
        weight: 1.5,
        fillColor: "#ff7f0e",
        fillOpacity: p.matched ? 1 : 0.55
      })
        .bindPopup(
          `<b>Sensor 2 (JSON) #${p.id}</b><br>` +
          `Lat: ${p.lat.toFixed(6)}<br>Lon: ${p.lon.toFixed(6)}<br>` +
          `Status: ${p.matched ? "Matched" : "Unmatched"}`
        )
        .addTo(map);
    });

    const pairList = document.getElementById("pair-list");
    DATA.connections.forEach((c) => {
      L.circle([c.lat1, c.lon1], {
        radius: 100, color: "#1f77b4", weight: 1, dashArray: "4 4", fillOpacity: 0.08
      }).addTo(map);
      L.circle([c.lat2, c.lon2], {
        radius: 100, color: "#ff7f0e", weight: 1, dashArray: "4 4", fillOpacity: 0.08
      }).addTo(map);

      const line = L.polyline([[c.lat1, c.lon1], [c.lat2, c.lon2]], {
        color: "#2ca02c",
        weight: 3
      })
        .bindPopup(
          `<b>CSV #${c.csv_id} &harr; JSON #${c.json_id}</b><br>` +
          `Distance: <b>${c.distance_m} m</b>`
        )
        .addTo(map);

      const btn = document.createElement("button");
      btn.className = "pair-btn";
      btn.innerHTML = `<span>CSV #${c.csv_id} &harr; JSON #${c.json_id}</span><span class="dist">${c.distance_m} m</span>`;
      btn.addEventListener("click", () => {
        const midLat = (c.lat1 + c.lat2) / 2;
        const midLon = (c.lon1 + c.lon2) / 2;
        map.flyTo([midLat, midLon], 17, { duration: 1.0 });
        setTimeout(() => line.openPopup([midLat, midLon]), 1050);
      });
      pairList.appendChild(btn);
    });

    function resetView() {
      if (allCoords.length) map.fitBounds(allCoords, { padding: [30, 30], maxZoom: 4 });
    }
    document.getElementById("reset-view").addEventListener("click", resetView);
    resetView();
  </script>
</body>
</html>
"""


def main() -> None:
    data = build_map_data()
    html = HTML_TEMPLATE.replace("__DATA_JSON__", json.dumps(data))
    MAP_FILE.write_text(html, encoding="utf-8")
    print(f"Map saved to {MAP_FILE}")


if __name__ == "__main__":
    main()
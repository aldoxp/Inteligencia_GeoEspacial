import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json
import os

np.random.seed(42)

# ── Zonas de NYC con coordenadas reales ──────────────────────────────────────
zonas = {
    1:  {"nombre": "Newark Airport",         "distrito": "EWR",       "lat": 40.6895, "lon": -74.1745, "tipo": "aeropuerto"},
    4:  {"nombre": "Alphabet City",          "distrito": "Manhattan", "lat": 40.7264, "lon": -73.9773, "tipo": "residencial"},
    12: {"nombre": "Battery Park",           "distrito": "Manhattan", "lat": 40.7027, "lon": -74.0159, "tipo": "turismo"},
    13: {"nombre": "Battery Park City",      "distrito": "Manhattan", "lat": 40.7117, "lon": -74.0159, "tipo": "residencial"},
    24: {"nombre": "Bloomingdale",           "distrito": "Manhattan", "lat": 40.7831, "lon": -73.9712, "tipo": "residencial"},
    41: {"nombre": "Central Park",           "distrito": "Manhattan", "lat": 40.7851, "lon": -73.9683, "tipo": "turismo"},
    42: {"nombre": "Central Pk West",        "distrito": "Manhattan", "lat": 40.7791, "lon": -73.9786, "tipo": "residencial_lujo"},
    43: {"nombre": "Charlotte",              "distrito": "Staten Island","lat": 40.5760,"lon": -74.1167,"tipo": "residencial"},
    45: {"nombre": "Chinatown",              "distrito": "Manhattan", "lat": 40.7158, "lon": -73.9970, "tipo": "turismo"},
    48: {"nombre": "Clinton East",           "distrito": "Manhattan", "lat": 40.7621, "lon": -73.9927, "tipo": "residencial"},
    50: {"nombre": "Clinton West",           "distrito": "Manhattan", "lat": 40.7648, "lon": -73.9993, "tipo": "residencial"},
    68: {"nombre": "East Chelsea",           "distrito": "Manhattan", "lat": 40.7465, "lon": -74.0014, "tipo": "residencial_lujo"},
    74: {"nombre": "East Harlem North",      "distrito": "Manhattan", "lat": 40.7984, "lon": -73.9389, "tipo": "residencial"},
    75: {"nombre": "East Harlem South",      "distrito": "Manhattan", "lat": 40.7944, "lon": -73.9398, "tipo": "residencial"},
    79: {"nombre": "East Village",           "distrito": "Manhattan", "lat": 40.7264, "lon": -73.9815, "tipo": "entretenimiento"},
    87: {"nombre": "Financial District N",   "distrito": "Manhattan", "lat": 40.7098, "lon": -74.0124, "tipo": "negocios"},
    88: {"nombre": "Financial District S",   "distrito": "Manhattan", "lat": 40.7048, "lon": -74.0124, "tipo": "negocios"},
    90: {"nombre": "Flatbush/Ditmas Park",   "distrito": "Brooklyn",  "lat": 40.6406, "lon": -73.9607, "tipo": "residencial"},
    100:{"nombre": "Garment District",       "distrito": "Manhattan", "lat": 40.7505, "lon": -73.9934, "tipo": "negocios"},
    107:{"nombre": "Gramercy",               "distrito": "Manhattan", "lat": 40.7386, "lon": -73.9840, "tipo": "residencial_lujo"},
    113:{"nombre": "Greenwich Village N",    "distrito": "Manhattan", "lat": 40.7340, "lon": -74.0018, "tipo": "turismo"},
    114:{"nombre": "Greenwich Village S",    "distrito": "Manhattan", "lat": 40.7282, "lon": -74.0037, "tipo": "turismo"},
    116:{"nombre": "Hamilton Heights",       "distrito": "Manhattan", "lat": 40.8209, "lon": -73.9491, "tipo": "residencial"},
    120:{"nombre": "Highbridge Pk",          "distrito": "Manhattan", "lat": 40.8434, "lon": -73.9291, "tipo": "residencial"},
    125:{"nombre": "Hudson Sq",              "distrito": "Manhattan", "lat": 40.7269, "lon": -74.0090, "tipo": "negocios"},
    127:{"nombre": "Inwood Hill Park",       "distrito": "Manhattan", "lat": 40.8687, "lon": -73.9283, "tipo": "residencial"},
    128:{"nombre": "Jackson Heights",        "distrito": "Queens",    "lat": 40.7557, "lon": -73.8831, "tipo": "residencial"},
    132:{"nombre": "JFK Airport",            "distrito": "Queens",    "lat": 40.6413, "lon": -73.7781, "tipo": "aeropuerto"},
    138:{"nombre": "LaGuardia Airport",      "distrito": "Queens",    "lat": 40.7769, "lon": -73.8740, "tipo": "aeropuerto"},
    140:{"nombre": "Lenox Hill East",        "distrito": "Manhattan", "lat": 40.7681, "lon": -73.9586, "tipo": "residencial_lujo"},
    141:{"nombre": "Lenox Hill West",        "distrito": "Manhattan", "lat": 40.7681, "lon": -73.9641, "tipo": "residencial_lujo"},
    142:{"nombre": "Lincoln Square E",       "distrito": "Manhattan", "lat": 40.7739, "lon": -73.9831, "tipo": "turismo"},
    143:{"nombre": "Lincoln Square W",       "distrito": "Manhattan", "lat": 40.7739, "lon": -73.9896, "tipo": "turismo"},
    144:{"nombre": "Little Italy/NoLiTa",    "distrito": "Manhattan", "lat": 40.7218, "lon": -73.9971, "tipo": "turismo"},
    148:{"nombre": "Lower East Side",        "distrito": "Manhattan", "lat": 40.7157, "lon": -73.9863, "tipo": "entretenimiento"},
    151:{"nombre": "Manhattan Beach",        "distrito": "Brooklyn",  "lat": 40.5816, "lon": -73.9399, "tipo": "residencial"},
    158:{"nombre": "Meatpacking/WVil",       "distrito": "Manhattan", "lat": 40.7407, "lon": -74.0072, "tipo": "entretenimiento"},
    161:{"nombre": "Midtown Center",         "distrito": "Manhattan", "lat": 40.7549, "lon": -73.9840, "tipo": "negocios"},
    162:{"nombre": "Midtown East",           "distrito": "Manhattan", "lat": 40.7549, "lon": -73.9724, "tipo": "negocios"},
    163:{"nombre": "Midtown North",          "distrito": "Manhattan", "lat": 40.7615, "lon": -73.9840, "tipo": "negocios"},
    164:{"nombre": "Midtown South",          "distrito": "Manhattan", "lat": 40.7486, "lon": -73.9874, "tipo": "negocios"},
    166:{"nombre": "Morningside Heights",    "distrito": "Manhattan", "lat": 40.8099, "lon": -73.9606, "tipo": "residencial"},
    170:{"nombre": "Murray Hill",            "distrito": "Manhattan", "lat": 40.7485, "lon": -73.9773, "tipo": "residencial_lujo"},
    186:{"nombre": "Penn Station/MSG",       "distrito": "Manhattan", "lat": 40.7505, "lon": -73.9934, "tipo": "transporte"},
    194:{"nombre": "Riverdale/Fieldston",    "distrito": "Bronx",     "lat": 40.8976, "lon": -73.9107, "tipo": "residencial_lujo"},
    202:{"nombre": "Roosevelt Island",       "distrito": "Manhattan", "lat": 40.7614, "lon": -73.9496, "tipo": "residencial"},
    209:{"nombre": "Seaport",                "distrito": "Manhattan", "lat": 40.7065, "lon": -74.0035, "tipo": "turismo"},
    211:{"nombre": "SoHo",                   "distrito": "Manhattan", "lat": 40.7233, "lon": -74.0030, "tipo": "turismo"},
    224:{"nombre": "Sutton Place/Turtle Bay","distrito": "Manhattan", "lat": 40.7549, "lon": -73.9625, "tipo": "residencial_lujo"},
    229:{"nombre": "Times Sq/Theatre Dist",  "distrito": "Manhattan", "lat": 40.7580, "lon": -73.9855, "tipo": "turismo"},
    230:{"nombre": "TriBeCa/Civic Center",   "distrito": "Manhattan", "lat": 40.7163, "lon": -74.0086, "tipo": "turismo"},
    231:{"nombre": "Two Bridges/Seward Pk",  "distrito": "Manhattan", "lat": 40.7143, "lon": -73.9896, "tipo": "residencial"},
    232:{"nombre": "UN/Turtle Bay S",        "distrito": "Manhattan", "lat": 40.7506, "lon": -73.9680, "tipo": "negocios"},
    233:{"nombre": "Union Sq",               "distrito": "Manhattan", "lat": 40.7359, "lon": -73.9911, "tipo": "turismo"},
    234:{"nombre": "Upper East Side N",      "distrito": "Manhattan", "lat": 40.7791, "lon": -73.9533, "tipo": "residencial_lujo"},
    236:{"nombre": "Upper East Side S",      "distrito": "Manhattan", "lat": 40.7681, "lon": -73.9533, "tipo": "residencial_lujo"},
    237:{"nombre": "Upper West Side N",      "distrito": "Manhattan", "lat": 40.7974, "lon": -73.9680, "tipo": "residencial_lujo"},
    238:{"nombre": "Upper West Side S",      "distrito": "Manhattan", "lat": 40.7858, "lon": -73.9796, "tipo": "residencial_lujo"},
    239:{"nombre": "Van Cortlandt Village",  "distrito": "Bronx",     "lat": 40.8907, "lon": -73.8897, "tipo": "residencial"},
    243:{"nombre": "Washington Hts N",       "distrito": "Manhattan", "lat": 40.8512, "lon": -73.9347, "tipo": "residencial"},
    244:{"nombre": "Washington Hts S",       "distrito": "Manhattan", "lat": 40.8401, "lon": -73.9401, "tipo": "residencial"},
    246:{"nombre": "West Chelsea/Hudson Yd", "distrito": "Manhattan", "lat": 40.7528, "lon": -74.0037, "tipo": "negocios"},
    249:{"nombre": "West Village",           "distrito": "Manhattan", "lat": 40.7340, "lon": -74.0072, "tipo": "turismo"},
    261:{"nombre": "World Trade Center",     "distrito": "Manhattan", "lat": 40.7127, "lon": -74.0134, "tipo": "turismo"},
    262:{"nombre": "Yorkville East",         "distrito": "Manhattan", "lat": 40.7742, "lon": -73.9467, "tipo": "residencial_lujo"},
    263:{"nombre": "Yorkville West",         "distrito": "Manhattan", "lat": 40.7742, "lon": -73.9533, "tipo": "residencial_lujo"},
}

# Propinas base por tipo de zona (realistas)
propina_base = {
    "aeropuerto":        0.22,
    "residencial_lujo":  0.20,
    "turismo":           0.18,
    "negocios":          0.17,
    "entretenimiento":   0.15,
    "transporte":        0.14,
    "residencial":       0.13,
}

# ── Generar viajes ────────────────────────────────────────────────────────────
n = 150_000
zona_ids = list(zonas.keys())
pesos_pickup = []
for z in zona_ids:
    t = zonas[z]["tipo"]
    if t == "aeropuerto":       pesos_pickup.append(8)
    elif t == "negocios":       pesos_pickup.append(6)
    elif t == "turismo":        pesos_pickup.append(5)
    elif t == "residencial_lujo": pesos_pickup.append(4)
    elif t == "entretenimiento":pesos_pickup.append(4)
    else:                       pesos_pickup.append(2)

pesos_pickup = np.array(pesos_pickup, dtype=float)
pesos_pickup /= pesos_pickup.sum()

pickup_ids  = np.random.choice(zona_ids, size=n, p=pesos_pickup)
dropoff_ids = np.random.choice(zona_ids, size=n)

# Fechas: enero 2024, enfatizando domingos madrugada
base_date = datetime(2024, 1, 1)
fechas = []
for _ in range(n):
    if np.random.random() < 0.06:          # 6% → domingo 2 AM
        dias = np.random.randint(0, 31)
        while (base_date + timedelta(days=dias)).weekday() != 6:
            dias = np.random.randint(0, 31)
        hora  = np.random.randint(1, 4)
        minuto = np.random.randint(0, 60)
    else:
        dias   = np.random.randint(0, 31)
        pesos_hora = np.array([
            1,1,1,1,1,1,2,4,5,4,3,3,4,4,4,5,5,5,4,4,3,3,2,1
        ], dtype=float)
        hora   = np.random.choice(range(24), p=pesos_hora / pesos_hora.sum())
        minuto = np.random.randint(0, 60)
    fechas.append(base_date + timedelta(days=int(dias), hours=int(hora), minutes=int(minuto)))

fechas = pd.Series(fechas)

# Distancia y tarifa
distancias = np.random.exponential(scale=3.5, size=n).clip(0.5, 30)
tarifa_base = 2.5 + distancias * 2.2 + np.random.normal(0, 1.5, n)
tarifa_base = tarifa_base.clip(3, 80)

# Propina según zona pickup
propinas_pct = np.array([
    propina_base[zonas[z]["tipo"]] + np.random.normal(0, 0.04)
    for z in pickup_ids
]).clip(0, 0.40)

propina_monto = tarifa_base * propinas_pct

# Total
total = tarifa_base + propina_monto + np.random.uniform(0, 2, n)

df = pd.DataFrame({
    "pickup_datetime":   fechas,
    "pickup_zona_id":    pickup_ids,
    "dropoff_zona_id":   dropoff_ids,
    "distancia_millas":  distancias.round(2),
    "tarifa":            tarifa_base.round(2),
    "propina":           propina_monto.round(2),
    "total":             total.round(2),
    "propina_pct":       (propinas_pct * 100).round(1),
    "pasajeros":         np.random.choice([1,2,3,4,5,6], size=n,
                                          p=[0.60,0.22,0.09,0.05,0.02,0.02]),
})

# ── Guardar datos ─────────────────────────────────────────────────────────────
os.makedirs("nyc_taxi_data", exist_ok=True)

df.to_csv("nyc_taxi_data/viajes.csv", index=False)
print(f"✅ viajes.csv  →  {len(df):,} registros")

# Dim_Zonas
dim_zonas = pd.DataFrame([
    {"zona_id": k, "nombre": v["nombre"], "distrito": v["distrito"],
     "lat": v["lat"], "lon": v["lon"], "tipo": v["tipo"]}
    for k, v in zonas.items()
])
dim_zonas.to_csv("nyc_taxi_data/dim_zonas.csv", index=False)
print(f"✅ dim_zonas.csv  →  {len(dim_zonas)} zonas")

# GeoJSON simplificado de distritos (para mapa coroplético)
distritos_geo = {
    "type": "FeatureCollection",
    "features": []
}
# Polígonos aproximados de los 5 distritos
poligonos = {
    "Manhattan": [[-74.0479,40.6829],[-73.9067,40.6829],[-73.9067,40.8820],[-74.0479,40.8820],[-74.0479,40.6829]],
    "Brooklyn":  [[-74.0421,40.5707],[-73.8330,40.5707],[-73.8330,40.7395],[-74.0421,40.7395],[-74.0421,40.5707]],
    "Queens":    [[-73.9626,40.5414],[-73.7003,40.5414],[-73.7003,40.8007],[-73.9626,40.8007],[-73.9626,40.5414]],
    "Bronx":     [[-73.9330,40.7855],[-73.7654,40.7855],[-73.7654,40.9176],[-73.9330,40.9176],[-73.9330,40.7855]],
    "Staten Island": [[-74.2591,40.4960],[-74.0345,40.4960],[-74.0345,40.6517],[-74.2591,40.6517],[-74.2591,40.4960]],
}
for nombre, coords in poligonos.items():
    distritos_geo["features"].append({
        "type": "Feature",
        "properties": {"distrito": nombre},
        "geometry": {"type": "Polygon", "coordinates": [coords]}
    })

with open("nyc_taxi_data/distritos_nyc.json", "w") as f:
    json.dump(distritos_geo, f)
print("✅ distritos_nyc.json  →  GeoJSON de distritos")

print("\n📂 Archivos generados en ./nyc_taxi_data/")
print("   - viajes.csv")
print("   - dim_zonas.csv")
print("   - distritos_nyc.json")

"""BlueCoast seeded generator (seed 42 -> same files for everybody).
Writes into ./data:
  bluecoast_samples.csv      fact: one water sample (sample_id,sample_date,sampling_point,laboratory,ecoli,entero)
  dim_sampling_point.csv     dimension: sampling_point -> beach -> municipality -> governorate
About 0.5 % of fact lines are dirty on purpose; ground truth in dirty_manifest.json."""
import argparse, csv, itertools, json, math, os, random, datetime as dt

GOV = {
    "Tunis": ["La Marsa", "Carthage", "La Goulette"], "Ariana": ["Raoued", "Ennasr"],
    "Ben Arous": ["Rades", "Hammam Lif"], "Nabeul": ["Hammamet", "Kelibia", "Korba"],
    "Bizerte": ["Bizerte", "Ghar El Melh"], "Sousse": ["Sousse", "Hammam Sousse"],
    "Monastir": ["Monastir", "Skanes"], "Mahdia": ["Mahdia", "Chebba"],
    "Sfax": ["Sfax", "Mahres"], "Gabes": ["Gabes", "Mareth"], "Medenine": ["Djerba", "Zarzis"],
}
LABS = ["LAB_TUNIS", "LAB_SOUSSE", "LAB_SFAX", "LAB_BIZERTE"]
NEW_BEACHES = {"Kelibia Plage 2", "Mahres Plage 2"}   # almost no samples -> "not classified"
DIRTY = ["invalid_date", "negative_value", "non_numeric", "missing_value", "unknown_key", "truncated"]

def build_points(rng):
    pts, i = [], 0
    for gov, munis in GOV.items():
        for m in munis:
            for b in (1, 2):
                beach = f"{m} Plage {b}"
                shift = rng.choice([0, 0, 0, 0.4, 1.0])           # some beaches are polluted
                w = 0.0005 if beach in NEW_BEACHES else 1.0
                for _ in (1, 2):
                    i += 1
                    pts.append((f"SP{i:03d}", beach, m, gov, shift, w))
    return pts

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", type=int, default=1_000_000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--outdir", default="data")
    a = ap.parse_args()
    rng = random.Random(a.seed)
    pts = build_points(rng)
    os.makedirs(a.outdir, exist_ok=True)
    with open(os.path.join(a.outdir, "dim_sampling_point.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["sampling_point", "beach", "municipality", "governorate"])
        for p in pts: w.writerow(p[:4])
    cw = list(itertools.accumulate(p[5] for p in pts)); idx = range(len(pts))
    start, span = dt.date(2020, 1, 1), (dt.date(2024, 12, 31) - dt.date(2020, 1, 1)).days
    manifest = {k: 0 for k in DIRTY}
    with open(os.path.join(a.outdir, "bluecoast_samples.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["sample_id", "sample_date", "sampling_point", "laboratory", "ecoli", "entero"])
        for i in range(1, a.rows + 1):
            sp, _, _, _, shift, _ = pts[rng.choices(idx, cum_weights=cw)[0]]
            d = start + dt.timedelta(days=rng.randint(0, span))
            ec = rng.lognormvariate(math.log(60) + shift, 1.2)
            en = rng.lognormvariate(math.log(25) + shift, 1.1)
            row = [f"S{i:08d}", d.isoformat(), sp, rng.choice(LABS), round(ec, 1), round(en, 1)]
            if rng.random() < 0.005:
                kind = rng.choice(DIRTY); manifest[kind] += 1
                if kind == "invalid_date": row[1] = "31/02/2022"
                elif kind == "negative_value": row[4] = -abs(row[4])
                elif kind == "non_numeric": row[5] = "N/A"
                elif kind == "missing_value": row[4] = ""
                elif kind == "unknown_key": row[2] = "SP999"
                else: row = row[:4]
            w.writerow(row)
    manifest["total_dirty"] = sum(manifest.values()); manifest["rows"] = a.rows
    with open(os.path.join(a.outdir, "dirty_manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)
    print(manifest)

if __name__ == "__main__":
    main()

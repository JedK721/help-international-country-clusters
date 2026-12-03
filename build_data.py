"""Builds dashboard/data/ from the raw country data, repeating the shared notebook's preparation exactly.

Run from the dashboard folder:
    python build_data.py
The app itself only reads data/, so it can be deployed without the raw data.

Steps, as in the shared notebook (prep section, then Shaylin's Myanmar fix):
1. multiply Myanmar's exports and imports by 150 (the exchange-rate correction)
2. shift inflation so its lowest value is 0, then log1p the six skewed columns
3. scale every column with StandardScaler
4. PCA with random_state 42
5. K-means for 2 to 10 groups (n_init 10, random_state 42), for the elbow and silhouette scores in Lesedi's section
6. the three agreed groups, from K-means (Lesedi's section) and from hierarchical clustering with Ward linkage
   (Kaitlin's section), each numbered from the lowest average child deaths (0) to the highest (2)
The script stops if any result differs from the outputs printed in the Colab runs of 2 and 3 December 2026.
"""
import json
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
import pycountry
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, silhouette_samples, silhouette_score
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
RAW = HERE.parent / "data" / "Country-data.csv"
DATA = HERE / "data"
FLAGS = DATA / "flags"
FLAGS.mkdir(parents=True, exist_ok=True)

RS = 42
FIX_FACTOR = 150
LOG_COLS = ["child_mort", "exports", "imports", "income", "inflation", "gdpp"]

# ---- the notebook's preparation -----------------------------------------------------------------------------------
df = pd.read_csv(RAW)
df_fix = df.copy()
df_fix.loc[df_fix["country"] == "Myanmar", ["exports", "imports"]] *= FIX_FACTOR

prepared = df_fix.set_index("country").copy()
prepared["inflation"] = prepared["inflation"] - prepared["inflation"].min()
prepared[LOG_COLS] = np.log1p(prepared[LOG_COLS])
scaled = pd.DataFrame(StandardScaler().fit_transform(prepared), columns=prepared.columns, index=prepared.index)

# the same steps without the Myanmar correction, as in the preparation section, to list the values beyond 3 standard
# deviations that the group checked (Timor-Leste's exports among them)
before = df.set_index("country").copy()
before["inflation"] = before["inflation"] - before["inflation"].min()
before[LOG_COLS] = np.log1p(before[LOG_COLS])
scaled_before = pd.DataFrame(StandardScaler().fit_transform(before), columns=before.columns, index=before.index)

pca = PCA(random_state=RS)
scores = pca.fit_transform(scaled)
loadings = pd.DataFrame(pca.components_, columns=scaled.columns, index=[f"PC{i}" for i in range(1, 10)])

# PC1 is the need score, so it should rise with child deaths. A newer scikit-learn could flip a component's sign
# (the sign carries no meaning), so fix the direction here and say so if it ever happens.
for i, (pc, anchor) in enumerate([("PC1", "child_mort"), ("PC2", "imports")]):
    if loadings.loc[pc, anchor] < 0:
        loadings.loc[pc] *= -1
        scores[:, i] *= -1
        print(f"note: {pc} sign flipped so that higher means more {anchor}")

# how many groups: K-means for every k from 2 to 10 on the corrected data, as in Lesedi's elbow and silhouette cell
group_counts = []
for k in range(2, 11):
    km = KMeans(n_clusters=k, n_init=10, random_state=RS).fit(scaled)
    group_counts.append({"k": k, "inertia": km.inertia_, "silhouette": silhouette_score(scaled, km.labels_)})
group_counts = pd.DataFrame(group_counts)

# the agreed three groups. Both are numbered by average child deaths, so 0 is the lowest need and 2 the highest
K = 3
child_mort_fixed = df_fix.set_index("country").loc[scaled.index, "child_mort"]


def by_need(labels):
    order = child_mort_fixed.groupby(labels).mean().sort_values().index
    return pd.Series(labels, index=scaled.index).map({old: new for new, old in enumerate(order)})


km_labels = by_need(KMeans(n_clusters=K, n_init=10, random_state=RS).fit(scaled).labels_)
hc_labels = by_need(AgglomerativeClustering(n_clusters=K, linkage="ward").fit_predict(scaled))
km_silhouette = pd.Series(silhouette_samples(scaled, km_labels), index=scaled.index)
both = pd.crosstab(km_labels, hc_labels)
stability = [adjusted_rand_score(km_labels, KMeans(n_clusters=K, n_init=10, random_state=s).fit_predict(scaled))
             for s in [0, 1, 7, 21, 99]]

# ---- check against the Colab run (outputs of Shaylin's cells, 2 December 2026) ---------------------------------------
ratio = pca.explained_variance_ratio_
checks = {
    "share of variation, first three components": (ratio[:3].round(3).tolist(), [0.54, 0.164, 0.137]),
    "Myanmar's corrected exports and imports": (df_fix.set_index("country").loc["Myanmar", ["exports", "imports"]].round(2).tolist(),
                                                [16.35, 9.88]),
    "Myanmar's scaled exports and imports": (scaled.loc["Myanmar", ["exports", "imports"]].round(2).tolist(), [-1.19, -2.93]),
    "values beyond 3 before the correction": (int((scaled_before.abs() > 3).sum().sum()), 8),
    "Timor-Leste's scaled exports before the correction": (round(float(scaled_before.loc["Timor-Leste", "exports"]), 2), -3.65),
    "correlation of income and child deaths in the heatmap": (round(float(scaled_before["income"].corr(scaled_before["child_mort"])), 2), -0.86),
    "skew of exports and imports after the log": (np.log1p(df_fix.set_index("country")[["exports", "imports"]]).skew().round(2).tolist(),
                                                  [-0.36, -0.07]),
    # Lesedi's elbow and silhouette table, Colab run of 3 December 2026
    "spread inside the groups for k 2 to 10": (group_counts["inertia"].round(1).tolist(),
                                               [916.1, 742.7, 664.5, 590.7, 548.7, 503.3, 468.7, 441.3, 420.9]),
    "silhouette for k 2 to 10": (group_counts["silhouette"].round(3).tolist(),
                                 [0.335, 0.250, 0.223, 0.218, 0.210, 0.226, 0.230, 0.218, 0.225]),
    # Lesedi's final K-means and Kaitlin's hierarchical groups, Colab runs of 3 December 2026
    "K-means group sizes": (km_labels.value_counts().sort_index().tolist(), [55, 67, 45]),
    "K-means average child deaths by group": (child_mort_fixed.groupby(km_labels).mean().round(1).tolist(), [6.7, 27.8, 92.5]),
    "K-means average silhouette": (round(float(km_silhouette.mean()), 3), 0.25),
    "Ward average silhouette (section 5)": (round(float(silhouette_score(scaled, hc_labels)), 3), 0.233),
    "K-means median child deaths by group (section 5)": (child_mort_fixed.groupby(km_labels).median().round(1).tolist(), [5.5, 21.1, 90.2]),
    "K-means agreement across five random starts": (np.round(stability, 2).tolist(), [0.93, 1.0, 1.0, 0.96, 0.96]),
    "hierarchical group sizes": (hc_labels.value_counts().sort_index().tolist(), [82, 51, 34]),
    "hierarchical average child deaths by group": (child_mort_fixed.groupby(hc_labels).mean().round(1).tolist(), [10.1, 44.9, 96.3]),
    "agreement of the two methods (adjusted Rand index)": (round(adjusted_rand_score(km_labels, hc_labels), 2), 0.47),
    "cross-table of the two methods": (both.to_numpy().ravel().tolist(), [55, 0, 0, 27, 40, 0, 0, 11, 34]),
    "countries the two methods place differently": (int((km_labels != hc_labels).sum()), 38),
}
borderline = sorted(km_silhouette[km_silhouette < 0].index)
if borderline != ["Congo, Rep.", "Lao", "Malaysia", "Uruguay"]:
    raise SystemExit(f"stopped: borderline countries {borderline} differ from the Colab run")
for name, (mine, colab) in checks.items():
    ok = np.allclose(mine, colab, atol=0.0051)
    print(f"{'PASS' if ok else 'FAIL'}  {name}: {mine} (Colab {colab})")
    if not ok:
        raise SystemExit("stopped: the dashboard data no longer matches the Colab run")

# ---- country codes, as in Shaylin's world map --------------------------------------------------------------------
NAME_FIXES = {"Brunei": "BRN", "Cape Verde": "CPV", "Congo, Dem. Rep.": "COD", "Congo, Rep.": "COG",
              "Cote d'Ivoire": "CIV", "Macedonia, FYR": "MKD", "Micronesia, Fed. Sts.": "FSM", "Russia": "RUS",
              "St. Vincent and the Grenadines": "VCT", "Turkey": "TUR"}


def to_iso3(name):
    if name in NAME_FIXES:
        return NAME_FIXES[name]
    return pycountry.countries.lookup(name).alpha_3


countries = df.copy()
countries["iso3"] = countries["country"].map(to_iso3)
countries["iso2"] = countries["iso3"].map(lambda c: pycountry.countries.get(alpha_3=c).alpha_2.lower())
# continent from the UN's M49 regions (sources/m49_regions.csv, saved from unstats.un.org/unsd/methodology/m49/overview).
# The Americas are split into North America (Northern America, Central America and the Caribbean) and South America.
m49 = pd.read_csv(HERE / "sources" / "m49_regions.csv", keep_default_na=False).set_index("ISO-alpha3 Code")


def continent(iso3):
    row = m49.loc[iso3]
    if row["Region Name"] != "Americas":
        return row["Region Name"]
    return "South America" if row["Intermediate Region Name"] == "South America" else "North America"


countries["continent"] = countries["iso3"].map(continent)
assert countries["continent"].isin(["Africa", "Asia", "Europe", "North America", "South America", "Oceania"]).all()
countries["need_score"] = scores[:, 0]
countries["trade_score"] = scores[:, 1]
countries["need_rank"] = countries["need_score"].rank(ascending=False, method="min").astype(int)
# how much each figure adds to the need score: the country's scaled value times the figure's weight.
# The nine parts add up exactly to the need score, so the dashboard can say what raises or lowers it.
for col in scaled.columns:
    countries[f"part_{col}"] = (scaled[col] * loadings.loc["PC1", col]).to_numpy()
assert np.allclose(countries[[f"part_{c}" for c in scaled.columns]].sum(axis=1), countries["need_score"])
countries["km_group"] = km_labels.to_numpy()
countries["hc_group"] = hc_labels.to_numpy()
countries["km_silhouette"] = km_silhouette.to_numpy()
countries.loc[countries["country"] == "Myanmar", ["exports_corrected", "imports_corrected"]] = \
    df_fix.loc[df_fix["country"] == "Myanmar", ["exports", "imports"]].to_numpy()
for col in scaled.columns:   # distance from the average, in standard deviations, before the correction (the notebook's df_scaled)
    countries[f"z_{col}"] = scaled_before[col].to_numpy()

# the ranking for the money, checked against section 5 of the notebook (Groups and recommendation): the K-means High
# need group in need score order, 34 of them High need in both methods, and Nigeria 13th although only K-means puts it there
priority = countries[countries["km_group"] == K - 1].sort_values("need_score", ascending=False)
if (len(priority) != 45 or int((priority["hc_group"] == K - 1).sum()) != 34
        or priority["country"].head(5).tolist() != ["Central African Republic", "Burundi", "Haiti", "Niger", "Congo, Dem. Rep."]
        or priority["country"].tolist().index("Nigeria") != 12
        or priority["country"].tolist().index("Haiti") != 2
        or priority["country"].iloc[-1] != "Micronesia, Fed. Sts."):
    raise SystemExit("stopped: the High need ranking differs from the notebook's section 5")
countries.to_csv(DATA / "countries.csv", index=False)

# every value more than 3 standard deviations from the average, before the correction, and what the group decided
far = scaled_before[scaled_before.abs() > 3].stack().rename("z").reset_index().rename(columns={"level_1": "column"})
far["recorded"] = [df.set_index("country").loc[c, col] for c, col in zip(far["country"], far["column"])]
far["z_after"] = [scaled.loc[c, col] for c, col in zip(far["country"], far["column"])]
far["verdict"] = np.where(far["country"] == "Myanmar", "Recording error, corrected", "Real, kept")
far["iso2"] = far["country"].map(countries.set_index("country")["iso2"])
far.sort_values("z").to_csv(DATA / "extremes.csv", index=False)

pd.DataFrame({"component": loadings.index, "share": ratio, "running_total": ratio.cumsum()}).to_csv(DATA / "pca_variance.csv", index=False)
loadings.to_csv(DATA / "pca_loadings.csv", index_label="component")
group_counts.to_csv(DATA / "group_counts.csv", index=False)
# each group's averages in real units, as in the group sections (Myanmar's trade corrected)
fixed = df_fix.set_index("country").loc[scaled.index]
profiles = pd.concat([fixed.groupby(km_labels).mean().assign(method="kmeans", countries=km_labels.value_counts().sort_index()),
                      fixed.groupby(hc_labels).mean().assign(method="hierarchical", countries=hc_labels.value_counts().sort_index())])
profiles.rename_axis("group").reset_index().to_csv(DATA / "group_profiles.csv", index=False)

# ---- headline numbers, worked out once so every page shows the same values -----------------------------------------
by_need = countries.sort_values("need_score", ascending=False)
key = {
    "countries": int(len(countries)),
    "pc1_share": float(ratio[0]),
    "pc2_share": float(ratio[1]),
    "first_three_share": float(ratio[:3].sum()),
    "first_four_share": float(ratio[:4].sum()),
    "top_need": by_need["country"].head(5).tolist(),
    "least_need": by_need["country"].tail(5).tolist()[::-1],
    "highest_child_mort_country": df.loc[df["child_mort"].idxmax(), "country"],
    "highest_child_mort": float(df["child_mort"].max()),
    "lowest_child_mort_country": df.loc[df["child_mort"].idxmin(), "country"],
    "lowest_child_mort": float(df["child_mort"].min()),
    "lowest_income_country": df.loc[df["income"].idxmin(), "country"],
    "lowest_income": float(df["income"].min()),
    "highest_income_country": df.loc[df["income"].idxmax(), "country"],
    "highest_income": float(df["income"].max()),
    "lowest_life_expec_country": df.loc[df["life_expec"].idxmin(), "country"],
    "lowest_life_expec": float(df["life_expec"].min()),
    "fix_factor": FIX_FACTOR,
    "missing_values": int(df.isnull().sum().sum()),
    "duplicate_rows": int(df.duplicated().sum()),
    "duplicate_countries": int(df["country"].duplicated().sum()),
    "negative_inflation": int((df["inflation"] < 0).sum()),
    "lowest_inflation": float(df["inflation"].min()),
    "extremes_before": int((scaled_before.abs() > 3).sum().sum()),
    "k": K,
    "groups_agreement": float(adjusted_rand_score(km_labels, hc_labels)),
    "groups_differ": int((km_labels != hc_labels).sum()),
    "high_need_both": int(both.loc[K - 1, K - 1]),
    "high_need_kmeans_only": int(both.loc[K - 1].drop(K - 1).sum()),
    "kmeans_silhouette": float(km_silhouette.mean()),
    "ward_silhouette": float(silhouette_score(scaled, hc_labels)),
    "kmeans_stability": [round(float(v), 2) for v in stability],
    "borderline": borderline,
    "priority_count": int(len(priority)),
}
with open(DATA / "key_numbers.json", "w") as f:
    json.dump(key, f, indent=1)

# ---- flags, downloaded once from flagcdn.com so the app never calls an outside service -----------------------------
fetched = 0
for code in countries["iso2"]:
    target = FLAGS / f"{code}.png"
    if target.exists():
        continue
    request = urllib.request.Request(f"https://flagcdn.com/w160/{code}.png", headers={"User-Agent": "dashboard-build"})
    with urllib.request.urlopen(request, timeout=30) as response:
        target.write_bytes(response.read())
    fetched += 1
    time.sleep(0.1)

print(f"wrote countries.csv ({len(countries)} countries), extremes.csv ({len(far)} values), pca_variance.csv, pca_loadings.csv, group_counts.csv, group_profiles.csv, key_numbers.json; "
      f"{fetched} new flags, {len(list(FLAGS.glob('*.png')))} in total")
print(json.dumps({k: round(v, 3) if isinstance(v, float) else v for k, v in key.items()}, indent=1))

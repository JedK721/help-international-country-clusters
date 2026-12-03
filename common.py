"""Shared data loading, colours, labels and chart styling for the dashboard pages.

Every number shown comes from the files in dashboard/data/, written by build_data.py.
The dashboard must make sense on its own, so it uses plain names and no section numbers.
"""
import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DATA = Path(__file__).resolve().parent / "data"

# ---- palette: UN blue, olive (the olive branch), amber, plum and grey, checked for colour-blind readers
UN_BLUE, OLIVE, AMBER, PLUM, GREY = "#009edb", "#566612", "#d9790b", "#a14c82", "#999999"
NAVY, DEEP_BLUE = "#0b3d5c", "#00577f"          # dark shades of UN blue, for the banners
INK = "#10263b"
# the map works in both light and dark mode, so its colours do not change with the theme
SEA = UN_BLUE                                    # the sea in UN blue
NO_DATA = "#c9cdc4"                              # countries not in the data
BORDER = "#ffffff"                               # lines between countries and rings round small-country dots
OUTLINE = "#10263b"                              # outline round the highest need scores
DEEP_AMBER = "#a85a00"                           # amber for thin lines and text on white
NEED_SCALE = "YlOrBr"                            # light to dark, darker means more need
DIVERGING = [[0, UN_BLUE], [0.5, "#f7f7f7"], [1, AMBER]]

# each indicator in plain words, its unit, and which direction means more need (None when it describes the economy)
INDICATORS = {
    "child_mort": ("Child deaths before age 5", "per 1,000 born", "high"),
    "life_expec": ("Life expectancy", "years", "low"),
    "total_fer": ("Children per woman", "children", "high"),
    "income": ("Income per person", "dollars a year", "low"),
    "gdpp": ("GDP per person", "dollars", "low"),
    "health": ("Health spending", "% of GDP", None),
    "inflation": ("Inflation", "% a year", None),
    "exports": ("Exports", "% of GDP", None),
    "imports": ("Imports", "% of GDP", None),
}
LABEL = {col: name for col, (name, _, _) in INDICATORS.items()}
CONTINENTS = ["Africa", "Asia", "Europe", "North America", "South America", "Oceania"]
# the three groups of similar countries, numbered by average child deaths (0 lowest), with the names JD approved on
# 3 December 2026. Colours follow the palette: dark UN blue for the least need (plain UN blue would vanish into
# the UN-blue sea on the map), olive in the middle and amber for the most
GROUP_NAMES = {0: "Low need", 1: "Middle need", 2: "High need"}
GROUP_COLOURS = {0: DEEP_BLUE, 1: OLIVE, 2: AMBER}
GROUP_BADGES = {0: "blue", 1: "green", 2: "orange"}
METHODS = {"km_group": "K-means", "hc_group": "Hierarchical clustering"}


def lower(name):
    """A figure's name inside a sentence, keeping GDP in capitals."""
    return name if name.startswith("GDP") else name[0].lower() + name[1:]
MISSING_EXAMPLES = ["Somalia", "South Sudan", "Ethiopia", "Zimbabwe", "Eswatini", "Syria", "Cuba", "Mexico", "Papua New Guinea"]


def _loading_sign():
    pc1 = pd.read_csv(DATA / "pca_loadings.csv", index_col="component").loc["PC1"]
    return {col: (1 if pc1[col] > 0 else -1) for col in pc1.index}


LOADING_SIGN = _loading_sign()


def load():
    """All the small tables, read once, and read again whenever build_data.py rewrites them."""
    stamp = max(f.stat().st_mtime for f in DATA.glob("*.*"))
    return _load(stamp)


@st.cache_data(max_entries=2)
def _load(stamp):
    d = {}
    d["countries"] = pd.read_csv(DATA / "countries.csv")
    d["variance"] = pd.read_csv(DATA / "pca_variance.csv")
    d["loadings"] = pd.read_csv(DATA / "pca_loadings.csv", index_col="component")
    d["extremes"] = pd.read_csv(DATA / "extremes.csv")
    d["groups"] = pd.read_csv(DATA / "group_counts.csv")
    d["profiles"] = pd.read_csv(DATA / "group_profiles.csv")
    with open(DATA / "key_numbers.json") as f:
        d["key"] = json.load(f)
    return d


def flag_path(iso2):
    return DATA / "flags" / f"{iso2}.png"


def fmt(col, value):
    """A value in its own unit, for example 90.2 -> '90.2 per 1,000 born'."""
    unit = INDICATORS[col][1]
    if col in ("income", "gdpp"):
        return f"${value:,.0f}"
    if unit.startswith("%"):
        return f"{value:.1f}{unit}".replace("-", "−")
    return f"{value:,.1f} {unit}".replace("-", "−")


def ordinal(n):
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def styled(fig, height=380):
    """Plotly figure with a transparent background and the legend on top. Text and grid colours are left to
    Streamlit's chart theme, so they follow the light or dark switch without a rerun."""
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=30, b=10), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Source Sans Pro, sans-serif", size=13),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title_text=""))
    return fig


def show(fig, key=None, alt=None):
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False}, key=key, alt=alt)


SMALL_STATES = ["SGP", "BHR", "MLT", "MDV", "LUX", "KIR", "FSM", "SYC", "TON", "WSM", "VUT", "ATG", "BRB", "GRD", "VCT",
                "CPV", "COM", "MUS", "BRN", "SLB", "QAT", "BHS", "FJI", "CYP"]   # too small to see or click at world size
# each continent in its own rectangle (longitudes, then latitudes), drawn flat so the frame is a clean rectangle of sea.
# The world is turned 10 degrees east so the date line falls in the Pacific and Russia is not split in two.
REGIONS = {"World": None,
           "Africa": dict(lon=[-20, 55], lat=[-36, 38]),
           "Asia": dict(lon=[25, 150], lat=[-12, 56]),
           "Europe": dict(lon=[-25, 45], lat=[34, 71]),
           "North America": dict(lon=[-170, -50], lat=[6, 72]),
           "South America": dict(lon=[-85, -32], lat=[-56, 14]),
           "Oceania": dict(centre=(-18, 160), scale=2.4)}   # crosses the date line, so centred and zoomed instead


def world_map(frame, colour_col, colour_title, hover_cols, region="World", outline=(), height=520,
              tickvals=None, ticktext=None, reverse=False):
    """Choropleth of the countries in the data, with dots for the smallest countries and a dark outline round the
    countries in `outline`. Countries not in the data stay grey, and the sea is UN blue."""
    zmin, zmax = frame[colour_col].min(), frame[colour_col].max()
    hover = "<b>%{text}</b><br>" + "<br>".join(f"{h}: %{{customdata[{i}]}}" for i, h in enumerate(hover_cols)) + "<extra></extra>"
    colourbar = dict(title=dict(text=colour_title, side="top"), orientation="h", thickness=12, len=0.45, x=0.5,
                     xanchor="center", y=-0.02, yanchor="top", tickvals=tickvals, ticktext=ticktext)
    fig = go.Figure(go.Choropleth(
        locations=frame["iso3"], z=frame[colour_col], text=frame["country"], customdata=frame[hover_cols],
        colorscale=NEED_SCALE, reversescale=reverse, zmin=zmin, zmax=zmax, marker_line_color=BORDER,
        marker_line_width=0.5, colorbar=colourbar, hovertemplate=hover))
    zoom = REGIONS.get(region)
    ring = frame["iso3"].isin(outline)
    if ring.any():   # a second layer on top, clear inside, so neighbours never cover the outline
        top = frame[ring]
        fig.add_trace(go.Choropleth(locations=top["iso3"], z=[0] * len(top), colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]],
                                    showscale=False, marker_line_color=OUTLINE, marker_line_width=1.3 if zoom else 1.8,
                                    hoverinfo="skip"))
    small = frame[frame["iso3"].isin(SMALL_STATES)]
    fig.add_trace(go.Scattergeo(
        locations=small["iso3"], locationmode="ISO-3", text=small["country"], customdata=small[hover_cols], mode="markers",
        marker=dict(size=8, color=small[colour_col], colorscale=NEED_SCALE, reversescale=reverse, cmin=zmin, cmax=zmax,
                    line=dict(color=[OUTLINE if r else BORDER for r in small["iso3"].isin(outline)],
                              width=[2 if r else 1 for r in small["iso3"].isin(outline)])),
        hovertemplate=hover, showlegend=False))
    frame_map(fig, zoom)
    styled(fig, height)
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=40), clickmode="event+select", dragmode=False)
    return fig


def frame_map(fig, zoom):
    """Sea, borders and projection, for the world or one continent."""
    # the sea fills the whole map area, including the corners outside the globe
    fig.update_geos(showframe=False, showcoastlines=False, showcountries=True, countrycolor=BORDER, showland=True,
                    landcolor=NO_DATA, showocean=True, oceancolor=SEA, showlakes=True, lakecolor=SEA, bgcolor=SEA,
                    resolution=50)
    if zoom and "centre" in zoom:
        lat, lon = zoom["centre"]
        fig.update_geos(projection_type="miller", projection_rotation=dict(lon=lon), center=dict(lat=lat, lon=lon),
                        projection_scale=zoom["scale"])
    elif zoom:
        middle = sum(zoom["lon"]) / 2
        fig.update_geos(projection_type="miller", projection_rotation=dict(lon=middle),
                        lonaxis_range=[zoom["lon"][0] - middle, zoom["lon"][1] - middle], lataxis_range=zoom["lat"])
    else:
        fig.update_geos(projection_type="natural earth", projection_rotation=dict(lon=10), lataxis_range=[-58, 85])


def group_map(frame, group_col, region="World", height=520):
    """Countries coloured by their group, one colour per group with a legend. Countries not in the data stay grey."""
    fig = go.Figure()
    hover = "<b>%{text}</b><br>%{customdata[0]}<br>Need score rank %{customdata[1]}<extra></extra>"
    for group, name in GROUP_NAMES.items():
        part = frame[frame[group_col] == group]
        custom = list(zip([name] * len(part), part["need_rank"]))
        colour = GROUP_COLOURS[group]
        fig.add_trace(go.Choropleth(locations=part["iso3"], z=[group] * len(part), text=part["country"], customdata=custom,
                                    colorscale=[[0, colour], [1, colour]], showscale=False, marker_line_color=BORDER,
                                    marker_line_width=0.5, name=f"{name} ({len(part)})", showlegend=True, legendgroup=name,
                                    hovertemplate=hover))
        small = part[part["iso3"].isin(SMALL_STATES)]
        fig.add_trace(go.Scattergeo(locations=small["iso3"], locationmode="ISO-3", text=small["country"],
                                    customdata=list(zip([name] * len(small), small["need_rank"])), mode="markers",
                                    marker=dict(size=8, color=colour, line=dict(color=BORDER, width=1)),
                                    legendgroup=name, showlegend=False, hovertemplate=hover))
    frame_map(fig, REGIONS.get(region))
    styled(fig, height)
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), dragmode=False,
                      legend=dict(orientation="h", yanchor="bottom", y=0.01, xanchor="center", x=0.5,
                                  bgcolor="rgba(255,255,255,0.85)", font=dict(color=INK)))
    return fig


def need_reasons(row, n=2):
    """The figures that raise and lower a country's need score most, in plain words with their values."""
    parts = {col: row[f"part_{col}"] for col in INDICATORS}
    def phrase(col):
        level = "high" if (row[f"part_{col}"] / LOADING_SIGN[col]) > 0 else "low"
        name = LABEL[col] if LABEL[col].startswith("GDP") else LABEL[col][0].lower() + LABEL[col][1:]
        return f"{level} {name} ({fmt(col, row[col])})"
    ups = [c for c, v in sorted(parts.items(), key=lambda kv: -kv[1]) if v > 0.05][:n]
    downs = [c for c, v in sorted(parts.items(), key=lambda kv: kv[1]) if v < -0.05][:n]
    return [phrase(c) for c in ups], [phrase(c) for c in downs]


@st.cache_data
def flag_uris():
    """Each flag as a data URI, so tables can show them without an outside service."""
    import base64
    return {p.stem: "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode() for p in (DATA / "flags").glob("*.png")}


# ---- page style: dark UN-blue banners, a navigation bar with an amber line, and cards. light-dark() picks the light
# or dark colour from the app's colour scheme, so the switch in the menu takes effect at once
def page_style():
    return f"""<style>
[data-testid="stHeader"] {{ background: light-dark(#e6ecdc, #13212c); border-bottom: 3px solid {AMBER}; }}
[class*="st-key-card_"], [data-testid="stMetric"] {{ background: light-dark(#ffffff, #16232e); }}
[data-testid="stMetric"] svg {{ background: transparent !important; }}
[class*="st-key-banner"] {{ background: linear-gradient(100deg, {NAVY} 0%, {DEEP_BLUE} 100%); border-radius: 0.8rem;
                           padding: 1.7rem 2rem 1.6rem 2rem; gap: 0.55rem; }}
[class*="st-key-banner"] h1 {{ color: #ffffff; padding: 0.1rem 0 0.2rem 0; font-size: 2.3rem; line-height: 1.15; }}
[class*="st-key-banner"] p {{ color: #e3eef4; margin: 0; }}
[class*="st-key-banner"] strong {{ color: #f2b25c; }}
[class*="st-key-headline"] {{ padding-top: 1.1rem; }}
[class*="st-key-banner"] [data-testid="stCaptionContainer"] {{ opacity: 1; }}
[class*="st-key-banner"] [data-testid="stCaptionContainer"] p {{ color: #f2b25c; font-weight: 700; letter-spacing: 0.08em; }}
</style>"""


def banner(key, eyebrow, title, subtitle, message=None):
    """Dark blue page header with an amber label, white title, pale subtitle and, optionally, the page's key message."""
    st.html(page_style())
    with st.container(key=f"banner_{key}"):
        st.caption(eyebrow.upper())
        st.title(title, anchor=False)
        st.markdown(subtitle)
        if message:
            with st.container(key=f"headline_{key}"):
                st.markdown(message)

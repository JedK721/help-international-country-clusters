"""Compare two figures: any two of the nine figures against each other for all 167 countries, with one continent or
a few countries picked out, and how closely the two move together."""
import numpy as np
import plotly.graph_objects as go
import streamlit as st

from common import AMBER, CONTINENTS, GREY, INDICATORS, LABEL, PLUM, UN_BLUE, banner, fmt, load, lower, show, styled

d = load()
key, countries = d["key"], d["countries"]
n = len(countries)
NAMES = {LABEL[c]: c for c in INDICATORS}
MONEY = ("income", "gdpp")   # spread over a thousandfold range, so drawn on a log scale
ALL = "No continent"


banner("explore", "Compare two figures", "How do two figures move together?",
       "Pick any two of the nine figures to see every country at once, and how closely one rises or falls with the other. "
       "The link in the address bar keeps the choice, so it can be shared.")

with st.container(horizontal=True, vertical_alignment="bottom"):
    across = st.selectbox("Across", list(NAMES), index=list(NAMES).index("Income per person"), key="across", bind="query-params")
    up = st.selectbox("Up", list(NAMES), index=list(NAMES).index("Child deaths before age 5"), key="up", bind="query-params")
    region = st.selectbox("Pick out a continent", [ALL] + CONTINENTS, key="explore_region")
    labelled = st.multiselect("Name countries", sorted(countries["country"]), default=["South Africa"], key="explore_named")
x, y = NAMES[across], NAMES[up]

# ---- how closely they move together, in words ------------------------------------------------------------------
# correlation as in the group's analysis: on the prepared figures (log scale for the six lopsided ones, then rescaled),
# before Myanmar's correction, so every number matches the correlation heatmap in the notebook
prepared = countries[[f"z_{c}" for c in INDICATORS]].set_axis(list(INDICATORS), axis=1)
links = prepared.corr()
r = links.loc[x, y]
strength = "very closely" if abs(r) >= 0.8 else "closely" if abs(r) >= 0.6 else "loosely" if abs(r) >= 0.3 else "hardly at all"
if x == y:
    message = "Both choices are the same figure. Pick a different one for Up or Across."
elif abs(r) < 0.3:
    message = f"**{across} and {lower(up)} hardly move together** (correlation {r:.2f})."
else:
    direction = "higher" if r > 0 else "lower"
    message = (f"**Countries with higher {lower(across)} tend to have {direction} {lower(up)}.** The two move together {strength} "
               f"(correlation {r:.2f}, where 1 or −1 is a perfect match and 0 is no link, measured as in the group's analysis).")
st.markdown(message.replace("-", "−"))

# ---- the scatter ------------------------------------------------------------------------------------------------
with st.container(border=True, key="card_explore_scatter"):
    st.subheader(f"{up} against {lower(across)}", icon=":material/scatter_plot:")
    picked = countries["continent"] == region
    hover = ("<b>%{text}</b><br>" + f"{across}: " + "%{customdata[0]}<br>" + f"{up}: " + "%{customdata[1]}<extra></extra>")

    def trace(frame, colour, name, size=9, opacity=0.6):
        return go.Scatter(x=frame[x], y=frame[y], mode="markers", text=frame["country"], name=name,
                          customdata=np.column_stack([[fmt(x, v) for v in frame[x]], [fmt(y, v) for v in frame[y]]]),
                          marker=dict(color=colour, size=size, opacity=opacity, line=dict(color="rgba(255,255,255,0.9)", width=1)),
                          hovertemplate=hover)

    fig = go.Figure()
    if region == ALL:
        fig.add_trace(trace(countries, UN_BLUE, "Country"))
    else:
        fig.add_trace(trace(countries[~picked], GREY, "Other countries", opacity=0.45))
        fig.add_trace(trace(countries[picked], AMBER, region, size=10, opacity=0.9))
    named = countries[countries["country"].isin(labelled)]
    if len(named):
        fig.add_trace(go.Scatter(x=named[x], y=named[y], mode="markers+text", text=named["country"], textposition="top center",
                                 textfont=dict(size=12), name="Named", hoverinfo="skip",
                                 marker=dict(color=PLUM, size=13, line=dict(color="rgba(255,255,255,0.9)", width=2))))
    styled(fig, 520)
    money_ticks = [300, 1000, 3000, 10000, 30000, 100000]
    for axis, col, name in ((fig.update_xaxes, x, across), (fig.update_yaxes, y, up)):
        if col in MONEY:
            axis(title=f"{name} ({INDICATORS[col][1]}, log scale)", type="log", tickvals=money_ticks,
                 ticktext=[f"${t:,}" for t in money_ticks])
        else:
            axis(title=f"{name} ({INDICATORS[col][1]})")
    show(fig, key="explore_scatter", alt=f"Scatter chart of {lower(up)} against {lower(across)} for all {n} countries.")
    notes = ["Each dot is a country. Hover over a dot for its figures."]
    if x in MONEY or y in MONEY:
        notes.append("Money is drawn on a log scale, where the same distance always means the same multiple (\\$1,000 to \\$10,000 "
                     "is as far as \\$10,000 to \\$100,000), because the richest country "
                     f"earns about {key['highest_income'] / key['lowest_income'] // 10 * 10:.0f} times the poorest.")
    if {"exports", "imports"} & {x, y}:
        notes.append(f"Myanmar's exports and imports are shown as recorded, about {key['fix_factor']} times too small.")
    st.caption(" ".join(notes))

# ---- every pair at once ----------------------------------------------------------------------------------------
with st.expander("Which figures move together most?", icon=":material/grid_on:"):
    pairs = [(links.loc[a, b], LABEL[a], LABEL[b]) for i, a in enumerate(INDICATORS) for b in list(INDICATORS)[i + 1:]]
    pairs.sort(key=lambda p: -abs(p[0]))
    st.dataframe({"First figure": [p[1] for p in pairs], "Second figure": [p[2] for p in pairs],
                  "Correlation": [round(p[0], 2) for p in pairs]},
                 hide_index=True, width="stretch", height=380, alt="Every pair of figures, sorted by how closely they move together.",
                 column_config={"Correlation": st.column_config.ProgressColumn("Correlation", format="%.2f",
                                                                                    min_value=-1, max_value=1)})
    st.caption("All 36 pairs, strongest first, the same values as the correlation heatmap in the group's analysis. "
               "Negative means one falls as the other rises.")

"""Data checks: what was checked before any score was worked out, and every value far from the average, with what the
group decided about it."""
import plotly.graph_objects as go
import streamlit as st

from common import AMBER, GREY, INDICATORS, LABEL, PLUM, banner, flag_uris, fmt, load, show, styled

d = load()
key, countries = d["key"], d["countries"]
far = d["extremes"]
n = len(countries)
real = far[far["verdict"].str.startswith("Real")]
errors = far[~far["verdict"].str.startswith("Real")]

banner("checks", "Data checks", "Can the figures be trusted?",
       "What was checked before any score was worked out, and every value far enough from the rest to be worth a second look.",
       f"**Only one country's figures were wrong.** Of the {len(far)} values more than 3 standard deviations from the average, "
       f"{len(real)} are real and were kept. The other {len(errors)} are Myanmar's exports and imports, a recording error that was "
       "corrected.")

# ---- the basic checks -----------------------------------------------------------------------------------------------
with st.container(horizontal=True):
    for label, value, note in [
        ("Missing values", key["missing_values"], "nothing filled in"),
        ("Repeated rows", key["duplicate_rows"], "nothing removed"),
        ("Countries listed twice", key["duplicate_countries"], "nothing removed"),
        ("Countries with falling prices", key["negative_inflation"], f"lowest {key['lowest_inflation']:.2f}% a year".replace("-", "−")),
        ("Values far from the rest", key["extremes_before"], f"{len(real)} real, {len(errors)} corrected"),
    ]:
        st.metric(label, value, note, delta_color="off", delta_arrow="off", border=True, height=130)
st.caption("Falling prices (negative inflation) were shifted up before the log scale, which cannot take negative values. "
           "Values far from the rest are those more than 3 standard deviations from the average.")

with st.container(border=True, key="card_checks_far"):
    st.subheader("Values far from the rest", icon=":material/crisis_alert:")
    shown = far.assign(flag=far["iso2"].map(flag_uris()),
                       figure=far["column"].map(LABEL),
                       value=[fmt(c, v) for c, v in zip(far["column"], far["recorded"])],
                       z=far["z"].round(2),
                       decision=[v if v.startswith("Real") else f"Recording error, now {a:.2f}".replace("-", "−")
                                 for v, a in zip(far["verdict"], far["z_after"])])
    st.dataframe(shown[["flag", "country", "figure", "value", "z", "decision"]], hide_index=True, width="stretch",
                 height="content", alt="Every value more than 3 standard deviations from the average, and the decision on it.",
                 column_config={"flag": st.column_config.ImageColumn("Flag", width="small"),
                                "country": st.column_config.TextColumn("Country"),
                                "figure": st.column_config.TextColumn("Figure"),
                                "value": st.column_config.TextColumn("Recorded value"),
                                "z": st.column_config.NumberColumn("Distance from average", format="%.2f",
                                                                   help="In standard deviations, before Myanmar's correction"),
                                "decision": st.column_config.TextColumn("Decision")})
    st.caption("Distance from the average is measured after the log scale and rescaling, in standard deviations. "
               "Most countries sit within 2. Real extremes stay in the data, because removing them would remove the very "
               "countries with the most need, such as Haiti.")

# ---- every country on every figure -------------------------------------------------------------------------------
with st.container(border=True, key="card_checks_strips"):
    st.subheader("How far each country sits from the average", icon=":material/linear_scale:")
    st.caption("Each grey dot is a country, before Myanmar's correction. Dashed lines mark 3 standard deviations either side. "
               "Amber dots are real extremes and plum dots are the recording error.")
    order = list(INDICATORS)
    rows = {c: len(order) - 1 - i for i, c in enumerate(order)}
    fig = go.Figure()
    for col in order:
        fig.add_trace(go.Scatter(x=countries[f"z_{col}"], y=[rows[col]] * n, mode="markers", text=countries["country"],
                                 customdata=[fmt(col, v) for v in countries[col]], showlegend=False,
                                 marker=dict(color=GREY, size=7, opacity=0.45),
                                 hovertemplate="%{text}: %{customdata} (%{x:.2f})<extra></extra>"))
    for subset, colour, name in [(real, AMBER, "Real extreme, kept"), (errors, PLUM, "Recording error, corrected")]:
        fig.add_trace(go.Scatter(x=subset["z"], y=subset["column"].map(rows), mode="markers+text", text=subset["country"],
                                 textposition="top center", textfont=dict(size=11), name=name,
                                 marker=dict(color=colour, size=13, line=dict(color="rgba(255,255,255,0.9)", width=2)),
                                 hovertemplate="%{text}: %{x:.2f}<extra></extra>"))
    for edge in (-3, 3):
        fig.add_vline(x=edge, line_color=GREY, line_dash="dash", line_width=1)
    styled(fig, 520)
    fig.update_xaxes(title="Distance from the average (standard deviations)", zeroline=True, range=[-7.5, 5])
    fig.update_yaxes(tickvals=list(rows.values()), ticktext=[LABEL[c] for c in order], range=[-0.7, len(order) - 0.2],
                     showgrid=False, zeroline=False)
    show(fig, key="checks_strips", alt="Every country's distance from the average on each of the nine figures, with the extremes marked.")

"""Look up a country: its flag, what raises or lowers its need score, its nine figures against the other 166 and against
a second country, its place on the two summary scores, and every country ranked by need score."""
import plotly.graph_objects as go
import streamlit as st

from common import (AMBER, GREY, GROUP_NAMES, INDICATORS, LABEL, PLUM, UN_BLUE, banner, flag_path, flag_uris, fmt, load,
                    lower, need_reasons, ordinal, show, styled)

d = load()
key, countries = d["key"], d["countries"]
n = len(countries)
MEDIAN = "The median country"


def upper_first(text):
    return text[0].upper() + text[1:]

banner("country", "Look up a country", "How does one country compare?",
       "Pick a country to see what drives its need score, how its nine figures compare with the rest, and how it "
       "compares with a second country. Clicking a country on the overview map opens it here.")

names = sorted(countries["country"])
# a country clicked on the overview map opens here; otherwise the choice comes from the link (?country=Haiti&compare=Niger)
if "focus_country" in st.session_state:
    st.session_state["country"] = st.session_state.pop("focus_country")
pick, other = st.columns(2)
chosen = pick.selectbox("Country", names, index=names.index("South Africa"), key="country", bind="query-params")
compare = other.selectbox("Compare with", [MEDIAN] + [c for c in names if c != chosen], key="compare", bind="query-params")
st.caption("The page link includes the countries chosen, so copying it from the address bar shares this view.")
by_name = countries.set_index("country")
row = by_name.loc[chosen]
median = countries[list(INDICATORS)].median()
ref = median if compare == MEDIAN else by_name.loc[compare]

# ---- the country at a glance ------------------------------------------------------------------------------------
with st.container(border=True, key="card_country_head"):
    flag, text = st.columns([1, 6], vertical_alignment="center")
    flag.image(str(flag_path(row["iso2"])), width=140)
    with text:
        st.subheader(chosen, anchor=False)
        rank = int(row["need_rank"])
        side = "above" if row["need_score"] > 0 else "below"
        st.markdown(f"**{ordinal(rank)} of {n}** on the need score ({row['need_score']:.2f}, {side} the average country's 0). "
                    "1st is the highest need.")
        ups, downs = need_reasons(row)
        if ups:
            st.markdown(f"**What raises its need score.** {upper_first(' and '.join(ups))}.")
        if downs:
            st.markdown(f"**What lowers it.** {upper_first(' and '.join(downs))}.")
        group, check = int(row["km_group"]), int(row["hc_group"])
        second = ("Hierarchical clustering agrees." if group == check
                  else f"Hierarchical clustering puts it in {lower(GROUP_NAMES[check])} instead.")
        edge = " It sits on the border between two groups." if row["km_silhouette"] < 0 else ""
        st.markdown(f"**Group.** {GROUP_NAMES[group]}, from K-means. {second}{edge}")
    if chosen == "Myanmar" or compare == "Myanmar":
        m = by_name.loc["Myanmar"]
        st.info(f"Myanmar's recorded exports ({m['exports']:.2f}% of GDP) and imports ({m['imports']:.2f}%) are about "
                f"{key['fix_factor']} times too small, because trade was converted at the old official exchange rate. "
                f"The need score uses the corrected figures, {m['exports_corrected']:.1f}% and {m['imports_corrected']:.1f}%. "
                "The figures below are as recorded.", icon=":material/info:")

# ---- the five figures that drive need, against the comparison -----------------------------------------------------
NEED_COLS = ["child_mort", "life_expec", "total_fer", "income", "gdpp"]
against = "median country" if compare == MEDIAN else compare
with st.container(horizontal=True):
    for col in NEED_COLS:
        st.metric(LABEL[col], fmt(col, row[col]), f"{against} {fmt(col, ref[col])}", delta_color="off", delta_arrow="off",
                  border=True, height=140)

# ---- where the countries sit on each figure -------------------------------------------------------------------------
with st.container(border=True, key="card_country_strips"):
    st.subheader("Where it sits among all the countries", icon=":material/linear_scale:")
    second = "" if compare == MEDIAN else f", and the plum dot is {compare}"
    st.caption("Each grey dot is a country, placed by the share of countries with a lower value. "
               f"The amber dot is {chosen}{second}. The first five figures make up most of the need score, "
               "and the last four describe the economy rather than need.")
    order = list(INDICATORS)
    rows = {col: len(order) - 1 - i for i, col in enumerate(order)}   # first figure at the top
    fig = go.Figure()
    for col in order:
        pct = countries[col].rank(pct=True, method="average") * 100
        fig.add_trace(go.Scatter(x=pct, y=[rows[col]] * n, mode="markers", text=countries["country"],
                                 customdata=[fmt(col, v) for v in countries[col]],
                                 marker=dict(color=GREY, size=7, opacity=0.45), showlegend=False,
                                 hovertemplate="%{text}: %{customdata}<extra></extra>"))
        marks = [(chosen, AMBER, "top center")] + ([] if compare == MEDIAN else [(compare, PLUM, "bottom center")])
        for name, colour, place in marks:
            value = by_name.loc[name, col]
            me = pct[countries["country"] == name].iloc[0]
            fig.add_trace(go.Scatter(x=[me], y=[rows[col]], mode="markers+text", text=[fmt(col, value)],
                                     textposition=place, textfont=dict(size=12),
                                     marker=dict(color=colour, size=15, line=dict(color="rgba(255,255,255,0.9)", width=2)), showlegend=False,
                                     hovertemplate=f"{name}: {fmt(col, value)}, higher than {me:.0f}% of countries<extra></extra>"))
    styled(fig, 560)
    fig.update_xaxes(title="Share of countries with a lower value (%)", range=[-3, 103], dtick=25)
    fig.update_yaxes(tickvals=list(rows.values()), ticktext=[f"{LABEL[c]} ({INDICATORS[c][1]})" for c in order],
                     range=[-0.7, len(order) - 0.3], showgrid=False, zeroline=False)
    fig.add_hline(y=rows["gdpp"] - 0.5, line_color=GREY, line_dash="dot")   # between the five need figures and the four economy figures
    show(fig, key="country_strips", alt=f"Where {chosen} sits among the {n} countries on each of the nine figures.")

# ---- side by side, and on the two summary scores -------------------------------------------------------------------
left, right = st.columns([1, 1])
with left.container(border=True, key="card_country_table"):
    st.subheader("Side by side", icon=":material/compare_arrows:")
    table = {"Figure": [LABEL[c] for c in order] + ["Need score", "Need score rank"],
             chosen: [fmt(c, row[c]) for c in order] + [f"{row['need_score']:.2f}", f"{rank} of {n}"]}
    if compare == MEDIAN:
        table[MEDIAN] = [fmt(c, ref[c]) for c in order] + ["", ""]
    else:
        table[compare] = [fmt(c, ref[c]) for c in order] + [f"{ref['need_score']:.2f}", f"{int(ref['need_rank'])} of {n}"]
    st.dataframe(table, hide_index=True, width="stretch", height="content", alt=f"{chosen} and {compare} side by side.")

with right.container(border=True, key="card_country_scatter"):
    st.subheader("On the need score and the trade score", icon=":material/scatter_plot:")
    st.caption("Every country on the two main summary scores. Right means more need, up means more trade.")
    marked = [chosen] + ([] if compare == MEDIAN else [compare])
    others = countries[~countries["country"].isin(marked)]
    scatter = go.Figure()
    scatter.add_trace(go.Scatter(x=others["need_score"], y=others["trade_score"], mode="markers", text=others["country"],
                                 marker=dict(color=UN_BLUE, size=9, opacity=0.55, line=dict(color="rgba(255,255,255,0.9)", width=1)),
                                 name="Other countries", hovertemplate="%{text}<extra></extra>"))
    for name, colour in zip(marked, [AMBER, PLUM]):
        r = by_name.loc[name]
        scatter.add_trace(go.Scatter(x=[r["need_score"]], y=[r["trade_score"]], mode="markers+text", text=[name],
                                     textposition="top center", textfont=dict(size=13),
                                     marker=dict(color=colour, size=16, line=dict(color="rgba(255,255,255,0.9)", width=2)), name=name,
                                     hovertemplate=f"{name}<extra></extra>"))
    styled(scatter, 430)
    scatter.update_xaxes(title=f"Need score ({key['pc1_share'] * 100:.0f}% of the differences)", zeroline=True)
    scatter.update_yaxes(title=f"Trade score ({key['pc2_share'] * 100:.0f}%)", zeroline=True)
    show(scatter, key="country_scatter", alt=f"Every country on the need score and the trade score, with {chosen} marked.")

# ---- every country, ranked --------------------------------------------------------------------------------------
with st.container(border=True, key="card_country_ranked"):
    head, button = st.columns([4, 1], vertical_alignment="bottom")
    head.subheader(f"All {n} countries, ranked by need score", icon=":material/format_list_numbered:")
    ranked = countries.sort_values("need_rank")
    download = ranked[["need_rank", "country", "need_score", "trade_score"] + order].rename(
        columns={"need_rank": "need score rank", "need_score": "need score", "trade_score": "trade score"})
    button.download_button("Download as CSV", download.to_csv(index=False), "countries_by_need_score.csv", "text/csv",
                           icon=":material/download:", width="stretch")
    uris = flag_uris()
    shown = ranked.assign(flag=ranked["iso2"].map(uris))[["need_rank", "flag", "country", "need_score"] + NEED_COLS]
    st.dataframe(shown, hide_index=True, width="stretch", height=420, alt=f"All {n} countries ranked by need score.", column_config={
        "need_rank": st.column_config.NumberColumn("Rank", width="small"),
        "flag": st.column_config.ImageColumn("", width="small"),
        "country": st.column_config.TextColumn("Country"),
        "need_score": st.column_config.ProgressColumn("Need score", format="%.2f", min_value=float(countries["need_score"].min()),
                                                      max_value=float(countries["need_score"].max()), color=AMBER),
        "child_mort": st.column_config.NumberColumn("Child deaths per 1,000", format="%.1f"),
        "life_expec": st.column_config.NumberColumn("Life expectancy (years)", format="%.1f"),
        "total_fer": st.column_config.NumberColumn("Children per woman", format="%.2f"),
        "income": st.column_config.NumberColumn("Income per person ($)", format="localized"),
        "gdpp": st.column_config.NumberColumn("GDP per person ($)", format="localized"),
    })
    st.caption("Rank 1 is the highest need score. The download has all nine figures as recorded, with Myanmar's trade before "
               "the correction.")

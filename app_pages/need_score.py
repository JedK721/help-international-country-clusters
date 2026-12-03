"""How we measured need: the Myanmar correction, the preparation steps, the summary scores (PCA) and how many groups the
countries fall into (K-means elbow and silhouette)."""
import plotly.graph_objects as go
import streamlit as st

from common import AMBER, DIVERGING, GREY, LABEL, NAVY, UN_BLUE, banner, load, show, styled

d = load()
key, countries, variance, loadings, groups = d["key"], d["countries"], d["variance"], d["loadings"], d["groups"]

banner("need", "Method", "How we measured need",
       "Nine figures are too many to compare by eye, and several of them say the same thing. "
       "This page shows how they were cleaned, how they were boiled down to a need score, and how many groups the countries "
       "fall into.",
       f"**One score does most of the work.** The need score alone captures {key['pc1_share'] * 100:.0f}% of the differences "
       f"between countries, and three summary scores together capture {key['first_three_share'] * 100:.0f}%.")

# ---- the steps ----------------------------------------------------------------------------------------------------
left, right = st.columns(2)
with left.container(border=True, key="card_need_steps"):
    st.subheader("From nine figures to one score", icon=":material/route:")
    st.markdown(
        "1. **Check the data.** No gaps, no repeated rows and no country listed twice.\n"
        f"2. **Correct one recording error.** Myanmar's trade figures are about {key['fix_factor']} times too small (see the right).\n"
        "3. **Even out the lopsided figures.** Child deaths, income, GDP, inflation, exports and imports are bunched up with a "
        "few huge values, so each was put on a log scale, where every step is a multiplication rather than an addition. "
        "Inflation was shifted first so that none of its values were negative.\n"
        "4. **Put every figure on the same footing.** Each figure was rescaled so that the average country is 0 and a typical "
        "distance from the average is 1. Otherwise figures with big numbers, like income, would count for more.\n"
        "5. **Combine figures that move together.** Principal component analysis (PCA) finds the directions in which countries "
        "differ most. The first is the need score and the second is the trade score.")

with right.container(border=True, key="card_need_myanmar"):
    st.subheader("Myanmar's trade figures", icon=":material/currency_exchange:")
    m = countries.set_index("country").loc["Myanmar"]
    st.markdown(
        f"Myanmar's recorded exports are **{m['exports']:.2f}%** of GDP and its imports **{m['imports']:.2f}%**, while no other "
        f"country's exports sit below {countries.loc[countries['country'] != 'Myanmar', 'exports'].min():.1f}%. Until 2012 Myanmar "
        "converted trade at an official rate of about 6 kyat to the dollar, while the market rate was 700 to 1,200, "
        f"so its trade looks far smaller than it was.\n\n"
        f"Both figures were multiplied by {key['fix_factor']}, the middle of that range, giving "
        f"**{m['exports_corrected']:.1f}%** and **{m['imports_corrected']:.1f}%**. Myanmar stays in the data, because its "
        "other figures look real.")

# ---- how much each summary score captures ------------------------------------------------------------------------
with st.container(border=True, key="card_need_variance"):
    st.subheader("How much each summary score captures", icon=":material/stacked_bar_chart:")
    st.caption("Bars: the share of the differences between countries that each summary score captures. "
               "Line: the running total. Dashed lines at 80% and 90%.")
    labels = [f"{c}" for c in variance["component"]]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=labels, y=variance["share"] * 100, marker_color=UN_BLUE, name="Each summary score",
                         text=(variance["share"] * 100).round(0).astype(int).astype(str) + "%", textposition="outside",
                         hovertemplate="%{x}: %{y:.1f}%<extra></extra>"))
    fig.add_trace(go.Scatter(x=labels, y=variance["running_total"] * 100, mode="lines+markers", line=dict(color=AMBER, width=2.5),
                             marker=dict(size=8), name="Running total", hovertemplate="Up to %{x}: %{y:.1f}%<extra></extra>"))
    for level in (80, 90):
        fig.add_hline(y=level, line_color=GREY, line_dash="dash", line_width=1)
    styled(fig, 360)
    fig.update_yaxes(title="Share of the differences (%)", range=[0, 105])
    fig.update_xaxes(title="Summary score (PC1 is the need score, PC2 the trade score)")
    show(fig, key="need_variance")

# ---- what each score is made of ----------------------------------------------------------------------------------
with st.container(border=True, key="card_need_weights"):
    st.subheader("What the need score and the trade score are made of", icon=":material/grid_on:")
    st.caption("Weights between −1 and 1. Amber raises the score, blue lowers it, and pale means the figure hardly counts. "
               "The need score rises with child deaths and children per woman, and falls with income, GDP and life expectancy. "
               "The trade score is mostly imports and exports.")
    two = loadings.loc[["PC1", "PC2"], list(LABEL)]   # need figures first, in the same order as everywhere else
    heat = go.Figure(go.Heatmap(z=two.values, x=[LABEL[c] for c in two.columns], y=["Need score (PC1)", "Trade score (PC2)"],
                                colorscale=DIVERGING, zmin=-1, zmax=1, zmid=0, text=[[f"{v:.2f}".replace("-", "−") for v in r] for r in two.values],
                                texttemplate="%{text}", textfont=dict(size=13, color=NAVY), xgap=2, ygap=2,
                                colorbar=dict(thickness=12, len=0.9), hovertemplate="%{y}, %{x}: %{z:.2f}<extra></extra>"))
    styled(heat, 260)
    heat.update_yaxes(autorange="reversed")
    show(heat, key="need_weights")

# ---- how many groups ---------------------------------------------------------------------------------------------
with st.container(border=True, key="card_need_groups"):
    st.subheader("How many groups do the countries fall into?", icon=":material/workspaces:")
    st.caption("K-means sorts the countries into a chosen number of groups of similar countries, using the same prepared "
               "figures as the need score. It was run once for every number from 2 to 10. Left, how spread out the countries are inside their groups, "
               "where lower is tighter. Right, how clearly the groups are separated, where higher is better. "
               "Two and three groups are marked in amber.")
    best = groups.loc[groups["silhouette"].idxmax()]
    WORDS = {2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six", 7: "Seven", 8: "Eight", 9: "Nine", 10: "Ten"}
    drop = -groups.set_index("k")["inertia"].diff()   # how much each extra group tightens the groups
    marked = groups["k"].isin([2, 3])
    left, right = st.columns(2)
    for column, col, title, label, fmt_value in [
        (left, "inertia", "Spread inside the groups", "groups_spread", ".1f"),
        (right, "silhouette", "Separation score", "groups_separation", ".3f"),
    ]:
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=groups["k"], y=groups[col], mode="lines+markers", line=dict(color=UN_BLUE, width=2),
                                 marker=dict(size=8, color=UN_BLUE), showlegend=False,
                                 hovertemplate="%{x} groups: %{y:" + fmt_value + "}<extra></extra>"))
        fig.add_trace(go.Scatter(x=groups.loc[marked, "k"], y=groups.loc[marked, col], mode="markers+text",
                                 text=[format(v, fmt_value) for v in groups.loc[marked, col]], textposition="top right",
                                 marker=dict(size=12, color=AMBER, line=dict(color="rgba(255,255,255,0.9)", width=2)),
                                 showlegend=False, hoverinfo="skip"))
        styled(fig, 320)
        fig.update_xaxes(title="Number of groups", dtick=1)
        low = 0 if col == "silhouette" else groups[col].min() * 0.9
        fig.update_yaxes(title=title, range=[low, groups[col].max() * 1.12])
        with column:
            show(fig, key=label, alt=f"{title}, for 2 to 10 groups.")
    st.markdown(
        f"**{WORDS[int(best['k'])]} groups are the most clearly separated** (a score of {best['silhouette']:.3f}, where 1 means "
        "perfectly separated and 0 means the groups run into each other). A third group still makes the groups much tighter, "
        f"cutting the spread by {drop[3]:.0f}, but a fourth cuts it by only {drop[4]:.0f} and a fifth by {drop[5]:.0f}. "
        f"{WORDS[key['k']]} groups were chosen, and they are shown on the Groups of countries page.")

"""Overview: the headline numbers, the world map with the highest need scores outlined, a card for a clicked country,
what the need score is made of, and plain-language explanations."""
import numpy as np
import plotly.graph_objects as go
import streamlit as st

from common import (AMBER, CONTINENTS, INDICATORS, LABEL, MISSING_EXAMPLES, REGIONS, UN_BLUE, banner, flag_path, flag_uris, fmt,
                    load, need_reasons, ordinal, show, styled, world_map)

d = load()
key, countries = d["key"], d["countries"].copy()
loadings = d["loadings"]
n = len(countries)

top = ", ".join(key["top_need"][:-1]) + " and " + key["top_need"][-1]
top_20 = countries.nsmallest(20, "need_rank")["continent"].value_counts()
banner("overview", "Overview", "Which countries need help most?",
       "Nine health and economic figures for each country, from HELP International's country data on Kaggle. "
       "The figures are one snapshot, and the source gives no year.",
       f"**The highest need is in {top_20.index[0]}.** {top_20.iloc[0]} of the 20 highest need scores are in {top_20.index[0]}. "
       f"The five highest are {top}" + ("" if top.endswith(".") else "."))

# ---- KPI strip ------------------------------------------------------------------------------------------------
with st.container(horizontal=True):
    st.metric("Countries in the data", key["countries"], "nine figures each", delta_color="off", delta_arrow="off",
              border=True, height=150, help="Countries missing from the data show grey on the map.")
    st.metric(f"Highest child deaths, {key['highest_child_mort_country']}", f"{key['highest_child_mort']:.0f} per 1,000",
              f"lowest {key['lowest_child_mort']:.1f}, {key['lowest_child_mort_country']}", delta_color="off", delta_arrow="off",
              border=True, height=150, help="Children who die before their fifth birthday, per 1,000 born.")
    st.metric(f"Lowest income, {key['lowest_income_country']}", f"${key['lowest_income']:,.0f}",
              f"highest ${key['highest_income']:,.0f}, {key['highest_income_country']}", delta_color="off", delta_arrow="off",
              border=True, height=150, help="Net income per person.")
    st.metric("Differences captured by the need score", f"{key['pc1_share'] * 100:.0f}%",
              f"{key['first_three_share'] * 100:.0f}% with the first three summary scores", delta_color="off", delta_arrow="off",
              border=True, height=150, help="The need score is the first principal component. 'How we measured need' explains it.")

# ---- the world map and the highest need scores ---------------------------------------------------------------------
MAP_VIEWS = {"Need score": "need_score", "Child deaths": "child_mort", "Life expectancy": "life_expec",
             "Income per person": "income", "Children per woman": "total_fer"}
with st.container(border=True, key="card_overview_map"):
    st.subheader("Where the need is", icon=":material/public:")
    view = st.segmented_control("Colour the map by", list(MAP_VIEWS), default="Need score", key="map_view") or "Need score"
    first, second = st.columns([3, 1], vertical_alignment="bottom")
    region = first.segmented_control("Zoom to", list(REGIONS), default="World", key="map_region") or "World"
    # the outline and the list follow the zoom, so a continent shows its own highest need scores
    pool = countries if region == "World" else countries[countries["continent"] == region]
    where = "" if region == "World" else f" in {region}"
    most = min(30, len(pool))
    st.session_state.setdefault("map_top_n", 15)
    st.session_state["map_top_n"] = min(st.session_state["map_top_n"], most)
    top_n = second.slider(f"Outline the highest need scores{where}", 0, most, key="map_top_n")
    col = MAP_VIEWS[view]
    countries["Need score"] = countries["need_score"].round(2).astype(str) + " (" + countries["need_rank"].map(ordinal) + f" of {n})"
    for c in ("child_mort", "life_expec", "income", "total_fer"):
        countries[LABEL[c]] = [fmt(c, v) for v in countries[c]]
    hover = ["Need score", "Child deaths before age 5", "Life expectancy", "Income per person", "Children per woman"]
    ranked = pool.sort_values("need_score", ascending=False)
    outline = ranked["iso3"].head(top_n).tolist()

    if col == "need_score":
        fig = world_map(countries, "need_score", "Need score (darker means more need, 0 is the average country)", hover, region, outline)
        note = "Darker means more need."
    elif col == "income":
        ticks = [1000, 3000, 10000, 30000, 100000]
        countries["log_income"] = np.log10(countries["income"])
        fig = world_map(countries, "log_income", "Income per person in dollars (darker means lower, log scale)", hover, region,
                        outline, tickvals=np.log10(ticks).tolist(), ticktext=[f"{t:,}" for t in ticks], reverse=True)
        times = int(key["highest_income"] / key["lowest_income"] // 100 * 100)
        note = f"Darker means lower income. The colours follow a log scale, because the richest country earns more than {times} times the poorest."
    else:
        name, unit, more_need = INDICATORS[col]
        lower = more_need == "low"
        fig = world_map(countries, col, f"{name}, {unit} (darker means {'lower' if lower else 'higher'})", hover, region,
                        outline, reverse=lower)
        note = "Darker means more need."

    left, right = st.columns([5, 2], gap="medium")
    with left:
        event = st.plotly_chart(fig, width="stretch", config={"displayModeBar": False, "scrollZoom": False},
                                key="overview_map", on_select="rerun", selection_mode="points",
                                alt=f"World map coloured by {view.lower()}. The table below the map lists the same values.")
    with right:
        if top_n:
            st.markdown(f"**The {top_n} highest need scores{where}**")
            shown = ranked.head(top_n).iloc[::-1]
            # amber above the average country (0), UN blue below it
            bars = go.Figure(go.Bar(x=shown["need_score"], y=shown["country"], orientation="h",
                                    marker_color=[AMBER if v > 0 else UN_BLUE for v in shown["need_score"]],
                                    text=[f"{v:.1f}".replace("-", "−") for v in shown["need_score"]], textposition="outside", cliponaxis=False,
                                    hovertemplate="%{y}: %{x:.2f}<extra></extra>"))
            styled(bars, max(220, 26 * top_n + 60))
            low = min(0, shown["need_score"].min() * 1.25)   # some continents' highest scores are below average
            bars.update_xaxes(title="Need score", range=[low, max(ranked["need_score"].max(), 0) * 1.18 + 0.3])
            bars.update_yaxes(tickfont=dict(size=12))
            show(bars, key="overview_top", alt=f"Bar chart of the {top_n} highest need scores{where}.")
        else:
            st.caption("Move the slider to outline and list the countries with the highest need scores.")
    outline_text = f"The {top_n} highest need scores{where} are outlined. " if top_n else ""
    if top_n and (ranked["need_score"].head(top_n) <= 0).any():
        outline_text += "In the list, blue bars are below the average country (0) and amber bars above it. "
    st.caption(f"{note} {outline_text}Dots mark small countries that are hard to see at this size. Grey countries are not in "
               f"the data, for example {', '.join(MISSING_EXAMPLES[:-1])} and {MISSING_EXAMPLES[-1]}. "
               "Hover over a country for its figures, or click it to open its card below.")

    # the same values as a table, for anyone who cannot read the colours, sorted with the most need first
    with st.expander(f"Show the map as a table ({len(pool)} countries{where})", icon=":material/table_rows:"):
        most_need_first = col == "need_score" or INDICATORS[col][2] == "high"
        listed = pool.sort_values(col, ascending=not most_need_first)
        listed = listed.assign(flag=listed["iso2"].map(flag_uris()))
        columns = ["need_rank", "flag", "country", "continent"] + ([] if col == "need_score" else [col]) + ["need_score"]
        config = {"need_rank": st.column_config.NumberColumn("Need rank", width="small", help=f"1st is the highest need of all {n}"),
                  "flag": st.column_config.ImageColumn("Flag", width="small"),
                  "country": st.column_config.TextColumn("Country"),
                  "continent": st.column_config.TextColumn("Continent"),
                  "need_score": st.column_config.NumberColumn("Need score", format="%.2f")}
        if col != "need_score":
            config[col] = st.column_config.NumberColumn(f"{LABEL[col]} ({INDICATORS[col][1]})",
                                                        format="localized" if col == "income" else "%.1f")
        st.dataframe(listed[columns], hide_index=True, width="stretch", height=380, column_config=config,
                     alt=f"Table of the countries on the map{where}, sorted by {view.lower()} with the most need first.")

# ---- the clicked country's card ---------------------------------------------------------------------------------
points = event.selection.points if event and event.selection else []
clicked = next((p.get("location") for p in points if p.get("location")), None)
if clicked in set(countries["iso3"]):
    row = countries.set_index("iso3").loc[clicked]
    st.session_state["focus_country"] = row["country"]
    with st.container(border=True, key="card_overview_country"):
        flag, text = st.columns([1, 7], vertical_alignment="center")
        flag.image(str(flag_path(row["iso2"])), width=110)
        with text:
            st.subheader(row["country"], anchor=False)
            ups, downs = need_reasons(row)
            st.markdown(f"**{ordinal(int(row['need_rank']))} of {n}** on the need score ({row['need_score']:.2f}). "
                        + (f"Raised by {' and '.join(ups)}. " if ups else "")
                        + (f"Lowered by {' and '.join(downs)}." if downs else ""))
            st.page_link("app_pages/country.py", label=f"Open the full profile of {row['country']}", icon=":material/arrow_forward:")

# ---- need by continent -------------------------------------------------------------------------------------------
with st.container(border=True, key="card_overview_continents"):
    st.subheader("Need by continent", icon=":material/travel_explore:")
    medians = countries.groupby("continent")["need_score"].median().reindex(CONTINENTS).sort_values()
    counts = countries["continent"].value_counts()
    rows = {c: i for i, c in enumerate(medians.index)}   # highest median at the top
    highest, second_highest, lowest = medians.index[-1], medians.index[-2], medians.index[0]
    all_below = [c for c in CONTINENTS if countries.loc[countries["continent"] == c, "need_score"].max() < 0]
    below_text = "".join(f" Every country in {c} scores below 0, the average." for c in all_below)
    st.caption(f"Each dot is a country and the amber line is the continent's median, the middle country. "
               f"{highest} has the highest median ({medians[highest]:.1f}), above {second_highest} "
               f"({medians[second_highest]:.1f}). "
               f"{lowest} has the lowest ({medians[lowest]:.1f}).{below_text}".replace("-", "−"))
    rng = np.random.default_rng(42)   # a small fixed up-and-down spread, so countries with similar scores do not hide each other
    spread = rng.uniform(-0.22, 0.22, len(countries))
    cont = go.Figure()
    cont.add_trace(go.Scatter(x=countries["need_score"], y=countries["continent"].map(rows) + spread, mode="markers",
                              text=countries["country"], customdata=countries["need_rank"].map(ordinal),
                              marker=dict(color=UN_BLUE, size=9, opacity=0.6, line=dict(color="rgba(255,255,255,0.9)", width=1)),
                              name="Country", hovertemplate="%{text}: %{x:.2f} (%{customdata} of " + str(n) + ")<extra></extra>"))
    cont.add_trace(go.Scatter(x=medians.values, y=[rows[c] for c in medians.index], mode="markers",
                              marker=dict(symbol="line-ns", size=34, line=dict(color=AMBER, width=4)), name="Median",
                              hovertemplate="Median: %{x:.2f}<extra></extra>"))
    styled(cont, 380)
    cont.update_yaxes(tickvals=list(rows.values()), ticktext=[f"{c} ({counts[c]})" for c in medians.index], range=[-0.6, 5.6],
                      showgrid=False, zeroline=False)
    cont.update_xaxes(title="Need score (0 is the average country, right means more need)", zeroline=True, zerolinewidth=2)
    show(cont, key="overview_continents", alt="Dot chart of every country's need score, grouped by continent, with each continent's median.")

# ---- what the score is made of, and how to read it -----------------------------------------------------------------
left, right = st.columns([3, 2])
with left.container(border=True, key="card_overview_weights"):
    st.subheader("What raises the need score", icon=":material/tune:")
    st.caption("How much each figure counts towards the score. Amber pushes the score up (more need), blue pulls it down.")
    w = loadings.loc["PC1"].sort_values()
    weights = go.Figure(go.Bar(x=w.values, y=[LABEL[c] for c in w.index], orientation="h",
                               marker_color=[AMBER if v > 0 else UN_BLUE for v in w.values],
                               text=[f"{v:+.2f}".replace("-", "−") for v in w.values], textposition="outside", cliponaxis=False,
                               hovertemplate="%{y}: %{x:.2f}<extra></extra>"))
    styled(weights, 340)
    weights.update_xaxes(title="Weight in the need score", range=[-0.6, 0.6], zeroline=True, zerolinewidth=2)
    show(weights, key="overview_weights", alt="Bar chart of how much each figure counts towards the need score.")

with right.container(border=True, key="card_overview_help"):
    st.subheader("How to read this", icon=":material/help:")
    with st.expander("What is the need score?"):
        st.markdown("One number per country that sums up the figures that move together: child deaths, children per woman, "
                    "income, GDP and life expectancy. 0 is the average country, above 0 means more need than average, below 0 less.")
    with st.expander("How reliable is this?"):
        st.markdown("The figures are one snapshot with no year, so a country may have changed since. The score ranks countries "
                    "against each other. It is not a measure of how much aid a country needs. It also ignores population, "
                    "so a small island and a large country count the same. Myanmar's trade figures were corrected "
                    "before the score was worked out.")
    with st.expander("Glossary"):
        st.markdown("- **Child deaths before age 5.** Children who die before their fifth birthday, per 1,000 born.\n"
                    "- **Children per woman.** The number of children a woman would have at today's birth rates.\n"
                    "- **Income per person.** Net income per person, in dollars a year.\n"
                    "- **GDP per person.** The value of everything a country produces in a year, divided by its population.\n"
                    "- **Inflation.** The yearly rise in prices across the whole economy.\n"
                    "- **Exports, imports and health spending.** Each as a share of GDP, not a dollar amount.")

"""Groups of countries: the three groups of similar countries from K-means, what each looks like, where they are, and
how far a second method (hierarchical clustering, Ward linkage) agrees."""
import plotly.graph_objects as go
import streamlit as st

from common import (AMBER, GREY, GROUP_BADGES, GROUP_NAMES, INDICATORS, INK, LABEL, METHODS, REGIONS, UN_BLUE, banner,
                    flag_uris, fmt, group_map, load, lower, show, styled)

d = load()
key, countries, profiles = d["key"], d["countries"], d["profiles"]
n = len(countries)
HIGH = key["k"] - 1
kmeans = profiles[profiles["method"] == "kmeans"].set_index("group")

banner("groups", "Groups", "Which countries are alike?",
       "K-means sorted the countries into three groups of countries with similar figures, using the same prepared figures as "
       "the need score. A second method, hierarchical clustering, was used to check the groups.",
       f"**{int(kmeans.loc[HIGH, 'countries'])} countries form the high-need group.** On average "
       f"{kmeans.loc[HIGH, 'child_mort']:.1f} children in 1,000 die there before age 5, against "
       f"{kmeans.loc[0, 'child_mort']:.1f} in the low-need group. Hierarchical clustering puts {key['high_need_both']} of "
       "the same countries in its own high-need group.")

method_name = st.segmented_control("Groups from", list(METHODS.values()), default="K-means", key="method",
                                   bind="query-params") or "K-means"
method = {v: k for k, v in METHODS.items()}[method_name]
profile = profiles[profiles["method"] == ("kmeans" if method == "km_group" else "hierarchical")].set_index("group")

# ---- the three groups at a glance ---------------------------------------------------------------------------------
for group, column in zip(GROUP_NAMES, st.columns(len(GROUP_NAMES))):
    row = profile.loc[group]
    members = countries[countries[method] == group]
    middle = members.iloc[(members["need_score"] - members["need_score"].median()).abs().argsort()[:3]]
    with column.container(border=True, key=f"card_group_{group}"):
        st.badge(GROUP_NAMES[group], color=GROUP_BADGES[group])
        st.subheader(f"{int(row['countries'])} countries", anchor=False)
        st.markdown(f"- {row['child_mort']:.1f} in 1,000 children die before age 5\n"
                    f"- {row['life_expec']:.1f} years of life expectancy\n"
                    f"- {row['total_fer']:.1f} children per woman\n"
                    f"- {fmt('income', row['income'])} income per person")
        st.caption(f"Typical members are {', '.join(middle['country'].iloc[:-1])} and {middle['country'].iloc[-1]}.")
st.caption("Averages for each group. Typical members are the three countries closest to the group's middle need score.")

# ---- the map ------------------------------------------------------------------------------------------------------
with st.container(border=True, key="card_groups_map"):
    st.subheader(f"Where the groups are, from {method_name.lower() if method == 'hc_group' else method_name}",
                 icon=":material/public:")
    region = st.segmented_control("Zoom to", list(REGIONS), default="World", key="groups_region") or "World"
    show(group_map(countries, method, region), key="groups_map",
         alt=f"World map with each country coloured by its group from {method_name}.")
    st.caption("Hover over a country for its group and need score rank. Grey countries are not in the data.")

# ---- what each group looks like --------------------------------------------------------------------------------------
with st.container(border=True, key="card_groups_profile"):
    st.subheader("What each group looks like", icon=":material/table_rows:")
    table = {"Figure": [LABEL[c] for c in INDICATORS]}
    for group, name in GROUP_NAMES.items():
        table[name] = [fmt(c, profile.loc[group, c]) for c in INDICATORS]
    st.dataframe(table, hide_index=True, width="stretch", height="content",
                 alt=f"The average of each figure in each group, from {method_name}.")
    medians = countries.groupby(method)["child_mort"].median()
    st.caption("Averages over the countries in each group, with Myanmar's trade figures corrected. The median child deaths "
               f"({medians.iloc[0]:.1f}, {medians.iloc[1]:.1f} and {medians.iloc[2]:.1f} in 1,000) keep the same order, so the averages are "
               "not set by a few extreme countries. Child deaths, life expectancy, children per woman and income differ most "
               "between the groups, while health spending and imports do not follow the order of need.")

# ---- do the two methods agree? -------------------------------------------------------------------------------------
with st.container(border=True, key="card_groups_agree"):
    st.subheader("Do the two methods agree?", icon=":material/join_inner:")
    same = n - key["groups_differ"]
    apart = int((countries["km_group"] - countries["hc_group"]).abs().max())
    apart_words = {1: "one group", 2: "two groups"}.get(apart, f"{apart} groups")
    st.markdown(f"**They agree on {same} of {n} countries, and no country is more than {apart_words} apart.** "
                f"Their agreement score is {key['groups_agreement']:.2f}, where 1 means the same groups and 0 means no more "
                f"agreement than chance. All {key['high_need_both']} countries in the hierarchical high-need group are also "
                f"in the K-means high-need group, which adds {key['high_need_kmeans_only']} more.")
    left, right = st.columns([2, 3])
    with left:
        cross = countries.groupby(["km_group", "hc_group"]).size().unstack(fill_value=0).reindex(
            index=list(GROUP_NAMES), columns=list(GROUP_NAMES), fill_value=0)
        heat = go.Figure(go.Heatmap(z=cross.values, x=[GROUP_NAMES[g] for g in cross.columns], y=[GROUP_NAMES[g] for g in cross.index],
                                    colorscale=[[0, "#f7f7f7"], [1, UN_BLUE]], showscale=False, xgap=3, ygap=3,
                                    text=cross.values, texttemplate="%{text}", textfont=dict(size=16, color=INK),
                                    hovertemplate="K-means %{y}, hierarchical %{x}: %{z} countries<extra></extra>"))
        styled(heat, 330)
        heat.update_xaxes(title="Hierarchical clustering", side="bottom")
        heat.update_yaxes(title="K-means", autorange="reversed")
        show(heat, key="groups_cross", alt="How many countries each pair of groups from the two methods shares.")
        st.caption("Each square counts the countries in that pair of groups. The diagonal is where the methods agree.")
    with right:
        differ = countries[countries["km_group"] != countries["hc_group"]].sort_values("need_rank")
        st.dataframe(differ.assign(flag=differ["iso2"].map(flag_uris()),
                                   km=differ["km_group"].map(GROUP_NAMES), hc=differ["hc_group"].map(GROUP_NAMES))[
                         ["flag", "country", "km", "hc", "need_rank"]],
                     hide_index=True, width="stretch", height=330,
                     alt="The countries the two methods put in different groups.",
                     column_config={"flag": st.column_config.ImageColumn("", width="small"),
                                    "country": st.column_config.TextColumn("Country"),
                                    "km": st.column_config.TextColumn("K-means"),
                                    "hc": st.column_config.TextColumn("Hierarchical"),
                                    "need_rank": st.column_config.NumberColumn("Need score rank", width="small")})
        st.caption(f"The {key['groups_differ']} countries placed differently, highest need first. They sit at the borders "
                   "between groups, and hierarchical clustering always puts them one group lower.")

# ---- the ranking for the money (section 5 of the notebook) ---------------------------------------------------------
priority = countries[countries["km_group"] == HIGH].sort_values("need_score", ascending=False).reset_index(drop=True)
priority["place"] = priority.index + 1
priority["both"] = priority["hc_group"] == HIGH
borderline_high = priority[~priority["both"]]
first_borderline = borderline_high.iloc[0]
lower_half = int((borderline_high["place"] > len(priority) / 2).sum())
top = priority["country"].head(5).tolist()
worst = priority.loc[priority["child_mort"].idxmax()]
ahead = priority[priority["place"] < worst["place"]]

with st.container(border=True, key="card_groups_money"):
    st.subheader("Which countries should get the money first?", icon=":material/volunteer_activism:")
    st.markdown(f"**Fund the High need group, starting at the top of this list.** Its {len(priority)} countries are in "
                "order of need score, from the K-means groups, the same whichever method is chosen above.")
    chart, words = st.columns([3, 2], gap="large")
    with chart:
        fig = go.Figure()
        for both, colour, name in [(True, AMBER, "High need in both methods"), (False, GREY, "High need in K-means only")]:
            part = priority[priority["both"] == both]
            fig.add_trace(go.Bar(x=part["need_score"], y=part["country"], orientation="h", marker_color=colour, name=name,
                                 customdata=list(zip(part["place"], part["child_mort"], [fmt("income", v) for v in part["income"]])),
                                 hovertemplate="<b>%{y}</b><br>Number %{customdata[0]} of " + str(len(priority)) +
                                               "<br>Need score %{x:.2f}<br>%{customdata[1]:.1f} in 1,000 children die "
                                               "before age 5<br>Income %{customdata[2]}<extra></extra>"))
        styled(fig, 1000)
        fig.update_layout(barmode="overlay", bargap=0.25)
        fig.update_yaxes(categoryorder="array", categoryarray=priority["country"].tolist()[::-1], showgrid=False)
        fig.update_xaxes(title="Need score, higher means more need", rangemode="tozero")
        show(fig, key="groups_money", alt=f"The {len(priority)} High need countries in order of need score, marking those "
                                          "only K-means puts in the High need group.")
    with words:
        st.markdown(
            f"- **Start at the top.** {', '.join(top[:-1])} and {top[-1]} have the highest need scores.\n"
            f"- **Why the need score, not child deaths alone.** The need score weighs several figures at once. "
            f"{worst['country']} has the most child deaths ({worst['child_mort']:.0f} in 1,000) and the lowest life "
            f"expectancy ({worst['life_expec']:.1f} years), but is number {worst['place']}, because "
            f"{' and '.join(ahead['country'])} have lower incomes ({' and '.join(f'{v:,.0f}' for v in ahead['income'])} "
            f"dollars against {worst['income']:,.0f}) and more children per woman "
            f"({' and '.join(f'{v:.2f}' for v in ahead['total_fer'])} against {worst['total_fer']:.2f}).\n"
            f"- **Keep the borderline countries in the same list.** {len(borderline_high)} countries are High need only "
            f"in K-means. {lower_half} of them sit in the lower half, but {first_borderline['country']} is number "
            f"{first_borderline['place']}, with {first_borderline['child_mort']:.0f} in 1,000 children dying before age 5. "
            "Moving them all to the back would push one of the neediest countries down the order.\n"
            f"- **Leave out the Middle need and Low need groups this round.** On average "
            f"{kmeans.loc[1, 'child_mort']:.1f} and {kmeans.loc[0, 'child_mort']:.1f} in 1,000 children die there before "
            f"age 5, against {kmeans.loc[HIGH, 'child_mort']:.1f} in the High need group.")
        st.markdown(
            "**What the list cannot say.** The data has no population figures, so it cannot say how much each country "
            "should get, and it does not show whether aid would work in a country or what it already receives. A next "
            "step would be to add population, to size each country's need in numbers of children, and evidence on what "
            "aid achieves, to decide how much each country gets.")
        download = priority.assign(both=priority["both"].map({True: "yes", False: "no"}), need_score=priority["need_score"].round(2))
        st.download_button("Download the list as CSV",
                           download[["place", "country", "continent", "need_score", "child_mort", "income", "life_expec", "total_fer",
                                         "both"]].rename(
                               columns={"need_score": "need score", "child_mort": "child deaths per 1,000",
                                        "income": "income per person ($)", "life_expec": "life expectancy (years)",
                                        "total_fer": "children per woman", "both": "high need in both methods"}).to_csv(index=False),
                           "high_need_ranking.csv", "text/csv", icon=":material/download:")

# ---- every country --------------------------------------------------------------------------------------------------
with st.container(border=True, key="card_groups_all"):
    head, button = st.columns([4, 1], vertical_alignment="bottom")
    head.subheader("Every country and its group", icon=":material/format_list_bulleted:")
    picked = st.pills("Show", list(GROUP_NAMES.values()), selection_mode="multi", default=list(GROUP_NAMES.values()),
                      key="groups_show")
    listed = countries[countries[method].map(GROUP_NAMES).isin(picked)].sort_values("need_rank")
    listed = listed.assign(flag=listed["iso2"].map(flag_uris()), km=listed["km_group"].map(GROUP_NAMES),
                           hc=listed["hc_group"].map(GROUP_NAMES))
    columns = ["flag", "country", "continent", "km", "hc", "need_rank", "child_mort", "income"]
    button.download_button("Download as CSV",
                            listed[columns[1:]].rename(columns={"km": "K-means group", "hc": "hierarchical group",
                                                                "need_rank": "need score rank"}).to_csv(index=False),
                            "countries_by_group.csv", "text/csv", icon=":material/download:", width="stretch")
    st.dataframe(listed[columns], hide_index=True, width="stretch", height=420,
                 alt="Every country with its group from both methods, highest need first.",
                 column_config={"flag": st.column_config.ImageColumn("", width="small"),
                                "country": st.column_config.TextColumn("Country"),
                                "continent": st.column_config.TextColumn("Continent"),
                                "km": st.column_config.TextColumn("K-means"),
                                "hc": st.column_config.TextColumn("Hierarchical"),
                                "need_rank": st.column_config.NumberColumn("Need score rank", width="small"),
                                "child_mort": st.column_config.NumberColumn("Child deaths per 1,000", format="%.1f"),
                                "income": st.column_config.NumberColumn("Income per person ($)", format="localized")})
    border = key["borderline"]
    st.caption(f"{', '.join(border[:-1])} and {border[-1]} sit closer, on average, to another K-means group than to their "
               "own, so their K-means group is the least certain.")

with st.expander("How the groups were made", icon=":material/help:"):
    stab = key["kmeans_stability"]
    st.markdown(
        f"- **K-means** splits the countries into a chosen number of groups so that countries in a group are as alike as "
        f"possible. {key['k']} groups were chosen (see How we measured need). Run again from five other random starts, it "
        f"gave nearly the same groups each time (agreement {min(stab):.2f} to {max(stab):.2f}). It is the main method "
        f"because it also separates its groups slightly better than hierarchical clustering (silhouette "
        f"{key['kmeans_silhouette']:.3f} against {key['ward_silhouette']:.3f}).\n"
        "- **Hierarchical clustering** starts with every country on its own and joins the two closest groups, step by step, "
        "until one group is left. Ward linkage was used, because the other ways of joining left groups of only one to five "
        "countries. The tree was cut where three groups remain.\n"
        "- **Group names** say how much need each group has on average, from the lowest average child deaths to the highest. "
        f"Clustering on figures for {n} countries can only find countries that look alike. It cannot say why, or what aid "
        "would work.")

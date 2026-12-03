"""Groups of countries: the three groups of similar countries from K-means, what each looks like, where they are, and
how far a second method (hierarchical clustering, Ward linkage) agrees."""
import plotly.graph_objects as go
import streamlit as st

from common import (GROUP_BADGES, GROUP_NAMES, INDICATORS, INK, LABEL, METHODS, REGIONS, UN_BLUE, banner, flag_uris, fmt,
                    group_map, load, lower, show, styled)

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
    st.caption("Averages over the countries in each group, with Myanmar's trade figures corrected. The first five figures "
               "differ most between the groups, which is why the groups line up with the need score.")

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
        f"gave nearly the same groups each time (agreement {min(stab):.2f} to {max(stab):.2f}).\n"
        "- **Hierarchical clustering** starts with every country on its own and joins the two closest groups, step by step, "
        "until one group is left. Ward linkage was used, because the other ways of joining left groups of only one to five "
        "countries. The tree was cut where three groups remain.\n"
        "- **Group names** say how much need each group has on average, from the lowest average child deaths to the highest. "
        f"Clustering on figures for {n} countries can only find countries that look alike. It cannot say why, or what aid "
        "would work.")

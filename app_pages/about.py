"""About: the data, its limits, how the dashboard is built, and the team."""
import streamlit as st

from common import MISSING_EXAMPLES, banner

banner("about", "About", "About this dashboard",
       "Where the data comes from, what it can and cannot tell us, and who built it.")

left, right = st.columns(2)
with left.container(border=True, key="card_about_data"):
    st.subheader("The data", icon=":material/database:")
    st.markdown(
        "- **Source.** Unsupervised Learning on Country Data (rohan0301, Kaggle), prepared for HELP International, an NGO "
        "deciding where to spend about 10 million dollars. One row per country.\n"
        "- **Health.** Child deaths before age 5 (per 1,000 born), life expectancy (years), children per woman, and health "
        "spending (% of GDP).\n"
        "- **Wealth.** Net income per person and GDP per person (dollars), and inflation (the yearly rise in prices, %).\n"
        "- **Trade.** Exports and imports, each as a % of GDP.\n"
        "- **Flags.** From flagcdn.com, saved with the dashboard so it never calls an outside service.")

with right.container(border=True, key="card_about_limits"):
    st.subheader("What the data cannot tell us", icon=":material/report:")
    st.markdown(
        "- **No year.** The figures are one snapshot and the source does not say when it was taken, so the dashboard shows "
        "differences between countries, not trends over time.\n"
        "- **No population.** A small island and a large country count the same, although 10 million dollars goes much "
        "further in one than the other.\n"
        "- **Need, not results.** Nothing here says whether aid would work in a country, or what is already being spent there.\n"
        f"- **Missing countries.** {', '.join(MISSING_EXAMPLES[:-1])} and {MISSING_EXAMPLES[-1]} are among the countries not in "
        "the data, and several of them have high need. They show grey on the map.")

with st.container(border=True, key="card_about_build"):
    st.subheader("How it is built", icon=":material/build:")
    st.markdown(
        "- The data is rebuilt from the raw figures with exactly the same steps as the group's analysis, and the build stops "
        "if any number differs from the group's run.\n"
        "- The need score and trade score are the first two principal components (PCA, random_state 42). Their signs are fixed so "
        "that a higher need score always means more need.\n"
        "- The three groups of similar countries come from K-means (n_init 10, random_state 42) and are checked against "
        "hierarchical clustering with Ward linkage. Both are numbered from the lowest average child deaths to the highest.\n"
        "- Colours are UN blue, olive green for the olive branch of peace, amber and plum, checked so that colour-blind readers "
        "can tell them apart. Maps run from pale yellow to dark brown, darker meaning more need.")

st.caption("No data left behind: Atlehang, JD, Kaitlin, Lesedi, Shaylin and Siya · DIRISA Datathon training programme, December 2026.")

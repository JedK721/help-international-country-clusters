# Which countries need help most? Dashboard (No data left behind)

Live at https://international-country-clusters.streamlit.app/

Seven pages, top navigation.

| Page | What it shows |
| --- | --- |
| Overview | Headline numbers, a world map coloured by the need score or one of five figures (also shown as a table), zoom to a continent, the highest need scores in the world or the chosen continent outlined and listed (up to 30, or the continent's number of countries), a card for a clicked country, need by continent, what raises the score, and short explanations |
| Look up a country | A country's flag (the link keeps the countries chosen, for example ?country=Haiti&compare=Niger), its need score rank and what raises or lowers its score, a comparison with the median country or any other country, where both sit among the 167 on all nine figures, their place on the need and trade scores, its group from K-means and whether hierarchical clustering agrees, and all 167 countries ranked with a CSV download |
| Groups of countries | The three agreed groups (Low need, Middle need and High need) from K-means or hierarchical clustering (the link keeps the choice, ?method=K-means), each group's averages and typical members, a map coloured by group, the averages of all nine figures, where the two methods agree (cross-table, agreement 0.47, the 38 countries placed differently), which countries should get the money first (the 45 High need countries in need score order, with the 11 that only K-means calls High need marked, what the list cannot say and a CSV download, as in section 5 of the notebook) and every country with its groups and a CSV download. Every group number is checked against the Colab runs by build_data.py |
| Compare two figures | Any two of the nine figures against each other for all 167 countries, with a continent or named countries picked out, how closely the two move together in plain words (the same correlation as the notebook heatmap), and every pair ranked |
| How we measured need | The preparation steps in plain words, the Myanmar trade correction, how much each summary score captures, what the need and trade scores are made of, and how many groups the countries fall into (K-means spread and separation for 2 to 10 groups, checked against Lesedi's Colab table) |
| Data checks | The basic checks (no missing values, no repeated rows or countries, eight countries with falling prices), every value more than 3 standard deviations from the average with its decision (Myanmar's trade corrected, the other six kept, Timor-Leste included), using only numbers shown in the notebook, and every country's distance from the average on each figure |
| About | The data, what it cannot tell us (no year, no population, need rather than results, missing countries), how the dashboard is built and the team |

Group colours are dark UN blue #00577f for low need (plain UN blue would vanish into the sea on the map), olive for middle need and amber for high need.

Palette of No data left behind, set in .streamlit/config.toml and common.py. UN blue #009edb, olive #566612 for the olive branch of peace (#61721c in dark mode), amber #d9790b and plum #a14c82, with grey #999999 for reference lines, checked so that colour-blind readers can tell them apart in both light and dark mode. The sea on the map is UN blue in both modes and fills the whole map area. The world view is turned 10 degrees east so Russia is not split at the date line, and each continent has its own flat, rectangular frame (Oceania, which crosses the date line, is centred and zoomed instead). Light and dark mode are chosen in the menu at the top right (System, Light or Dark). The page colours switch at once through CSS light-dark(), and chart text and grids follow Streamlit's own chart theme, so nothing waits for a rerun. Dark shades of UN blue (#0b3d5c and #00577f) carry the banners and text. Maps use YlOrBr, darker meaning more need. The layout follows the Week 1 and Week 2 dashboards, with dark banners, a pale navigation bar with an amber line and white cards.

## Run it (from this folder)

```bash
python3.13 -m venv .venv
.venv/bin/pip install -r requirements.txt -r requirements-build.txt
.venv/bin/python build_data.py      # only when the preparation changes, it rebuilds data/ from ../data/Country-data.csv
.venv/bin/streamlit run app.py      # opens http://localhost:8501
```

## Files

- app.py sets up the page and the navigation, app_pages/ has one file per page, and common.py holds the data loading, colours and helpers
- build_data.py repeats the shared notebook's preparation (Shaylin's Myanmar correction, the inflation shift, the log of six columns, scaling and PCA with random_state 42) and stops if any result differs from the Colab run of 2 December 2026 (including the eight values beyond 3 standard deviations and Timor-Leste's −3.65, and the −0.86 correlation of income and child deaths). It also downloads the 167 flags from flagcdn.com once, so the app never calls an outside service
- check_app.py is a headless test of every page and control, of all 167 countries on the lookup page, all 81 pairs of figures, a shared link and the Data checks table (.venv/bin/python check_app.py)
- screenshot_pages.py takes a full-height screenshot of every page of a running app with Playwright
- sources/m49_regions.csv is the UN's M49 table of regions (unstats.un.org/unsd/methodology/m49/overview), which build_data.py uses to give each country its continent. The Americas are split into North America (Northern America, Central America and the Caribbean) and South America
- requirements.txt lists what the app needs, and requirements-build.txt what build_data.py needs

## Data

Unsupervised Learning on Country Data (rohan0301, Kaggle), prepared for HELP International. 167 countries, nine figures each, one snapshot with no year given.

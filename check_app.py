"""Headless test of every page and every control (run from the dashboard folder: python check_app.py).
Fails on any exception or warning, and on any notebook reference in the visible text."""
import re
import sys
import warnings

from streamlit.testing.v1 import AppTest

PAGES = ["app_pages/overview.py", "app_pages/country.py", "app_pages/groups.py", "app_pages/explore.py", "app_pages/need_score.py",
         "app_pages/checks.py", "app_pages/about.py"]
problems = []


def text_of(at):
    parts = [m.value for m in at.markdown] + [c.value for c in at.caption] + [t.value for t in at.title] + [s.value for s in at.subheader]
    parts += [f"{m.label} {m.value}" for m in at.metric]
    return " ".join(parts)


with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always")
    for page in PAGES:
        at = AppTest.from_file("app.py", default_timeout=180)
        at.run()
        at.switch_page(page).run()
        if at.exception:
            problems.append((page, "load", [e.value for e in at.exception]))
            continue
        for widget_type in ["selectbox", "radio", "segmented_control"]:
            for w in getattr(at, widget_type):
                for option in w.options[:6]:
                    w.set_value(option).run()
                    if at.exception:
                        problems.append((page, f"{widget_type} {w.label}={option}", [e.value for e in at.exception]))
        for s in at.slider:
            ranged = isinstance(s.value, (tuple, list))
            for v in ([(s.min, s.min), (s.max, s.max), (s.min, s.max)] if ranged else [s.min, s.max, s.value]):
                s.set_value(v).run()
                if at.exception:
                    problems.append((page, f"slider {s.label}={v}", [e.value for e in at.exception]))
        for s in at.select_slider:  # none yet, kept for later pages
            s.set_value(s.options[0]).run()
            s.set_value(s.options[-1]).run()
        for m in at.multiselect:
            m.set_value(m.options[:1]).run()
            m.set_value([]).run()
        for p in at.get("pills"):
            p.set_value([]).run()
            p.set_value(p.options[:2]).run()
        for b in at.button:
            b.click().run()
        if at.exception:
            problems.append((page, "controls", [e.value for e in at.exception]))
        bad = re.findall(r"[Ss]ection \d+|notebook", text_of(at))
        if bad:
            problems.append((page, "notebook references", bad))
        print(f"{page}: {len(at.metric)} metrics, {len(at.selectbox) + len(at.radio) + len(at.multiselect)} selectors, "
              f"{len(at.slider) + len(at.select_slider)} sliders")

    # the outline slider follows the zoom: 30 on the world, then each continent caps it at its own number of countries
    at = AppTest.from_file("app.py", default_timeout=180)
    at.run()
    at.slider(key="map_top_n").set_value(30).run()
    for region, expected in {"Africa": 30, "Asia": 30, "Europe": 30, "North America": 15, "South America": 12,
                             "Oceania": 9, "World": 9}.items():
        at.segmented_control(key="map_region").set_value(region).run()
        slider = at.slider(key="map_top_n")
        if at.exception or slider.value != expected or slider.max != min(30, slider.max):
            problems.append(("app_pages/overview.py", f"zoom {region}: slider {slider.value} of {slider.max}",
                             [e.value for e in at.exception]))
    print("app_pages/overview.py: outline slider follows all 7 zoom levels")

    # every country on the lookup page, not only the first six
    at = AppTest.from_file("app.py", default_timeout=180)
    at.run()
    at.switch_page("app_pages/country.py").run()
    for name in at.selectbox[0].options:
        at.selectbox[0].set_value(name).run()
        if at.exception:
            problems.append(("app_pages/country.py", f"country {name}", [e.value for e in at.exception]))
    at.selectbox[0].set_value("Myanmar").run()
    if not any("corrected" in i.value for i in at.info):
        problems.append(("app_pages/country.py", "Myanmar note missing", []))
    print(f"app_pages/country.py: {len(at.selectbox[0].options)} countries checked")

    # every pair of figures on the comparison page, with a continent picked out
    at = AppTest.from_file("app.py", default_timeout=180)
    at.run()
    at.switch_page("app_pages/explore.py").run()
    at.selectbox(key="explore_region").set_value("Africa").run()
    for a in at.selectbox(key="across").options:
        for b in at.selectbox(key="up").options:
            at.selectbox(key="across").set_value(a)
            at.selectbox(key="up").set_value(b).run()
            if at.exception:
                problems.append(("app_pages/explore.py", f"{a} against {b}", [e.value for e in at.exception]))
    print("app_pages/explore.py: all 81 pairs checked")

    # a shared link opens the right countries and figures
    at = AppTest.from_file("app.py", default_timeout=180)
    at.query_params["country"] = "Haiti"
    at.query_params["compare"] = "Niger"
    at.run()
    at.switch_page("app_pages/country.py").run()
    if (at.selectbox(key="country").value, at.selectbox(key="compare").value) != ("Haiti", "Niger"):
        problems.append(("app_pages/country.py", "link not followed",
                         [at.selectbox(key="country").value, at.selectbox(key="compare").value]))
    print("app_pages/country.py: link ?country=Haiti&compare=Niger opens", at.selectbox(key="country").value,
          "and", at.selectbox(key="compare").value)

    # Data checks lists all eight values, Timor-Leste included
    at = AppTest.from_file("app.py", default_timeout=180)
    at.run()
    at.switch_page("app_pages/checks.py").run()
    table = at.dataframe[0].value
    if len(table) != 8 or "Timor-Leste" not in set(table["country"]):
        problems.append(("app_pages/checks.py", "extremes table", list(table["country"])))
    print("app_pages/checks.py:", len(table), "values far from the rest:", ", ".join(table["country"]))

    # the groups page shows the agreed sizes for both methods, and every zoom of its map works
    at = AppTest.from_file("app.py", default_timeout=180)
    at.run()
    at.switch_page("app_pages/groups.py").run()
    for method, sizes in {"K-means": ["55", "67", "45"], "Hierarchical clustering": ["82", "51", "34"]}.items():
        at.segmented_control(key="method").set_value(method).run()
        shown = [s.value.split()[0] for s in at.subheader if s.value.endswith("countries")]
        if at.exception or shown != sizes:
            problems.append(("app_pages/groups.py", f"{method} sizes {shown}", [e.value for e in at.exception]))
    for region in ["Africa", "Oceania", "World"]:
        at.segmented_control(key="groups_region").set_value(region).run()
        if at.exception:
            problems.append(("app_pages/groups.py", f"zoom {region}", [e.value for e in at.exception]))
    # the ranking for the money says the same as section 5 of the notebook, whichever method is chosen
    money = " ".join(m.value for m in at.markdown)
    for words in ["Its 45 countries", "Central African Republic, Burundi, Haiti, Niger and Congo, Dem. Rep.",
                  "11 countries are High need only in K-means", "10 of them sit in the lower half", "Nigeria is number 13",
                  "Haiti has the most child deaths (208 in 1,000)", "but is number 3"]:
        if words not in money:
            problems.append(("app_pages/groups.py", "ranking text", words))
    print("app_pages/groups.py: group sizes for both methods, three zooms and the ranking checked")

warns = [str(w.message)[:150] for w in caught if "ScriptRunContext" not in str(w.message)]
print("problems:", problems or "none")
print("warnings:", warns or "none")
sys.exit(1 if problems or warns else 0)

"""Analytics pages: dashboard, map, beach explorer, trends, P90 analysis, data and lineage."""
import os

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from lib import data, geo, theme
from lib.data import share
from lib.theme import BLUE, BLUE_SCALE, CLASS_COLORS, INK, LINE, MUTED, SKY, card, esc, pill

ECOLI_T, ENTERO_T = 500, 185
SEASONS = ["winter", "spring", "summer", "autumn"]
CLASS_ORDER = ["excellent", "good", "sufficient", "poor", "not classified"]
MEANING = {"excellent": "Well below both limits.", "good": "Meets the limits with a margin.",
           "sufficient": "Meets the minimum standard, little margin.",
           "poor": "Above a limit: a priority for warnings and sanitation work.",
           "not classified": "Fewer than 16 samples: not enough to judge."}


def show(fig, key, **kw):
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(color=INK), title_font_size=14, hoverlabel=dict(bgcolor="#16213d"))
    fig.update_xaxes(gridcolor=LINE, zerolinecolor=LINE)
    fig.update_yaxes(gridcolor=LINE, zerolinecolor=LINE)
    if not fig.layout.margin.t:
        fig.update_layout(margin=dict(t=48, l=8, r=8, b=8))
    return st.plotly_chart(fig, width="stretch", key=key, theme=None, **kw)


def table(df, **kw):
    st.dataframe(df, width="stretch", hide_index=True, **kw)


def pct(x):
    return "n/a" if pd.isna(x) else f"{x * 100:.1f} %"


# ---------------------------------------------------------------- navigation callbacks
def nav_to(page):
    st.session_state.page = page


def open_beach(name, page="Beach explorer"):
    st.session_state.sel = name
    st.session_state.page = page


def search():
    if st.session_state.search:
        open_beach(st.session_state.search)
        st.session_state.search = None


def pick():
    st.session_state.sel = st.session_state.explorer_pick


def reset_filters():
    for k in ("f_gov", "f_year", "f_season"):
        st.session_state.pop(k, None)


def worst_of(cls):
    return cls.sort_values("p90_ecoli", ascending=False).iloc[0]


def sidebar_priority(cls):
    if cls.empty:
        return
    w = worst_of(cls)
    with st.sidebar.container(key="promo"):
        theme.md(f"<div style='font-size:1.4rem'>🚩</div><b>{esc(w['beach'])}</b><br>"
                 f"<small>Highest E. coli P90: {w['p90_ecoli']:.0f} (limit {ECOLI_T})</small>")
        st.button("Show on map", on_click=open_beach, args=(w["beach"], "Beach map"), width="stretch",
                  type="primary", key="promo_btn")


def profile(beach, cls_f, bs_f, clo_f):
    """Status card of one beach: class, meaning and P90 against the limits."""
    r = cls_f[cls_f["beach"] == beach].iloc[0]
    k = r["class"]
    meters = ""
    for label, col, thr in (("E. coli", "p90_ecoli", ECOLI_T), ("Enterococci", "p90_entero", ENTERO_T)):
        color = CLASS_COLORS["poor"] if r[col] > thr else BLUE
        meters += (f"<div class='muted'>{label} P90: <b style='color:{INK}'>{r[col]:.0f}</b> / limit {thr}</div>"
                   f"<div class='meter'><i style='width:{min(r[col] / (2 * thr), 1):.0%};background:{color}'></i></div>")
    mine = bs_f[bs_f["beach"] == beach]
    with card("profile"):
        theme.md(f"<div class='h'>{esc(beach)}</div><div class='muted'>{esc(r['municipality'])}, "
                 f"{esc(r['governorate'])}</div><div style='margin:10px 0'>{pill(k)}</div>"
                 f"<div style='margin-bottom:14px'>{MEANING[k]}</div>{meters}"
                 f"<div class='mini'><div><span>Non-compliant</span><b>{pct(share(mine))}</b></div>"
                 f"<div><span>Closed-days</span><b>{int(clo_f[clo_f['beach'] == beach]['closed_days'].sum()):,}"
                 f"</b></div></div>")


# ---------------------------------------------------------------- charts shared by several pages
def curve(c, height, compact=False):
    if c.public:
        g = c.bs.groupby("year", as_index=False)[["n_nc", "n"]].sum()
        g["share"] = g["n_nc"] / g["n"] * 100
        fig = px.bar(g, x=g["year"].astype(str), y="share", color_discrete_sequence=[BLUE],
                     title="Non-compliant samples per year, %", labels={"x": "year", "share": "non-compliant (%)"})
        fig.update_layout(height=height)
        show(fig, "curve_public")
        return
    mode = st.segmented_control("Parameter", ["Either parameter", "E. coli", "Enterococci"],
                                default="Either parameter", key="p_curve",
                                label_visibility="collapsed") or "Either parameter"
    num = {"Either parameter": "n_nc", "E. coli": "n_nc_ecoli", "Enterococci": "n_nc_entero"}[mode]
    g = c.fort.groupby("fortnight", as_index=False)[[num, "n"]].sum().sort_values("fortnight")
    g["share"] = g[num] / g["n"] * 100          # ratio of sums, per fortnight
    fig = px.area(g, x="fortnight", y="share", color_discrete_sequence=[BLUE],
                  title=f"Non-compliant samples per fortnight, % ({mode.lower()})",
                  labels={"share": "non-compliant (%)", "fortnight": ""})
    fig.update_traces(line=dict(color=SKY, width=2), fillcolor="rgba(59,130,246,.20)")
    fig.update_xaxes(tickangle=0, nticks=7, rangeslider_visible=not compact)
    fig.update_layout(hovermode="x unified", height=height)
    show(fig, "curve")


def hierarchy(c):
    level = st.segmented_control("Level of the hierarchy", ["governorate", "municipality", "beach"],
                                 default="beach" if len(c.gsel) == 1 else "governorate",
                                 format_func=str.title, key="lvl") or "governorate"
    g = c.bs.groupby(level, as_index=False)[["n_nc", "n"]].sum()
    g["share"] = g["n_nc"] / g["n"] * 100
    g = g.sort_values("share", ascending=False).head(12).sort_values("share")
    fig = px.bar(g, x="share", y=level, orientation="h", color_discrete_sequence=[BLUE], text="share",
                 title=f"Non-compliant samples by {level}, % (highest first)",
                 labels={"share": "non-compliant (%)", level: ""})
    fig.update_traces(texttemplate="%{text:.1f}", textposition="outside", cliponaxis=False)
    fig.update_layout(height=390, margin=dict(t=48, l=8, r=40, b=8))
    show(fig, "hier")


def donut(c):
    d = c.cls.groupby("class", as_index=False).size().rename(columns={"size": "beaches"})
    d["class"] = pd.Categorical(d["class"], CLASS_ORDER, ordered=True)
    fig = px.pie(d.sort_values("class"), names="class", values="beaches", hole=0.66, color="class",
                 color_discrete_map=CLASS_COLORS, title="Beaches by class (count)")
    fig.update_traces(sort=False, textinfo="value", marker=dict(line=dict(color="#0e1526", width=2)))
    fig.update_layout(height=444, legend=dict(orientation="h", y=-0.05, x=0.5, xanchor="center"),
                      annotations=[dict(text=f"{len(c.cls)}<br>beaches", showarrow=False, font_size=18)])
    show(fig, "donut")


def status_table(c):
    sh = c.bs.groupby("beach")[["n_nc", "n"]].sum()
    t = c.cls[["beach", "governorate", "class", "p90_ecoli", "p90_entero"]].copy()
    t["share"] = t["beach"].map(sh["n_nc"] / sh["n"] * 100)
    t["closed"] = t["beach"].map(c.clo.groupby("beach")["closed_days"].sum()).fillna(0).astype(int)
    return t.sort_values("p90_ecoli", ascending=False)


STATUS_COLS = {"beach": "Beach", "governorate": "Governorate", "class": "Class",
               "p90_ecoli": st.column_config.NumberColumn("P90 E. coli", help="limit 500 CFU/100 ml"),
               "p90_entero": st.column_config.NumberColumn("P90 enterococci", help="limit 185 CFU/100 ml"),
               "share": st.column_config.ProgressColumn("Non-compliant %", format="%.1f", min_value=0,
                                                        max_value=25),
               "closed": st.column_config.NumberColumn("Closed-days")}


# ---------------------------------------------------------------- pages
def page_dashboard(c):
    # KPI cards: the small curves are the real yearly values of the selection
    by = c.bs.groupby("year")[["n_nc", "n"]].sum()
    closed = c.clo.groupby("year")["closed_days"].sum()
    n_poor = int((c.cls["class"] == "poor").sum())
    n_cls = int((c.cls["class"] != "not classified").sum())

    def change(s, fmt, bad_up=True):
        if len(s) < 2:
            return "one year selected", MUTED
        d = s.iloc[-1] - s.iloc[-2]
        color = MUTED if (not bad_up or abs(d) < 1e-9) else (theme.UP_BAD if d > 0 else theme.DOWN_GOOD)
        return f"{'▲' if d > 0 else '▼' if d < 0 else '•'} {fmt(abs(d))} · {s.index[-1]} vs {s.index[-2]}", color

    k1, k2, k3, k4 = st.columns(4)
    note, col = change(by["n"], lambda v: f"{v:,.0f}", bad_up=False)
    theme.kpi(k1, "🧫", "Samples analysed", f"{int(by['n'].sum()):,}", note, col, theme.spark(by["n"]))
    rate = by["n_nc"] / by["n"] * 100
    note, col = change(rate, lambda v: f"{v:.2f} pt")
    theme.kpi(k2, "⚠️", "Non-compliant samples", pct(share(c.bs)), note, col, theme.spark(rate),
              "sum(non-compliant) / sum(samples). Non-compliant = E. coli > 500 or enterococci > 185 CFU/100 ml.")
    note, col = change(closed, lambda v: f"{v:,.0f} days")
    theme.kpi(k3, "⛔", "Beach closed-days", f"{int(closed.sum()):,}", note, col, theme.spark(closed),
              "Closed on a day when a sample exceeds twice a threshold. Not split by season.")
    theme.kpi(k4, "🚩", "Beaches rated poor", f"{n_poor} <span class='muted'>of {n_cls}</span>",
              f"{n_poor / n_cls:.0%} of classified beaches · whole period" if n_cls else "none classified")

    left, right = st.columns([1, 2], gap="medium")
    ranked = status_table(c)
    with left, card("attention", "Needs attention", "Highest E. coli P90 first", stretch=True):
        for r in ranked.head(4).to_dict("records"):
            theme.md(f"<div class='row'><div><b>{esc(r['beach'])}</b><small>{esc(r['governorate'])} · P90 "
                     f"{r['p90_ecoli']:.0f}</small></div>{pill(r['class'])}</div>")
        st.selectbox("Open a beach", list(ranked["beach"].head(4)), index=None, key="attn",
                     placeholder="Open one of these beaches →", label_visibility="collapsed",
                     on_change=lambda: open_beach(st.session_state.attn))
    with right, card("curve", "Water quality over time", "Ratio of sums for each period", stretch=True):
        curve(c, 318, compact=True)

    left, right = st.columns([2, 1], gap="medium")
    with left, card("status", "Beach status", f"{len(ranked)} beaches · click a column to sort", stretch=True):
        table(ranked, column_config=STATUS_COLS, height=318,
              column_order=["beach", "governorate", "class", "p90_ecoli", "share", "closed"])
    with right, card("summary", "✦ Summary", "Written from the figures of your selection", stretch=True):
        g = c.bs.groupby("governorate")[["n_nc", "n"]].sum()
        g = (g["n_nc"] / g["n"]).sort_values(ascending=False)
        s = c.bs.groupby("season")[["n_nc", "n"]].sum()
        s = (s["n_nc"] / s["n"]).sort_values(ascending=False)
        where = (f"<b>{esc(g.index[0])}</b> has the highest share of non-compliant samples ({pct(g.iloc[0])}). "
                 if len(g) > 1 else f"<b>{esc(g.index[0])}</b> stands at {pct(g.iloc[0])} non-compliant. ")
        if len(s) < 2:
            when = ""
        elif s.iloc[0] - s.iloc[-1] < 0.01:     # under 1 point: do not call a season "the worst"
            when = f"The seasons barely differ ({pct(s.iloc[-1])} to {pct(s.iloc[0])}): the problem is tied to places."
        else:
            when = (f"<b>{s.index[0].title()}</b> is the weakest season ({pct(s.iloc[0])}, against "
                    f"{pct(s.iloc[-1])} in {s.index[-1]}).")
        theme.md(f"<div style='margin-top:10px;line-height:1.6'>{where}{when}</div>"
                 f"<div class='mini'><div><span>Beaches</span><b>{len(c.cls)}</b></div>"
                 f"<div><span>Governorates</span><b>{c.cls['governorate'].nunique()}</b></div></div>")
        st.download_button("Download status report (CSV)", ranked.to_csv(index=False).encode(),
                           "bluecoast_beach_status.csv", "text/csv", width="stretch", type="primary",
                           icon=":material/download:")

    left, right = st.columns([2, 1], gap="medium")
    with left, card("hier", stretch=True):
        hierarchy(c)
    with right, card("donut", stretch=True):
        donut(c)


def page_map(c):
    left, right = st.columns([2.4, 1], gap="medium")
    with left, card("map"):
        present = [k for k in CLASS_ORDER if k in set(c.cls["class"])]
        wanted = st.pills("Show classes", present, selection_mode="multi", default=present, key="map_cls")
        sh = c.bs.groupby("beach")[["n_nc", "n"]].sum()
        m = geo.locate(c.cls[c.cls["class"].isin(wanted)].copy())
        m["share"] = m["beach"].map(sh["n_nc"] / sh["n"] * 100).fillna(0).round(1)
        m["dot"] = m["share"] + 8
        if m.empty:
            st.info("Choose at least one class.")
        else:
            fig = px.scatter_map(m, lat="lat", lon="lon", color="class", size="dot", size_max=20,
                                 color_discrete_map=CLASS_COLORS, category_orders={"class": CLASS_ORDER},
                                 hover_name="beach", custom_data=["beach"],
                                 map_style=os.environ.get("MAP_STYLE", "carto-darkmatter"),
                                 hover_data={"share": True, "governorate": True, "dot": False, "lat": False,
                                             "lon": False, "class": False},
                                 labels={"share": "non-compliant %"},
                                 zoom=8.5 if len(c.gsel) == 1 else 5.6,
                                 center=dict(lat=float(m["lat"].mean()), lon=float(m["lon"].mean())))
            fig.update_layout(height=620, margin=dict(t=10, l=0, r=0, b=0), clickmode="event+select",
                              legend=dict(title="", orientation="h", y=0.01, x=0.01,
                                          bgcolor="rgba(14,21,38,.85)"))
            fig.update_traces(unselected=dict(marker=dict(opacity=0.75)))
            event = show(fig, "map", on_select="rerun", selection_mode="points")
            points = event.selection.points if event else []
            clicked = points[0]["customdata"][0] if points else None
            if clicked and clicked != st.session_state.get("last_click"):
                st.session_state.last_click = clicked
                if clicked in c.beaches:
                    st.session_state.sel = clicked
        st.caption("Click a dot to see the beach. Dot size = share of non-compliant samples. "
                   "Positions are approximate town locations.")
    with right:
        profile(st.session_state.sel, c.cls, c.bs, c.clo)
        st.button("Open full history", on_click=open_beach, args=(st.session_state.sel,), width="stretch",
                  type="primary", icon=":material/open_in_new:")


def page_beach(c):
    st.session_state.explorer_pick = st.session_state.sel        # the list always shows the current beach
    st.selectbox("Choose a beach", c.beaches, key="explorer_pick", on_change=pick)
    beach = st.session_state.sel
    left, right = st.columns([1, 2.2], gap="medium")
    with left:
        profile(beach, c.cls, c.bs, c.clo)
    mine = c.bs[c.bs["beach"] == beach]
    gov = c.cls[c.cls["beach"] == beach]["governorate"].iloc[0]
    with right:
        with card("b_year"):
            a = mine.groupby("year")[["n_nc", "n"]].sum()
            b = c.bs[c.bs["governorate"] == gov].groupby("year")[["n_nc", "n"]].sum()
            fig = go.Figure()
            for name, g, color, dash in ((beach, a, SKY, "solid"), (f"{gov} (all its beaches)", b, MUTED, "dash")):
                fig.add_scatter(x=g.index.astype(str), y=g["n_nc"] / g["n"] * 100, name=name,
                                mode="lines+markers", line=dict(color=color, dash=dash, width=2),
                                marker=dict(size=8))
            fig.update_layout(title="This beach against its governorate: non-compliant samples, %", height=300,
                              legend=dict(orientation="h", y=-0.2), hovermode="x unified")
            show(fig, "b_year")
        with card("b_grid"):
            grid = mine.pivot_table(index="year", columns="season", values="p90_ecoli", aggfunc="first")
            grid = grid[[s for s in SEASONS if s in grid.columns]]
            fig = go.Figure(go.Heatmap(z=grid.values, x=[s.title() for s in grid.columns],
                                       y=grid.index.astype(str), colorscale=BLUE_SCALE, zmin=0,
                                       texttemplate="%{z:.0f}", xgap=3, ygap=3, colorbar=dict(title="CFU")))
            fig.update_layout(title="P90 of E. coli by year and season (CFU/100 ml, limit 500)", height=320)
            fig.update_yaxes(autorange="reversed", type="category")
            show(fig, "b_grid")


def page_trends(c):
    with card("t_curve", "Trend", "Drag the small slider under the curve to zoom on a period"):
        if c.public:
            st.info("The fortnight curve is not part of the public view: its table mixes classified and "
                    "unclassified beaches. Yearly values are shown instead.")
        curve(c, 420)
    with card("t_heat", "Seasonality", "Which beaches, in which months"):
        h = c.heat.groupby(["governorate", "beach", "month"], as_index=False)[["n_nc", "n"]].sum()
        h["share"] = h["n_nc"] / h["n"] * 100
        pv = h.pivot(index="beach", columns="month", values="share")
        order = h.drop_duplicates("beach").sort_values(["governorate", "beach"])["beach"]
        pv = pv.reindex(order)
        fig = go.Figure(go.Heatmap(z=pv.values, x=[f"{m:02d}" for m in pv.columns], y=pv.index,
                                   colorscale=BLUE_SCALE, colorbar=dict(title="%"), xgap=2, ygap=2,
                                   hovertemplate="%{y}, month %{x}: %{z:.1f} %<extra></extra>"))
        fig.update_layout(title="Non-compliant samples by beach and month, % (selected years)",
                          xaxis_title="month", height=max(320, 17 * len(pv) + 110))
        fig.update_yaxes(autorange="reversed")
        show(fig, "heat")
        st.caption("Beaches with very few samples can show 0 % or 100 % in a month.")


def page_p90(c):
    left, right = st.columns(2, gap="medium")
    with left, card("hist", "Distribution of the measured values"):
        if c.public:
            st.info("The histogram is not part of the public view.")
        else:
            prm = st.segmented_control("Histogram of", ["E. coli", "Enterococci"], default="E. coli",
                                       key="p_hist") or "E. coli"
            key, thr = ("ecoli", ECOLI_T) if prm == "E. coli" else ("entero", ENTERO_T)
            h = c.hist[c.hist["parameter"] == key].groupby(["bin_low", "bin_high"], as_index=False)["n"].sum()
            w = int(h["bin_high"].iloc[0] - h["bin_low"].iloc[0]) if len(h) else 100
            fig = px.bar(x=h["bin_low"] + w / 2, y=h["n"], color_discrete_sequence=[BLUE],
                         title=f"{prm}: samples per {w} CFU/100 ml bin",
                         labels={"x": f"{prm} (CFU/100 ml); last bin = cap and above", "y": "samples"})
            fig.update_traces(width=w * 0.92)
            fig.add_vline(x=thr, line_dash="dash", line_color=CLASS_COLORS["poor"], annotation_text=f"limit {thr}")
            fig.update_layout(height=460)
            show(fig, "hist")
            st.caption("The histogram covers all years; it follows the governorate filter.")
    with right, card("p90", "90th percentile per beach"):
        prm = st.segmented_control("Parameter", ["E. coli", "Enterococci"], default="E. coli",
                                   key="p_p90") or "E. coli"
        col, thr = ("p90_ecoli", ECOLI_T) if prm == "E. coli" else ("p90_entero", ENTERO_T)
        t = c.cls.sort_values(col, ascending=False).head(15).sort_values(col)
        fig = px.bar(t, x=col, y="beach", orientation="h", color="class", color_discrete_map=CLASS_COLORS,
                     title=f"{prm}, P90 per beach (CFU/100 ml, 15 highest)",
                     labels={col: "P90 (CFU/100 ml)", "beach": ""})
        fig.add_vline(x=thr, line_dash="dash", line_color=INK, annotation_text=f"limit {thr}")
        fig.update_layout(height=460, legend=dict(orientation="h", y=-0.18, title=""))
        fig.update_yaxes(categoryorder="array", categoryarray=list(t["beach"]))
        show(fig, "p90")
        st.caption("A percentile is not additive: each bar was computed from the samples of ONE beach over "
                   f"{c.y0}-{c.y1}. There is deliberately no total, average or governorate bar.")


def page_data(c):
    with card("q19"):
        st.markdown("**Per beach and season (Q19): share of non-compliant samples and P90**")
        q = c.bs.sort_values(["beach", "year", "season"])[
            ["beach", "season", "year", "n", "n_nc", "share_nc", "p90_ecoli", "p90_entero"]].copy()
        q["share_nc"] = (q["n_nc"] / q["n"] * 100).round(2)
        table(q.rename(columns={"share_nc": "non-compliant %", "p90_ecoli": "P90 E. coli",
                                "p90_entero": "P90 enterococci"}))
    with card("lineage"):
        st.markdown("**Which Spark job produced each table, and when**")
        lr = data.last_run()
        lin = pd.DataFrame([
            ("fortnight_gov", "curve", "fortnight x governorate"), ("hist", "histogram", "governorate x bin"),
            ("classes", "donut, P90 bars", "beach (whole period)"), ("beach_season", "KPI cards, map, hierarchy bars, beach explorer, Q19",
             "beach x season x year"),
            ("heat", "heat map", "beach x month x year"), ("closures", "closed-days card", "beach x year")],
            columns=["gold table", "used for", "grain"])
        lin["Spark job"] = "jobs/gold.py (reads clean/samples, written by jobs/elt.py)"
        lin["last run"] = lr
        table(lin)
        st.download_button("⬇ Download the filtered beach and season table (CSV)", q.to_csv(index=False).encode(),
                           "bluecoast_beach_season.csv", "text/csv")


TITLES = {"Dashboard": "Welcome back", "Beach map": "Where are the problem beaches?",
          "Beach explorer": "One beach in detail", "Trends": "How is it changing?",
          "P90 analysis": "Distribution and 90th percentile", "Data and lineage": "The numbers and where they come from"}


class Context:
    """The gold tables of this user, already filtered."""


def render(user, page):
    raw = {n: data.load(n, user) for n in ("beach_season", "classes", "closures", "heat", "fortnight_gov", "hist")}
    bs = raw["beach_season"]
    c = Context()
    c.public = bool(user.get("public"))
    govs = sorted(bs["governorate"].unique())
    years = [int(y) for y in sorted(bs["year"].unique())]
    c.y0, c.y1 = min(years), max(years)

    title = TITLES[page] + (f", {user['name'].title()}" if page == "Dashboard" else "")
    theme.header(page, title, [f"📅 {c.y0}-{c.y1}", f"⚙️ Spark run {data.last_run()[:10]}",
                               "🧪 Simulated data, not real measurements"])

    # ------------------------------------------------------------ filters: one row above the content
    with card("filters"):
        f1, f2, f3, f4 = st.columns([1.5, 2.1, 1.9, .7], vertical_alignment="bottom")
        if len(govs) == 1:
            f1.markdown(f"<div class='muted'>Governorate</div><b>{esc(govs[0])}</b> (your health office)",
                        unsafe_allow_html=True)
            c.gsel = govs
        else:
            c.gsel = f1.multiselect("Governorate", govs, key="f_gov", placeholder="All governorates") or govs
        ysel = f2.pills("Year", years, selection_mode="multi", default=years, key="f_year")
        ssel = f3.pills("Season", SEASONS, selection_mode="multi", default=SEASONS, key="f_season",
                        format_func=str.title)
        f4.button("Reset", icon=":material/restart_alt:", on_click=reset_filters, width="stretch")
    if not (ysel and ssel):
        st.warning("Select at least one year and one season.")
        return

    in_gov = lambda d: d[d["governorate"].isin(c.gsel)]          # noqa: E731
    c.bs = in_gov(bs)[lambda d: d["year"].isin(ysel) & d["season"].isin(ssel)]
    c.cls = in_gov(raw["classes"])
    c.clo = in_gov(raw["closures"])[lambda d: d["year"].isin(ysel)]
    c.heat = in_gov(raw["heat"])[lambda d: d["year"].isin(ysel)]
    c.fort = in_gov(raw["fortnight_gov"])[lambda d: d["fortnight"].str[:4].astype(int).isin(ysel)]
    c.hist = in_gov(raw["hist"])
    if c.bs.empty:
        st.warning("No sample matches these filters.")
        return
    c.beaches = sorted(c.cls["beach"])
    if st.session_state.get("sel") not in c.beaches:
        st.session_state.sel = worst_of(c.cls)["beach"]

    {"Dashboard": page_dashboard, "Beach map": page_map, "Beach explorer": page_beach, "Trends": page_trends,
     "P90 analysis": page_p90, "Data and lineage": page_data}[page](c)

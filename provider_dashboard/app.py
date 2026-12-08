"""
Provider Network Access and Cost - Streamlit dashboard (built on CONTRACT v2.5, section 8)

Reads:
  data/outputs/            kpi_monthly.csv, requests_log.csv, rl_training_log.csv
  data/outputs/experiments monte_carlo.csv, sensitivity.csv, compare_runs.csv, optimization.csv, calibration.csv
  data/pack/               David's data pack (providers, zips, county_grid, canal_cells, ...)
  data/scenario_settings.csv   (Diego owns it: scenario, description, exitOn, exitGroup, exitDay, growthPct, backgroundShare)

Right now data/outputs holds SAMPLE files from make_sample_outputs.py.
When the real AnyLogic files exist: copy them into data/outputs (same names), then put the word
"model" in data/DATA_SOURCE.txt.

Run:  streamlit run app.py
"""
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

st.set_page_config(page_title="Provider Network Access and Cost", page_icon="🏥", layout="wide")

# --------------------------------------------------------------------------- look and feel (dark, glass, neon)
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&family=JetBrains+Mono:wght@500;700&display=swap');
:root { --bg:#060a13; --panel:rgba(148,163,184,0.06); --line:rgba(125,211,252,0.16); --cyan:#22d3ee; --violet:#a78bfa;
        --ink:#e6edf7; --muted:#94a3b8; }
html, body, [class*="css"], .stMarkdown, .stCaption, button, input, select, textarea { font-family: 'Inter', sans-serif; }
h1, h2, h3, h4 { font-family: 'Space Grotesk', sans-serif !important; letter-spacing: -0.01em; color: var(--ink); }
[data-testid="stAppViewContainer"] {
  background:
    radial-gradient(1100px 600px at 8% -10%, rgba(34,211,238,0.13), transparent 60%),
    radial-gradient(900px 520px at 100% 0%, rgba(167,139,250,0.14), transparent 60%),
    linear-gradient(rgba(148,163,184,0.045) 1px, transparent 1px) 0 0 / 44px 44px,
    linear-gradient(90deg, rgba(148,163,184,0.045) 1px, transparent 1px) 0 0 / 44px 44px,
    var(--bg);
}
[data-testid="stHeader"] { background: rgba(6,10,19,0.6); backdrop-filter: blur(8px); }
.block-container { padding-top: 3.4rem; max-width: 1500px; }

/* Hero */
.hero { position: relative; overflow: hidden; border-radius: 22px; padding: 30px 34px 24px 34px; margin-bottom: 18px;
        background: linear-gradient(135deg, rgba(15,23,42,0.85), rgba(15,23,42,0.55));
        border: 1px solid var(--line); backdrop-filter: blur(14px);
        box-shadow: 0 0 0 1px rgba(34,211,238,0.05), 0 20px 60px rgba(0,0,0,0.45), inset 0 1px 0 rgba(255,255,255,0.05); }
.hero:before { content: ""; position: absolute; inset: 0; border-radius: 22px; padding: 1px; pointer-events: none;
               background: linear-gradient(120deg, rgba(34,211,238,0.7), rgba(167,139,250,0.15) 40%, rgba(167,139,250,0.7));
               -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
               -webkit-mask-composite: xor; mask-composite: exclude; }
.hero:after { content: ""; position: absolute; right: -120px; top: -140px; width: 420px; height: 420px; border-radius: 50%;
              background: radial-gradient(circle, rgba(34,211,238,0.22), transparent 65%); filter: blur(10px); }
.eyebrow { font-family: 'JetBrains Mono', monospace; font-size: 0.76rem; letter-spacing: 0.18em; color: var(--cyan);
           text-transform: uppercase; margin-bottom: 10px; display: flex; align-items: center; gap: 10px; }
.pulse { width: 9px; height: 9px; border-radius: 50%; background: #34d399; box-shadow: 0 0 0 0 rgba(52,211,153,0.7);
         animation: pulse 1.8s infinite; display: inline-block; }
@keyframes pulse { 0% { box-shadow: 0 0 0 0 rgba(52,211,153,0.6); } 70% { box-shadow: 0 0 0 10px rgba(52,211,153,0); }
                   100% { box-shadow: 0 0 0 0 rgba(52,211,153,0); } }
.hero h1 { font-family: 'Space Grotesk', sans-serif !important; font-size: 2.7rem; font-weight: 700; margin: 0 0 8px 0; padding: 0;
           background: linear-gradient(90deg, #f8fafc 0%, #7dd3fc 45%, #c4b5fd 100%); -webkit-background-clip: text;
           background-clip: text; color: transparent; }
.hero p { color: #b6c2d6; font-size: 1.02rem; margin: 0 0 16px 0; max-width: 1020px; line-height: 1.55; }
.badge { display: inline-block; background: rgba(34,211,238,0.07); border: 1px solid rgba(34,211,238,0.30);
         color: #cffafe; border-radius: 8px; padding: 4px 11px; margin: 0 6px 6px 0; font-size: 0.74rem;
         font-family: 'JetBrains Mono', monospace; letter-spacing: 0.02em; }

/* Headline cards */
.kgrid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; margin: 4px 0 24px 0; }
@media (max-width: 1100px) { .kgrid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.kcard { position: relative; overflow: hidden; background: linear-gradient(160deg, rgba(15,23,42,0.85), rgba(15,23,42,0.55));
         border: 1px solid var(--line); border-radius: 16px; padding: 16px 18px 14px 18px; backdrop-filter: blur(12px);
         transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease; }
.kcard:before { content: ""; position: absolute; left: 0; top: 0; height: 2px; width: 100%;
                background: linear-gradient(90deg, var(--accent), transparent); }
.kcard:hover { transform: translateY(-3px); border-color: var(--accent); box-shadow: 0 0 24px -6px var(--accent); }
.klabel { color: var(--muted); font-size: 0.72rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.12em;
          font-family: 'JetBrains Mono', monospace; }
.kvalue { font-family: 'JetBrains Mono', monospace; color: var(--accent); font-size: clamp(1.25rem, 1.9vw, 1.8rem); white-space: nowrap; font-weight: 700; margin: 6px 0 4px 0;
          text-shadow: 0 0 18px var(--accent); }
.kvalue .unit { font-size: 0.55em; opacity: 0.85; margin-left: 4px; text-shadow: none; }
.knote { color: #aab6c8; font-size: 0.85rem; line-height: 1.4; }

/* Tabs */
.stTabs [role="tablist"] { gap: 8px; border-bottom: none !important; flex-wrap: wrap; box-shadow: none !important; }
.stTabs [role="tablist"] > div:not([data-testid="stTab"]) { display: none; }
.stTabs [data-testid="stTab"] { background: rgba(148,163,184,0.06); border: 1px solid rgba(148,163,184,0.16) !important;
                                border-radius: 10px; padding: 7px 18px; height: auto; transition: all 0.15s; }
.stTabs [data-testid="stTab"]:hover { border-color: rgba(34,211,238,0.5) !important; background: rgba(34,211,238,0.07); }
.stTabs [data-testid="stTab"] p { font-family: 'Space Grotesk', sans-serif; font-weight: 600; color: #cbd5e1; margin: 0; }
.stTabs [data-testid="stTab"][aria-selected="true"] { background: linear-gradient(90deg, rgba(34,211,238,0.22), rgba(167,139,250,0.22));
                                                      border-color: rgba(34,211,238,0.7) !important;
                                                      box-shadow: 0 0 18px -4px rgba(34,211,238,0.7); }
.stTabs [data-testid="stTab"][aria-selected="true"] p { color: #f8fafc !important; }

/* Metric tiles */
div[data-testid="stMetric"] { background: linear-gradient(160deg, rgba(15,23,42,0.85), rgba(15,23,42,0.5));
                              border: 1px solid var(--line); border-radius: 14px; padding: 12px 14px; backdrop-filter: blur(10px); }
div[data-testid="stMetricLabel"] p { font-family: 'JetBrains Mono', monospace; font-size: 0.74rem !important; color: var(--muted);
                                     text-transform: uppercase; letter-spacing: 0.08em; }
div[data-testid="stMetricValue"] { font-family: 'JetBrains Mono', monospace; font-weight: 700; color: #f1f5f9; font-size: 1.7rem; }
.modebar { background: transparent !important; }
.modebar-btn path { fill: #64748b !important; }

/* Charts, tables, alerts */
div[data-testid="stPlotlyChart"] { background: linear-gradient(160deg, rgba(15,23,42,0.80), rgba(15,23,42,0.50));
                                   border: 1px solid var(--line); border-radius: 16px; padding: 8px; backdrop-filter: blur(10px); }
div[data-testid="stDataFrame"] { border: 1px solid var(--line); border-radius: 12px; overflow: hidden; }
div[data-testid="stAlert"] { border-radius: 12px; border: 1px solid var(--line); backdrop-filter: blur(8px); }
hr { border-color: rgba(148,163,184,0.15) !important; }
.foot { color: #64748b; font-size: 0.78rem; text-align: center; padding: 8px 0 18px 0; font-family: 'JetBrains Mono', monospace; }
</style>
""", unsafe_allow_html=True)

DATA = Path(__file__).parent / "data"
OUT = DATA / "outputs"
EXP = OUT / "experiments"
PACK = DATA / "pack"

POLICY_LABEL = {"BASELINE": "Nearest provider", "EARLIEST_SLOT": "Earliest appointment",
                "QTABLE": "Q-learning", "PPO": "PPO"}
POLICIES = list(POLICY_LABEL.values())
POLICY_COLORS = {"Nearest provider": "#38bdf8", "Earliest appointment": "#c084fc",
                 "Q-learning": "#fb923c", "PPO": "#34d399"}
SCENARIO_LABEL = {"baseline": "Baseline", "exit_pinecrest": "Pinecrest exit",
                  "exit_westchester": "Westchester exit (largest group)", "growth_20": "20% enrollment growth",
                  "exit_pinecrest_growth_20": "Pinecrest exit + 20% growth"}
MEASURE_COLORS = {"Geographic adequacy": "#38bdf8", "Appointment availability": "#fb923c",
                  "Realized access": "#34d399"}
# Same colors and words as the 3D map legend in AnyLogic (seats LEFT, not share used).
SEAT_COLORS = {"2 or more seats left": "#22c55e", "1 seat left": "#facc15",
               "Panel full": "#ef4444", "Left the network": "#64748b",
               "Recruited provider": "#a855f7"}
SEAT_SYMBOLS = {"2 or more seats left": "circle", "1 seat left": "square",
                "Panel full": "diamond", "Left the network": "x", "Recruited provider": "star"}
INK, MUTED, GRID = "#cbd5e1", "#94a3b8", "rgba(148,163,184,0.13)"
# Contract v2.5: waits are business days (42 CFR 422.112(a)(6)(i)(C)). Keep equal to the AnyLogic slider label.
WAIT_UNIT = "business days"


# --------------------------------------------------------------------------- loading
@st.cache_data
def load(path: str, **kw) -> pd.DataFrame:
    p = Path(path)
    if not p.exists():
        st.error(f"Missing file: {p.relative_to(DATA.parent)}")
        st.stop()
    return pd.read_csv(p, **kw)


def relabel(df: pd.DataFrame) -> pd.DataFrame:
    if "policy" in df.columns:
        df = df.copy()
        df["policy"] = df["policy"].map(lambda x: POLICY_LABEL.get(x, x))
    return df


kpi = relabel(load(str(OUT / "kpi_monthly.csv"))).drop_duplicates(["run_id", "month"])   # one run was exported twice
reqlog = relabel(load(str(OUT / "requests_log.csv"))).drop_duplicates(["run_id", "request_id"])
rl = relabel(load(str(OUT / "rl_training_log.csv")))
mc = relabel(load(str(EXP / "monte_carlo.csv")))
cmp_runs = relabel(load(str(EXP / "compare_runs.csv")))
cmp_sum = relabel(load(str(EXP / "compare_runs_summary.csv")))   # real: Andy's Python RL model, contract v2.5
sens = load(str(EXP / "sensitivity.csv"))
opt = load(str(EXP / "optimization.csv"))
opt["feasible"] = opt["feasible"].astype(bool)
# PlanCheck: chosen plans rerun on 20 seeds (Pinecrest exit). The files have no policy column, so each routing rule has its own file.
_pc = [load(str(EXP / "plan_check.csv")).assign(policy="Nearest provider")]
if (EXP / "plan_check_earliest.csv").exists():
    _pc.append(load(str(EXP / "plan_check_earliest.csv")).assign(policy="Earliest appointment"))
plan_check = pd.concat(_pc, ignore_index=True)


def plan_label(r):
    if r.slot_price <= 15:
        return "Recruiting only (no extra slots)"
    who = "everyone" if r.target_share >= 1 else f"top {r.target_share:.0%} busiest"
    return f"${r.slot_price:.0f} per slot, {r.apptsPerWeekScale:g}x, {who}"


plan_check["plan"] = plan_check.apply(plan_label, axis=1)
plans = (plan_check.groupby(["policy", "plan"])
         .agg(runs=("seed", "size"), cost=("total_cost", "mean"), accepting=("providers_accepting", "mean"),
              extra_slots=("extra_slots", "mean"), access=("realized_access_after_exit", "mean"),
              p05=("realized_access_after_exit", lambda s: s.quantile(0.05)),
              p95=("realized_access_after_exit", lambda s: s.quantile(0.95)),
              feasible=("feasible", "mean"))
         .reset_index())
calib = load(str(EXP / "calibration.csv"))
settings = load(str(DATA / "scenario_settings.csv"))
providers = load(str(PACK / "providers.csv"), dtype={"zip": str})
zips = load(str(PACK / "zips.csv"), dtype={"zip": str})
members = load(str(PACK / "members.csv"), dtype={"zip": str})
canals = load(str(PACK / "canal_cells.csv"))
bench = load(str(PACK / "validation_benchmarks.csv"))
grid = pd.read_csv(PACK / "county_grid.csv", header=None).to_numpy()

src = DATA / "DATA_SOURCE.txt"
IS_SAMPLE = (not src.exists()) or src.read_text().strip().lower() != "model"
SCENARIOS = list(settings["scenario"])
standards = load(str(PACK / "access_standards.csv")).set_index("specialty")
if "description" in settings.columns:
    desc = dict(zip(settings.scenario, settings.description))
else:
    desc = {}
LAB = {sc: SCENARIO_LABEL.get(sc, sc) for sc in SCENARIOS}


def style(fig, height=330, y_title=None, y_fmt=None, legend=True, hover="x unified"):
    fig.update_layout(template="plotly_dark", height=height, margin=dict(l=14, r=14, t=52, b=10),
                      font=dict(family="Inter, sans-serif", color=INK, size=13), legend_title_text="", hovermode=hover,
                      title_font=dict(family="Space Grotesk, sans-serif", size=15, color="#f1f5f9"),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      hoverlabel=dict(bgcolor="#0f172a", bordercolor="#22d3ee", font=dict(color="#e2e8f0")),
                      showlegend=legend, legend=dict(orientation="h", y=-0.28))
    fig.update_xaxes(gridcolor=GRID, linecolor="rgba(148,163,184,0.35)", zerolinecolor=GRID)
    fig.update_yaxes(gridcolor=GRID, linecolor="rgba(148,163,184,0.35)", zerolinecolor=GRID, title=y_title, tickformat=y_fmt)
    return fig


def year_summary(df):
    """Year summary of the monthly KPI rows for each scenario x policy (request-weighted)."""
    def f(g):
        w = np.maximum(g.requests.to_numpy(), 1)
        ra_h, ra_s = g.realized_access_higher.fillna(g.realized_access), g.realized_access_standard.fillna(g.realized_access)
        return pd.Series(dict(
            realized_access=np.average(g.realized_access.fillna(0), weights=w),
            geo_adequacy=g.geo_adequacy.mean(), appt_availability=g.appt_availability.mean(),
            avg_wait_days=g.avg_wait_days.mean(), gave_up_rate=np.average(g.gave_up_rate.fillna(0), weights=w),
            escalations=g.escalations.mean(), utilization=g.utilization.mean(),
            cost_per_member_month=g.cost_per_member_month.mean(),
            equity_gap=np.average(ra_s, weights=w) - np.average(ra_h, weights=w)))
    return df.groupby(["scenario", "policy"]).apply(f, include_groups=False).reset_index()


ann = year_summary(kpi)

# --------------------------------------------------------------------------- header
n_mc_seeds = int(mc.groupby(["scenario", "policy"]).seed.nunique().min())
st.markdown(f"""
<div class="hero">
  <div class="eyebrow"><span class="pulse"></span>Simulation results // South Florida Medicaid network</div>
  <h1>Provider Network Access and Cost</h1>
  <p>A South Florida Medicaid network from Fort Lauderdale to Homestead, simulated for one year in AnyLogic.
  When a provider group leaves or enrollment grows, which levers keep members seen on time: smarter routing,
  paid extra appointment slots, recruiting, or more network analysts?</p>
  <span class="badge">CAI4830C Simulation for Applied AI</span>
  <span class="badge">AnyLogic 8.9 discrete-event + agent-based</span>
  <span class="badge">Q-learning and PPO routing</span>
  <span class="badge">{n_mc_seeds}-seed Monte Carlo</span>
  <span class="badge">Synthetic members, public provider directories</span>
</div>
""", unsafe_allow_html=True)


def kcard(label, value, note, accent):
    return (f'<div class="kcard" style="--accent:{accent}"><div class="klabel">{label}</div>'
            f'<div class="kvalue">{value}</div><div class="knote">{note}</div></div>')


_cards = []
_w = mc.pivot_table(index=["scenario", "seed"], columns="policy", values="realized_access")
if {"Earliest appointment", "Nearest provider"} <= set(_w.columns):
    _gain = ((_w["Earliest appointment"] - _w["Nearest provider"]) * 100).groupby(level=0).mean()
    _cards.append(kcard("Smarter routing, no added cost", f"+{_gain.min():.1f} to +{_gain.max():.1f}<span class='unit'>pts</span>",
                        f"Earliest-appointment routing vs nearest provider, in every scenario ({n_mc_seeds} seeds each)", "#34d399"))
_pl = plans.set_index(["policy", "plan"])
_ro = "Recruiting only (no extra slots)"
if ("Earliest appointment", _ro) in _pl.index:
    r_ = _pl.loc[("Earliest appointment", _ro)]
    _cards.append(kcard("Best value plan", f"{r_.access:.1%}",
                        f"Earliest-appointment routing plus recruiting, about ${r_.cost / 1000:,.0f}K a year (Pinecrest exit, 20 seeds)", "#38bdf8"))
_paid = plans[(plans.policy == "Nearest provider") & (plans.plan.str.contains("everyone")) & (plans.plan != _ro)]
if len(_paid) and ("Nearest provider", _ro) in _pl.index:
    p_, b_ = _paid.sort_values("cost").iloc[-1], _pl.loc[("Nearest provider", _ro)]
    _cards.append(kcard("Paying everyone for extra slots", f"{(p_.access - b_.access) * 100:+.1f}<span class='unit'>pts</span>",
                        f"for ${p_.cost / 1e6:,.2f}M vs ${b_.cost / 1000:,.0f}K, because other patients fill most new slots", "#fb923c"))
_best = plans.sort_values("access").iloc[-1]
_cards.append(kcard("90% access target", f"{_best.access:.1%}<span class='unit'>best</span>",
                    f"No plan averaged 90% after the exit. Best: {_best.plan.lower()} with {_best.policy.lower()} routing", "#f472b6"))
st.markdown('<div class="kgrid">' + "".join(_cards) + "</div>", unsafe_allow_html=True)
if IS_SAMPLE:
    st.warning("SAMPLE DATA - made by a Python stand-in so the dashboard could be built before the AnyLogic "
               "model exists. The providers, map and members are David's real data pack; the results are not "
               "model results.")

tab_inputs, tab_kpis, tab_scen, tab_rl, tab_exp, tab_report = st.tabs(
    ["Inputs", "KPIs", "Scenarios", "RL comparison", "Experiments", "Report"])

# --------------------------------------------------------------------------- 1. Inputs
with tab_inputs:
    st.subheader("Choose the conditions")
    st.markdown("The AnyLogic model can't run inside this web page, so the dashboard works from the **saved runs** "
                "the model exported. Step 1 picks a saved scenario. Step 2 shows what other inputs would do, "
                "estimated from the sensitivity analysis.")
    st.markdown("#### Step 1 - Pick a saved scenario")
    c1, c2, c3 = st.columns(3)
    with c1:
        growth = st.slider("Enrollment growth (growthPct)", 0, 30, 0, 5, format="%d%%")
    with c2:
        exit_pick = st.selectbox("Provider group exit (day 120)",
                                 ["None", "Pinecrest Medical Group", "Westchester Medical Group"])
    with c3:
        policy = st.selectbox("Routing policy", POLICIES, index=3)
    saved_exit = settings["exitGroup"].fillna("").to_numpy()
    dist = np.abs(settings["growthPct"].to_numpy(float) - growth) / 30.0
    dist = dist + np.where(saved_exit == ("" if exit_pick == "None" else exit_pick), 0, 1.0)
    closest = SCENARIOS[int(np.argmin(dist))]
    scenario = closest
    exact = float(dist.min()) == 0.0
    if exact:
        st.success(f"Showing saved run: **{LAB[scenario]}** with **{policy}**.")
    else:
        st.warning(f"No saved run matches that exact mix, so the closest one is used: **{LAB[scenario]}** with **{policy}**.")
    _cur = ann[(ann.scenario == scenario) & (ann.policy == policy)].iloc[0]
    _ref = ann[(ann.scenario == scenario) & (ann.policy == "Nearest provider")].iloc[0]
    q1, q2, q3, q4 = st.columns(4)
    q1.metric("Realized access", f"{_cur.realized_access:.1%}", f"{(_cur.realized_access - _ref.realized_access) * 100:+.1f} pts vs Nearest provider")
    q2.metric(f"Average wait ({WAIT_UNIT})", f"{_cur.avg_wait_days:.1f}", f"{_cur.avg_wait_days - _ref.avg_wait_days:+.1f} vs Nearest provider", delta_color="inverse")
    q3.metric("Gave-up rate", f"{_cur.gave_up_rate:.1%}", f"{(_cur.gave_up_rate - _ref.gave_up_rate) * 100:+.1f} pts vs Nearest provider", delta_color="inverse")
    q4.metric("Cost per member per month", f"${_cur.cost_per_member_month:,.0f}")
    show = settings.copy()
    show["exitDay"] = show["exitDay"].map(lambda v: "" if pd.isna(v) else str(int(v)))
    show["exitGroup"] = show["exitGroup"].fillna("")

    st.caption("What each saved scenario means. The highlighted row is the one the KPIs, RL comparison and Experiments tabs are showing.")
    st.dataframe(show.style.apply(lambda r: ["background-color: rgba(34,211,238,0.16); color: #f8fafc; font-weight: 600" if r["scenario"] == scenario else "" for _ in r], axis=1)
                 .format({"backgroundShare": "{:.2f}", "growthPct": "{:.0f}"}),
                 hide_index=True, width="stretch")

    st.markdown("#### Step 2 - What if another input changes? (estimate from the sensitivity analysis)")
    WHATIF = {"apptsPerWeekScale": ("Appointments per week scale", 0.5, 2.0, 1.0, 0.25),
              "networkAnalysts": ("Network analysts", 1, 5, 2, 1),
              "gapThreshold": ("Gap threshold (escalations per 30 days)", 1, 20, 5, 1),
              "recruitSuccess": ("Recruit success (recruitSuccess)", 0.2, 1.0, 0.6, 0.1),
              "routineWaitDays": (f"Routine wait standard ({WAIT_UNIT})", 7, 45, 30, 1),
              "backgroundShare": ("Share of slots already taken by other patients (backgroundShare)", 0.0, 0.95, 0.8, 0.05)}
    shown_pars = [p_ for p_ in WHATIF if p_ in set(sens.parameter)]
    cols_ = st.columns(3)
    picks = {}
    for k_, p_ in enumerate(shown_pars):
        lab_, lo_, hi_, df_, stp_ = WHATIF[p_]
        tv_ = sens[sens.parameter == p_].value   # only offer values the sensitivity runs actually cover
        lo_, hi_ = max(lo_, float(tv_.min())), min(hi_, float(tv_.max()))
        with cols_[k_ % 3]:
            picks[p_] = st.slider(lab_, lo_, hi_, df_, stp_)
    est = 0.0
    parts = []
    for p_ in shown_pars:
        t_ = sens[sens.parameter == p_].sort_values("value")
        f_ = lambda v: float(np.interp(v, t_.value, t_.realized_access_mean))
        dlt = f_(picks[p_]) - f_(WHATIF[p_][3])
        est += dlt
        if abs(dlt) > 1e-9:
            parts.append(f"{WHATIF[p_][0]}: {dlt * 100:+.1f} pts")
    # Starting point = the sensitivity runs' own result at the default settings (the same for every input).
    ref_acc = float(np.mean([np.interp(WHATIF[p_][3], sens[sens.parameter == p_].sort_values("value").value,
                                       sens[sens.parameter == p_].sort_values("value").realized_access_mean)
                             for p_ in shown_pars])) if shown_pars else np.nan
    e1, e2 = st.columns(2)
    e1.metric("Estimated realized access (setting used in the sensitivity runs)", f"{(ref_acc + est):.1%}",
              f"{est * 100:+.1f} pts vs defaults", delta_color="normal")
    e2.markdown("**Where the change comes from:** " + ("; ".join(parts) if parts else "all inputs are at their defaults."))
    st.caption("Each input is read from the sensitivity runs on its own and the changes are added, so treat it as a "
               "rough guide, not a new simulation. To get an exact answer, run the AnyLogic model with those settings.")

srow = settings[settings.scenario == scenario].iloc[0]
EXIT_GROUP = srow.exitGroup if isinstance(srow.exitGroup, str) and srow.exitGroup else ""
EXIT_DAY = int(srow.exitDay) if "exitDay" in srow and pd.notna(srow.exitDay) and str(srow.exitDay) != "" else 120
EXIT_MONTH = int(min(12, EXIT_DAY // 30.4167 + 1))

# --------------------------------------------------------------------------- 2. KPIs
with tab_kpis:
    st.subheader(f"KPIs - {LAB[scenario]}, {policy}")
    cur = ann[(ann.scenario == scenario) & (ann.policy == policy)].iloc[0]
    ref = ann[(ann.scenario == scenario) & (ann.policy == "Nearest provider")].iloc[0]
    is_ref = policy == "Nearest provider"
    st.caption("Year averages from the seed-42 run. Arrows compare with the Nearest-provider rule in the same "
               "scenario (green = better). The Nearest-provider rule is the baseline, so it shows no arrows.")

    def d(x):
        # no arrow for the baseline itself or when the change rounds to zero
        return None if is_ref or float(x.split()[0].replace("+", "").replace(",", "")) == 0 else x

    t = st.columns(7)
    t[0].metric("Realized access", f"{cur.realized_access:.1%}", d(f"{(cur.realized_access - ref.realized_access) * 100:+.1f} pts"))
    t[1].metric("Avg wait", f"{cur.avg_wait_days:.1f} d", d(f"{cur.avg_wait_days - ref.avg_wait_days:+.1f} d"), delta_color="inverse")
    t[2].metric("Gave up", f"{cur.gave_up_rate:.1%}", d(f"{(cur.gave_up_rate - ref.gave_up_rate) * 100:+.1f} pts"), delta_color="inverse")
    t[3].metric("Escalations / mo", f"{cur.escalations:.0f}", d(f"{cur.escalations - ref.escalations:+.0f}"), delta_color="inverse")
    t[4].metric("Slot utilization", f"{cur.utilization:.1%}", d(f"{(cur.utilization - ref.utilization) * 100:+.1f} pts"), delta_color="off")
    t[5].metric("Cost / member / mo", f"${cur.cost_per_member_month:,.0f}", d(f"{cur.cost_per_member_month - ref.cost_per_member_month:+,.0f}"), delta_color="inverse")
    t[6].metric("Equity gap", f"{cur.equity_gap * 100:.1f} pts", d(f"{(cur.equity_gap - ref.equity_gap) * 100:+.1f} pts"),
                delta_color="inverse", help="Realized access of standard-need members minus higher-need members.")
    st.caption(
        f"**Realized access** (contract v2.5) scores every care request once. A request seen within the distance "
        f"limit and the wait standard ({WAIT_UNIT}) is a success in the month of its visit. Any other request is a "
        f"miss in the month it ended or passed the wait standard, whichever came first, so requests stuck in the "
        f"escalation queue count as misses. **Avg wait** is in {WAIT_UNIT}. **Slot utilization** = (our bookings + "
        f"other patients' bookings) / appointment slots.")

    m_sel = kpi[(kpi.scenario == scenario) & (kpi.policy == policy)]
    m_all = kpi[kpi.scenario == scenario]

    def vline(fig):
        if EXIT_GROUP:
            fig.add_vline(x=EXIT_MONTH, line_dash="dot", line_color=MUTED)
        return fig

    # the three kinds of access
    long = m_sel.melt(id_vars="month", value_vars=["geo_adequacy", "appt_availability", "realized_access"],
                      var_name="measure", value_name="share")
    long["measure"] = long["measure"].map({"geo_adequacy": "Geographic adequacy",
                                           "appt_availability": "Appointment availability",
                                           "realized_access": "Realized access"})
    f3 = px.line(long, x="month", y="share", color="measure", markers=True, color_discrete_map=MEASURE_COLORS,
                 title="Three kinds of access: paper adequacy vs what members actually get" +
                       (" (dotted line = group exit)" if EXIT_GROUP else ""))
    f3.update_traces(line=dict(width=2), marker=dict(size=7))
    f3.update_xaxes(dtick=1, title="Month")
    st.plotly_chart(style(vline(f3), height=340, y_fmt=".1%"), width="stretch")

    def line(df, y, title, fmt=None):
        f = px.line(df, x="month", y=y, color="policy", markers=True, color_discrete_map=POLICY_COLORS,
                    category_orders={"policy": POLICIES}, title=title)
        f.update_traces(line=dict(width=2), marker=dict(size=7))
        f.update_xaxes(dtick=1, title="Month")
        return style(vline(f), y_fmt=fmt)

    a, b = st.columns(2)
    a.plotly_chart(line(m_all, "realized_access", "Realized access by month", ".0%"), width="stretch")
    b.plotly_chart(line(m_all, "avg_wait_days", f"Average wait ({WAIT_UNIT})"), width="stretch")
    a, b = st.columns(2)
    a.plotly_chart(line(m_all, "escalations", "Escalations per month"), width="stretch")
    b.plotly_chart(line(m_all, "cost_per_member_month", "Cost per member per month ($)"), width="stretch")

    # equity and network capacity
    a, b = st.columns(2)
    eq = m_sel.melt(id_vars="month", value_vars=["realized_access_higher", "realized_access_standard"],
                    var_name="group", value_name="share")
    eq["group"] = eq["group"].map({"realized_access_higher": "Higher-need members",
                                   "realized_access_standard": "Standard-need members"})
    fe = px.line(eq, x="month", y="share", color="group", markers=True,
                 color_discrete_map={"Higher-need members": "#fb923c", "Standard-need members": "#38bdf8"},
                 title=f"Equity check: realized access by need tier ({policy})")
    fe.update_traces(line=dict(width=2), marker=dict(size=7))
    fe.update_xaxes(dtick=1, title="Month")
    a.plotly_chart(style(vline(fe), y_fmt=".1%"), width="stretch")
    fp = make_subplots(specs=[[{"secondary_y": False}]])
    fp.add_bar(x=m_sel.month, y=m_sel.recruits_activated, name="Recruits activated", marker_color="#a855f7",
               marker_line_color="#060a13", marker_line_width=2)
    fp.add_trace(go.Scatter(x=m_sel.month, y=m_sel.active_providers, name="Active providers (right axis)",
                            mode="lines+markers", line=dict(color="#38bdf8", width=2), yaxis="y2"))
    fp.update_layout(yaxis2=dict(overlaying="y", side="right", title="Active providers", showgrid=False, tickformat="d"),
                     title=f"Network size and recruiting ({policy})")
    fp.update_xaxes(dtick=1, title="Month")
    fp = style(vline(fp), y_title="Recruits activated")
    fp.update_yaxes(title_text="Active providers", secondary_y=None, selector=dict(overlaying="y"))
    fp.update_layout(yaxis2=dict(overlaying="y", side="right", title="Active providers", showgrid=False, tickformat=",d"))
    b.plotly_chart(fp, width="stretch")

    # escalation outcomes by specialty (from requests_log)
    run_ids = m_sel.run_id.unique()
    rl_ = reqlog[reqlog.run_id.isin(run_ids)].copy()
    rl_["month"] = np.minimum(12, (rl_.request_day // 30.4167 + 1)).astype(int)
    esc = rl_[rl_.outcome.isin(["escalated_seen", "unmet"])].groupby(["month", "specialty"]).size().reset_index(name="escalations")
    if len(esc):
        fx = px.bar(esc, x="month", y="escalations", color="specialty", barmode="stack",
                    title=f"Escalated requests by specialty ({policy})",
                    color_discrete_sequence=["#38bdf8", "#fb923c", "#34d399", "#c084fc", "#f472b6", "#22d3ee", "#facc15"])
        fx.update_traces(marker_line_color="#060a13", marker_line_width=2,
                         hovertemplate="<b>%{fullData.name}</b><br>Month %{x}: %{y} escalated<extra></extra>")
        fx.update_xaxes(dtick=1, title="Month")
        st.plotly_chart(style(fx, y_title="Requests", hover="closest"), width="stretch")
    else:
        fe = go.Figure(go.Bar(x=m_sel.month, y=m_sel.escalations, marker_color="#f472b6", marker_line_color="#060a13", marker_line_width=2,
                              hovertemplate="Month %{x}: %{y} escalated<extra></extra>"))
        fe.update_layout(title=f"Escalations per month ({policy}) - the by-specialty split was not exported for this run")
        fe.update_xaxes(dtick=1, title="Month")
        st.plotly_chart(style(fe, y_title="Escalations", legend=False, hover="closest"), width="stretch")

    # ----- network map: street map, click a provider, play the months
    st.markdown("#### Network map (green 2+ seats left, yellow 1, red panel full, purple recruited, gray left the network)")
    META = json.load(open(PACK / "grid_meta.json"))
    # Plain (offline) background: land and water drawn from the model's own 1-mile county grid (1 = water).
    _grid = pd.read_csv(PACK / "county_grid.csv", header=None).to_numpy()

    def _cell(r_, c_):
        n_ = META["lat_north"] - r_ * META["cell_deg_lat"]; w_ = META["lon_west"] + c_ * META["cell_deg_lon"]
        sl_, el_ = n_ - META["cell_deg_lat"], w_ + META["cell_deg_lon"]
        return [[w_, n_], [el_, n_], [el_, sl_], [w_, sl_], [w_, n_]]

    _wet = [[_cell(r_, c_)] for r_, c_ in zip(*np.where(_grid == 1))]
    _box = [[[META["lon_west"] - 1, META["lat_north"] + 1], [META["lon_west"] + 2, META["lat_north"] + 1],
             [META["lon_west"] + 2, META["lat_north"] - 2], [META["lon_west"] - 1, META["lat_north"] - 2],
             [META["lon_west"] - 1, META["lat_north"] + 1]]]
    PLAIN_LAYERS = [
        dict(sourcetype="geojson", type="fill", color="#0f172a", opacity=1.0, below="traces",
             source={"type": "Feature", "properties": {}, "geometry": {"type": "Polygon", "coordinates": _box}}),
        dict(sourcetype="geojson", type="fill", color="#0c4a6e", opacity=1.0, below="traces", fill=dict(outlinecolor="#0c4a6e"),
             source={"type": "Feature", "properties": {}, "geometry": {"type": "MultiPolygon", "coordinates": _wet}},
             )]
    pr = providers.set_index("provider_id").copy()
    # Dots sit at the center of their 1-mile grid cell (the model's own position), nudged a little so dots in one cell don't stack.
    jit = np.random.default_rng(42).uniform(-0.3, 0.3, size=(len(pr), 2))
    pr["map_lat"] = META["lat_north"] - (pr.grid_row + 0.5 + jit[:, 0]) * META["cell_deg_lat"]
    pr["map_lon"] = META["lon_west"] + (pr.grid_col + 0.5 + jit[:, 1]) * META["cell_deg_lon"]
    start = members.set_index("member_id")["start_provider_id"]
    seated0 = members.start_provider_id.value_counts()

    # The request log has only some of the saved runs. Use the exact run if it was logged; otherwise another policy
    # in the same scenario (and say so); otherwise show day-one seats only.
    have = set(reqlog.run_id.unique())
    exact = [r_ for r_ in m_sel.run_id.unique() if r_ in have]
    same_scen = [r_ for r_ in kpi[kpi.scenario == scenario].run_id.unique() if r_ in have]
    if exact:
        map_runs, map_note = exact, None
    elif same_scen:
        map_runs = same_scen[:1]
        map_policy = kpi[kpi.run_id == map_runs[0]].policy.iloc[0]
        map_note = (f"The model did not export a request log for {policy} in this scenario, so the map uses the "
                    f"{map_policy} run of the same scenario.")
    else:
        map_runs = []
        map_note = ("The model did not export a request log for this scenario, so the map shows day-one seats only "
                    "and does not change by month.")
    map_log = reqlog[reqlog.run_id.isin(map_runs)].copy()
    map_log["month"] = np.minimum(12, (map_log.request_day // 30.4167 + 1)).astype(int)

    def network_state(mo):
        log = map_log[(map_log.month <= mo) & rl_.outcome.isin(["seen", "escalated_seen"]) & rl_.provider_id.notna()].copy()
        log["start"] = log.member_id.map(start)
        newpat = log[log.provider_id != log.start].drop_duplicates(["provider_id", "member_id"])
        used = newpat.groupby("provider_id").size()
        shown = pr[(pr.in_network == 1) | pr.index.isin(used.index)].copy()
        # Seats left = new-patient panel seats - members already seated on day one - new patients booked since.
        # This is the same number the 3D map colors by (panelSeatsLeft in the model).
        rec_seats = shown.specialty.map(standards["recruit_seats"])
        shown["seats"] = np.where(shown.recruitable == 1, rec_seats, shown.new_panel_seats).astype(int)
        shown["used"] = used.reindex(shown.index).fillna(0).astype(int)
        shown["day_one"] = seated0.reindex(shown.index).fillna(0).astype(int)
        shown["seats_left"] = (shown.seats - shown.day_one - shown.used).clip(lower=0)

        def cat(r):
            if EXIT_GROUP and r.group_name == EXIT_GROUP and mo >= EXIT_MONTH and r.in_network == 1:
                return "Left the network"
            if r.recruitable == 1:
                return "Recruited provider"
            if r.seats_left >= 2:
                return "2 or more seats left"
            return "1 seat left" if r.seats_left == 1 else "Panel full"

        shown["status"] = shown.apply(cat, axis=1)
        return shown

    def status_traces(df):
        out = []
        for status in SEAT_COLORS:
            g = df[df.status == status]
            out.append(go.Scattermap(
                lat=g.map_lat, lon=g.map_lon, mode="markers", name=f"{status} ({len(g)})",
                marker=dict(size=(8 + 2 * np.minimum(g.used, 4)).to_numpy(), color=SEAT_COLORS[status], opacity=0.95),
                customdata=np.stack([g.index, g.specialty, g.group_name, g.seats_left, g.seats, g["name"]], axis=1),
                hovertemplate="<b>%{customdata[5]}</b> - %{customdata[1]}<br>%{customdata[0]} - %{customdata[2]}<br>"
                              "%{customdata[3]} of %{customdata[4]} new-patient seats left<extra></extra>"))
        return out

    def map_fig(shown, mo, street, selected=None, spec=None):
        """spec = list of specialties; when given, the figure carries a Play button that animates months 1-12 in the browser."""
        fm = go.Figure()
        fm.add_trace(go.Scattermap(lat=zips.map_lat, lon=zips.map_lon, mode="text", text=zips.area,
                                   textfont=dict(size=11, color="#94a3b8"), hoverinfo="skip", showlegend=False))
        for t in status_traces(shown):
            fm.add_trace(t)
        if selected is not None and selected in shown.index:
            r = shown.loc[selected]
            fm.add_trace(go.Scattermap(lat=[r.map_lat], lon=[r.map_lon], mode="markers", hoverinfo="skip", showlegend=False,
                                       marker=dict(size=26, color="rgba(25,25,25,0)")))
            fm.add_trace(go.Scattermap(lat=[r.map_lat], lon=[r.map_lon], mode="markers", hoverinfo="skip", showlegend=False,
                                       marker=dict(size=19, color="#f8fafc")))
            fm.add_trace(go.Scattermap(lat=[r.map_lat], lon=[r.map_lon], mode="markers", hoverinfo="skip", showlegend=False,
                                       marker=dict(size=13, color=SEAT_COLORS[r.status])))
        fm.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", height=720, margin=dict(l=0, r=0, t=0, b=0), hovermode="closest",
                         map=dict(style="carto-darkmatter" if street else "white-bg", layers=[] if street else PLAIN_LAYERS,
                                  center=dict(lat=25.83, lon=-80.30), zoom=9.0),
                         legend=dict(orientation="h", y=0.01, x=0.01, bgcolor="rgba(6,10,19,0.80)", font=dict(color="#e2e8f0")), legend_title_text="")
        if spec is not None:
            tr_idx = list(range(1, 1 + len(SEAT_COLORS)))
            label = lambda k: [dict(text=f"<b>Month {k}</b>", x=0.99, y=0.99, xref="paper", yref="paper", xanchor="right",
                                    yanchor="top", showarrow=False, font=dict(size=16, color="#e2e8f0"), bgcolor="rgba(6,10,19,0.80)")]
            fm.update_layout(annotations=label(mo))
            frames = []
            for k in range(1, 13):
                fk = network_state(k)
                frames.append(go.Frame(name=str(k), data=status_traces(fk[fk.specialty.isin(spec)]), traces=tr_idx,
                                       layout=go.Layout(annotations=label(k))))
            fm.frames = frames
            fm.update_layout(updatemenus=[dict(
                type="buttons", direction="left", x=0.01, y=0.99, xanchor="left", yanchor="top", showactive=False,
                bgcolor="#0f172a", bordercolor="#22d3ee", font=dict(color="#e2e8f0"), pad=dict(l=6, r=6, t=4, b=4),
                buttons=[dict(label="Play the year", method="animate",
                              args=[[str(k) for k in range(1, 13)],
                                    dict(frame=dict(duration=900, redraw=True), transition=dict(duration=0),
                                         fromcurrent=False, mode="immediate")]),
                         dict(label="Pause", method="animate",
                              args=[[None], dict(frame=dict(duration=0, redraw=False), transition=dict(duration=0),
                                                 mode="immediate")])])])
        return fm

    zips = zips.copy()
    zips["map_lat"] = META["lat_north"] - (zips.grid_row + 0.5) * META["cell_deg_lat"]
    zips["map_lon"] = META["lon_west"] + (zips.grid_col + 0.5) * META["cell_deg_lon"]

    c_a, c_b = st.columns([4, 1.6])
    mo = c_a.slider("Show the network at the end of month", 1, 12, 12, key="map_month")
    street = c_b.toggle("Street map", value=True, help="On: a street map (needs internet). Off: a plain map with land and water from the model grid.")
    m1, m2 = st.columns([3, 2])
    all_specs = sorted(network_state(12).specialty.unique())
    with m2:
        sp = st.multiselect("Specialty (the map shows only these)", all_specs, default=all_specs, key="map_spec")
    slot = m1.empty()
    shown_all = network_state(mo)
    shown = shown_all[shown_all.specialty.isin(sp)]
    chosen = st.session_state.get("pick_provider")
    ev = slot.plotly_chart(map_fig(shown, mo, street, selected=chosen, spec=sp), key="netmap", on_select="rerun",
                           selection_mode="points", width="stretch")
    pts = ev.selection.points if (ev is not None and getattr(ev, "selection", None)) else []
    if pts and pts[0].get("customdata"):
        clicked = pts[0]["customdata"][0]
        if clicked in shown_all.index and clicked != chosen:
            st.session_state["pick_provider"] = clicked
            st.rerun()
    if not sp:
        m1.warning("No specialty selected, so there are no dots. Pick at least one specialty on the right.")
    if map_note:
        m1.info(map_note)
    m1.caption(f"Month {mo}: {len(shown)} of {len(shown_all)} providers shown. Bigger dots = more new patients booked so far (small to large). Click a dot to see that provider, or press Play the year on the map. "
               "Dots sit in their 1-mile grid cell, as in the model, not at the office address. Provider names are made up.")
    with m2:
        options = ["(none)"] + list(shown.sort_index().index)
        cur = st.session_state.get("pick_provider")
        pick = st.selectbox("Provider", options, index=options.index(cur) if cur in options else 0)
        if pick != "(none)" and pick != cur:
            st.session_state["pick_provider"] = pick
            st.rerun()
        if cur in shown.index:
            r = shown.loc[cur]
            with st.container(border=True):
                st.markdown(f"**{r['name']}** - {r.specialty}  \n{cur} - {r.group_name}, {r.city}")
                k1, k2, k3 = st.columns(3)
                k1.metric("Status", r.status)
                k2.metric("Seats left", f"{r.seats_left} of {r.seats}")
                k3.metric("New patients booked", int(r.used))
                st.caption(f"Hours {int(r.open_hour)}:00 to {int(r.close_hour)}:00 - Languages: {r.languages} - "
                           f"Group exit month: {EXIT_MONTH if (EXIT_GROUP and r.group_name == EXIT_GROUP) else 'none'}")
        st.markdown("**All providers** (seats left = new-patient panel seats - members seated on day one - new patients booked since)")
        tbl = shown.reset_index()[["provider_id", "specialty", "group_name", "status", "seats_left", "seats"]]
        st.dataframe(tbl.sort_values(["seats_left", "provider_id"]), hide_index=True, height=360, width="stretch")

# --------------------------------------------------------------------------- 3. Scenarios
with tab_scen:
    st.subheader("Scenarios (Monte Carlo means with 95% intervals)")
    labels = {"realized_access": "Realized access", "avg_wait_days": f"Average wait ({WAIT_UNIT})",
              "gave_up_rate": "Gave-up rate", "escalations": "Escalations (year total)",
              "cost_per_member_month": "Cost per member per month ($)"}
    metric = st.selectbox("Metric", list(labels), format_func=labels.get)
    g = mc.groupby(["scenario", "policy"])[metric].agg(["mean", "std", "count"]).reset_index()
    g["half"] = 1.96 * g["std"] / np.sqrt(g["count"])
    fb = go.Figure()
    for k, pol in enumerate(POLICIES):
        gg = g[g.policy == pol].set_index("scenario").reindex(SCENARIOS)
        fb.add_trace(go.Scatter(x=np.arange(len(SCENARIOS)) + (k - 1.5) * 0.15, y=gg["mean"], mode="markers", name=pol,
                                marker=dict(size=12, color=POLICY_COLORS[pol], line=dict(width=2, color="#060a13")),
                                error_y=dict(type="data", array=gg["half"], color=POLICY_COLORS[pol], thickness=2)))
    fb.update_xaxes(tickvals=list(range(len(SCENARIOS))), ticktext=[LAB[x] for x in SCENARIOS])
    fb.update_layout(title=f"{labels[metric]} by scenario (dots = mean of {int(g['count'].max())} runs, bars = 95% interval)")
    st.plotly_chart(style(fb, height=380, hover="closest",
                          y_fmt=".1%" if metric in ("realized_access", "gave_up_rate") else None), width="stretch")

    st.markdown("#### Baseline vs improved")
    st.caption("Baseline = the nearest-provider rule. Improved = a smarter routing policy in the same scenario.")
    k1, k2 = st.columns(2)
    scen_pick = k1.selectbox("Scenario", SCENARIOS, index=min(1, len(SCENARIOS) - 1), format_func=LAB.get, key="scen_pick")
    pol_pick = k2.selectbox("Improved policy", POLICIES[1:], index=2, key="scen_pol")
    b0 = mc[(mc.scenario == scen_pick) & (mc.policy == "Nearest provider")][list(labels)].mean()
    b1 = mc[(mc.scenario == scen_pick) & (mc.policy == pol_pick)][list(labels)].mean()
    fmt = {"realized_access": "{:.1%}", "avg_wait_days": "{:.2f}", "gave_up_rate": "{:.2%}",
           "escalations": "{:.0f}", "cost_per_member_month": "{:.2f}"}
    comp = pd.DataFrame({"KPI": [labels[k] for k in labels],
                         "Baseline (Nearest provider)": [fmt[k].format(b0[k]) for k in labels],
                         f"Improved ({pol_pick})": [fmt[k].format(b1[k]) for k in labels],
                         "Change": [(f"{(b1[k] - b0[k]) * 100:+.1f} pts" if k in ("realized_access", "gave_up_rate")
                                    else f"{b1[k] - b0[k]:+.2f}") for k in labels]})
    st.dataframe(comp, hide_index=True, width="stretch")
    if len(opt) and opt.feasible.any():
        bo = opt[opt.feasible].sort_values("total_cost").iloc[0]
        st.info(f"Cheapest design that meets the access target after the exit (from the optimization): "
                f"{int(bo.networkAnalysts)} analysts, appointments scale {bo.apptsPerWeekScale}, gap threshold "
                f"{int(bo.gapThreshold)} - total cost ${bo.total_cost:,.0f}.")

    st.markdown("#### All scenarios and policies")
    wide = g.pivot(index="scenario", columns="policy", values="mean").reindex(SCENARIOS)[[p_ for p_ in POLICIES if p_ in set(g.policy)]]
    wide.index = [LAB[x] for x in wide.index]
    _f = {"realized_access": "{:.1%}", "gave_up_rate": "{:.2%}", "avg_wait_days": "{:.2f}",
          "escalations": "{:.0f}", "cost_per_member_month": "${:.2f}"}[metric]
    st.dataframe(wide.map(_f.format), width="stretch")
    st.download_button("Download this table (CSV)", wide.round(4).to_csv().encode(), "scenario_policy_means.csv", "text/csv")

# --------------------------------------------------------------------------- 4. RL comparison
with tab_rl:
    st.subheader("Q-learning vs PPO")
    st.caption("Training curves are real, from the team's Python RL model (Dec 5 run). Q-learning and PPO were trained "
               "in the same simulated setting; their final results are below.")
    win = st.slider("Smoothing window (episodes)", 1, 50, 15)
    r = rl.sort_values(["policy", "episode"]).copy()
    for c in ("total_reward", "realized_access"):
        r[c + "_s"] = r.groupby("policy")[c].transform(lambda s: s.rolling(win, min_periods=1).mean())
    a, b = st.columns(2)
    f1 = px.line(r, x="episode", y="total_reward_s", color="policy", color_discrete_map=POLICY_COLORS,
                 title="Learning curve: total reward per episode (higher is better)")
    f1.update_xaxes(title="Training episode")
    a.plotly_chart(style(f1, y_title="Smoothed reward"), width="stretch")
    f2 = px.line(r, x="episode", y="realized_access_s", color="policy", color_discrete_map=POLICY_COLORS,
                 title="Realized access during training")
    f2.update_xaxes(title="Training episode")
    b.plotly_chart(style(f2, y_fmt=".1%"), width="stretch")
    fin = r.groupby("policy").apply(lambda g_: g_.tail(30)[["total_reward", "realized_access"]].mean(),
                                    include_groups=False)
    c1, c2 = st.columns(2)
    c1.metric("Q-learning, last 30 episodes", f"reward {fin.loc['Q-learning', 'total_reward']:.0f}")
    c2.metric("PPO, last 30 episodes", f"reward {fin.loc['PPO', 'total_reward']:.0f}")

    st.markdown("#### Final results: 200 seeds per scenario and policy (Python RL model, contract v2.5)")
    st.caption("Access is the share of care requests seen within the distance and wait standards; differences are in "
               "percentage points. Same seeds for every policy.")
    cs = cmp_sum[cmp_sum.scenario == scenario].set_index("policy").reindex(POLICIES)
    tbl = pd.DataFrame({
        "Realized access": (cs.access * 100).map("{:.2f}%".format),
        "95% interval": [f"{lo*100:.2f}% to {hi*100:.2f}%" for lo, hi in zip(cs.access_ci95_low, cs.access_ci95_high)],
        "Points vs Earliest appointment": [f"{d*100:+.2f} ({lo*100:+.2f} to {hi*100:+.2f})"
                                           for d, lo, hi in zip(cs.diff_vs_EARLIEST_SLOT, cs.diff_vs_EARLIEST_SLOT_ci95_low,
                                                                cs.diff_vs_EARLIEST_SLOT_ci95_high)],
        "Equity gap (points)": (cs.need_gap * 100).map("{:.2f}".format),
        f"Average wait ({WAIT_UNIT})": cs.avg_wait_days.map("{:.2f}".format),
        "Gave up": (cs.gave_up_rate * 100).map("{:.2f}%".format)})
    st.dataframe(tbl, width="stretch")
    allc = cmp_sum.copy()
    allc["half"] = (allc.access_ci95_high - allc.access_ci95_low) / 2
    fcr = go.Figure()
    for pol in POLICIES:
        gg = allc[allc.policy == pol].set_index("scenario").reindex(SCENARIOS)
        fcr.add_trace(go.Bar(x=[LAB[x] for x in SCENARIOS], y=gg.access, name=pol, marker_color=POLICY_COLORS[pol],
                             error_y=dict(type="data", array=gg.half, color="#94a3b8", thickness=1.5)))
    fcr.update_layout(barmode="group", title="Realized access, all scenarios (bars = 95% interval)")
    fcr.update_yaxes(range=[0.80, 0.93])
    st.plotly_chart(style(fcr, height=360, y_title="Realized access", y_fmt=".0%", hover="closest"), width="stretch")
    st.caption("The vertical axis starts at 80% so the differences are visible.")

    st.markdown(f"#### KPIs side by side - {LAB[scenario]}")
    sub = mc[mc.scenario == scenario].groupby("policy")[list(labels)].mean().reindex(POLICIES)
    # Equity check. Preferred: paired comparison over the Monte Carlo seeds (same seeds for every policy).
    # A policy is rejected only if its gap (standard minus higher-need access) is WIDER than baseline's
    # with 95% confidence (lower end of the interval above zero).
    verdict, change_txt, gap_txt = {}, {}, {}
    if {"realized_access_higher", "realized_access_standard"} <= set(mc.columns):
        e = mc[mc.scenario == scenario].copy()
        e["gap"] = (e.realized_access_standard - e.realized_access_higher) * 100
        piv = e.pivot(index="seed", columns="policy", values="gap")
        for p in POLICIES:
            if p not in piv.columns:
                gap_txt[p], change_txt[p], verdict[p] = "", "", "no runs yet"
                continue
            gap_txt[p] = f"{piv[p].mean():.2f}"
            if p == "Nearest provider":
                verdict[p], change_txt[p] = "Baseline", ""
                continue
            diff = (piv[p] - piv["Nearest provider"]).dropna()
            half = 1.96 * diff.std() / np.sqrt(len(diff))
            change_txt[p] = f"{diff.mean():+.2f} (95%: {diff.mean() - half:+.2f} to {diff.mean() + half:+.2f})"
            verdict[p] = ("REJECTED - gap is significantly wider than baseline" if diff.mean() - half > 0
                          else "OK - gap not significantly wider than baseline")
        gap_note = f"paired over {len(piv)} Monte Carlo seeds"
    else:
        g1 = ann[ann.scenario == scenario].set_index("policy").equity_gap.reindex(POLICIES) * 100
        for p in POLICIES:
            gap_txt[p] = f"{g1[p]:.2f}"
            change_txt[p] = "" if p == "Nearest provider" else f"{g1[p] - g1['Nearest provider']:+.2f}"
            verdict[p] = "Baseline" if p == "Nearest provider" else "single seed only - add equity columns to monte_carlo.csv"
        gap_note = "single seed-42 run"
    table = pd.DataFrame({
        "Realized access": sub.realized_access.map("{:.1%}".format),
        f"Wait ({WAIT_UNIT})": sub.avg_wait_days.map("{:.2f}".format),
        "Gave up": sub.gave_up_rate.map("{:.2%}".format),
        "Escalations / yr": sub.escalations.map("{:.0f}".format),
        "Cost / member / mo": sub.cost_per_member_month.map("${:,.2f}".format),
        "Equity gap (pts)": pd.Series(gap_txt),
        "Gap change vs baseline (pts)": pd.Series(change_txt),
        "Equity check": pd.Series(verdict)})
    st.dataframe(table, width="stretch")
    st.caption(f"Rule from our plan: a policy that widens the access gap for higher-need members compared "
               f"with the baseline is rejected. Gap = standard-need access minus higher-need access, {gap_note}.")

    # David's request: report the window after the group exit and the higher vs standard gap for each policy
    st.markdown("#### After the group exit (seed-42 run, months from the exit to the end of the year)")
    if EXIT_GROUP:
        post = kpi[(kpi.scenario == scenario) & (kpi.month >= EXIT_MONTH)]
        pw = post.groupby("policy").apply(
            lambda g_: pd.Series(dict(
                access=np.average(g_.realized_access.fillna(0), weights=np.maximum(g_.requests, 1)),
                higher=np.average(g_.realized_access_higher.fillna(g_.realized_access).fillna(0), weights=np.maximum(g_.requests, 1)),
                standard=np.average(g_.realized_access_standard.fillna(g_.realized_access).fillna(0), weights=np.maximum(g_.requests, 1)),
                wait=g_.avg_wait_days.mean(), gave_up=np.average(g_.gave_up_rate.fillna(0), weights=np.maximum(g_.requests, 1)))),
            include_groups=False).reindex([p for p in POLICIES if p in set(post.policy)])
        st.dataframe(pd.DataFrame({
            "Realized access": pw.access.map("{:.1%}".format),
            "Higher-need": pw.higher.map("{:.1%}".format), "Standard-need": pw.standard.map("{:.1%}".format),
            "Gap (pts)": ((pw.standard - pw.higher) * 100).map("{:.1f}".format),
            f"Avg wait ({WAIT_UNIT})": pw.wait.map("{:.1f}".format), "Gave up": pw.gave_up.map("{:.1%}".format)}),
            width="stretch")
        st.caption("If the learned policies only tie the Earliest-appointment rule, that is a finding: they discover the "
                   "earliest-appointment rule on their own, and routing cannot create capacity, so recovery after an exit "
                   "depends on recruiting and slots.")
    else:
        st.info("Pick a scenario with a group exit (Inputs tab) to see the window after the exit.")

# --------------------------------------------------------------------------- 5. Experiments
with tab_exp:
    st.subheader("Simulation experiments")
    t_plan, t_opt, t_cmp, t_mc, t_sens, t_cal = st.tabs(["Plan check (20 seeds)", "Optimization search", "Compare runs",
                                                         "Monte Carlo", "Sensitivity", "Calibration and validation"])

    with t_plan:
        st.markdown("**Which plan buys the most access after the Pinecrest exit?** Each plan was rerun on the same 20 seeds "
                    "under both routing rules. The optimization search ranks designs on seed 42 alone, so this is the honest "
                    "comparison. Extra appointment slots are offered at a price per slot; providers say yes along an S-curve "
                    "(nobody at $15, everybody at $50), and only those who say yes add slots.")
        fp_ = go.Figure()
        SHIFT = {"Nearest provider": 0.965, "Earliest appointment": 1.035}   # nudge the two routing rules apart on the log axis
        pv_ = plans.copy()
        pv_["x"] = pv_.cost * pv_.policy.map(SHIFT)
        pv_["short"] = pv_.plan.str.replace(" (no extra slots)", "", regex=False).str.replace(", 1.25x", "", regex=False) \
                                .str.replace(", 1.2x", "", regex=False).str.replace(" per slot", "", regex=False)
        top_ = pv_.sort_values("access").groupby("plan").tail(1).set_index("plan")
        for plan_ in pv_.plan.unique():
            pp_ = pv_[pv_.plan == plan_].set_index("policy")
            if {"Nearest provider", "Earliest appointment"} <= set(pp_.index):
                a_, b_ = pp_.loc["Nearest provider"], pp_.loc["Earliest appointment"]
                # log axis: annotation x positions are given as log10 of the value
                fp_.add_annotation(x=np.log10(b_.x), y=b_.access, ax=np.log10(a_.x), ay=a_.access,
                                   xref="x", yref="y", axref="x", ayref="y", standoff=9, startstandoff=9,
                                   showarrow=True, arrowhead=3, arrowsize=1.3, arrowwidth=2, arrowcolor="#22d3ee", text="")
        for pol_ in ["Nearest provider", "Earliest appointment"]:
            g_ = pv_[pv_.policy == pol_]
            if not len(g_):
                continue
            fp_.add_trace(go.Scatter(
                x=g_.x, y=g_.access, mode="markers", name=f"{pol_} routing",
                marker=dict(size=16, color=POLICY_COLORS[pol_], line=dict(width=2, color="#060a13")),
                error_y=dict(type="data", symmetric=False, array=g_.p95 - g_.access, arrayminus=g_.access - g_.p05,
                             color=POLICY_COLORS[pol_], thickness=1.5, width=6),
                customdata=np.stack([g_.plan, g_.accepting, g_.extra_slots, g_.feasible, g_.cost], axis=1),
                hovertemplate="<b>%{customdata[0]}</b><br>Realized access after the exit: %{y:.1%}<br>Cost: $%{customdata[4]:,.0f}<br>"
                              "Providers accepting extra hours: %{customdata[1]:.0f}<br>Extra slots: %{customdata[2]:,.0f}<br>"
                              "Seeds reaching 90%: %{customdata[3]:.0%}<extra></extra>"))
        fp_.add_trace(go.Scatter(x=top_.x * 1.07, y=top_.access + 0.0012, mode="text", text=top_.short, textposition="top right",
                                 textfont=dict(size=12, color="#cbd5e1"), hoverinfo="skip", showlegend=False))
        fp_.add_hline(y=0.90, line_dash="dash", line_color="#f472b6", annotation_text="90% target", annotation_position="top left")
        fp_.update_xaxes(type="log", title="Total cost per year (log scale)", tickvals=[1e5, 2.5e5, 5e5, 1e6],
                         ticktext=["$100K", "$250K", "$500K", "$1M"], range=[np.log10(7.5e4), np.log10(1.7e6)])
        fp_.update_layout(title="Cost vs realized access after the exit")
        st.plotly_chart(style(fp_, height=460, y_title="Realized access after the exit", y_fmt=".1%", hover="closest"),
                        width="stretch")
        show_ = plans.sort_values(["policy", "cost"], ascending=[False, True]).rename(columns={
            "policy": "Routing", "plan": "Plan", "runs": "Seeds", "cost": "Mean cost", "accepting": "Providers accepting",
            "extra_slots": "Extra slots", "access": "Access after exit", "p05": "5th pct", "p95": "95th pct",
            "feasible": "Seeds reaching 90%"})
        st.dataframe(show_.style.format({"Mean cost": "${:,.0f}", "Providers accepting": "{:.0f}", "Extra slots": "{:,.0f}",
                                         "Access after exit": "{:.1%}", "5th pct": "{:.1%}", "95th pct": "{:.1%}",
                                         "Seeds reaching 90%": "{:.0%}"}),
                     hide_index=True, width="stretch")
        st.caption("Dots are the mean of 20 seeds, bars run from the 5th to the 95th percentile, and arrows show the switch to "
                   "earliest-appointment routing. Every arrow points up, so earliest-appointment routing helps every plan at no extra cost. "
                   "Moving right (paying for more slots) helps much less, because providers' other patients take most of "
                   "the new slots.")

    with t_opt:
        st.markdown("**Goal:** minimize total cost (analysts + recruits + extra appointment slots) while realized access "
                    "after the group exit stays at or above the target (90% in the contract). "
                    "`recruitSuccess` is fixed at 0.6 because the plan can't control it.")
        o = opt.copy()
        o["Result"] = np.where(o.feasible, "Meets access target", "Misses access target")
        feas = o[o.feasible]
        fo = px.scatter(o, x="realized_access_after_exit", y="total_cost", color="Result",
                        color_discrete_map={"Meets access target": "#22d3ee", "Misses access target": "#475569"},
                        hover_data=[c_ for c_ in ["iteration", "apptsPerWeekScale", "networkAnalysts", "gapThreshold",
                                                  "slot_price", "target_share", "providers_accepting"] if c_ in o.columns],
                        title="Each dot is one design tried (seed 42 only; see Plan check for 20-seed averages)")
        fo.update_traces(marker=dict(size=10, line=dict(width=1.5, color="#060a13")))
        if len(feas):
            best = feas.sort_values("total_cost").iloc[0]
            fo.add_trace(go.Scatter(x=[best.realized_access_after_exit], y=[best.total_cost], mode="markers",
                                    name="Cheapest design that meets the target",
                                    marker=dict(size=18, symbol="star", color="#facc15", line=dict(width=1.5, color="#060a13"))))
            st.success(f"Cheapest design that meets the target: appointments scale **{best.apptsPerWeekScale}**, analysts "
                       f"**{int(best.networkAnalysts)}**, gap threshold **{int(best.gapThreshold)}** -> total cost "
                       f"**${best.total_cost:,.0f}**, realized access after the exit **{best.realized_access_after_exit:.1%}**.")
        else:
            st.warning("No design met the access target in these runs.")
        fo.add_vline(x=0.90, line_dash="dash", line_color="#f472b6", annotation_text="90% target",
                     annotation_position="top right")
        fo.update_xaxes(title="Realized access after the exit", tickformat=".0%")
        st.plotly_chart(style(fo, height=360, hover="closest", y_title="Total cost ($)", y_fmt=",.0f"), width="stretch")
        st.dataframe(o.sort_values(["feasible", "total_cost"], ascending=[False, True]).head(10).drop(columns="Result"),
                     hide_index=True, width="stretch")

    with t_cmp:
        st.markdown(f"Same scenario (**{LAB[scenario]}**), same seed for every policy (one saved run each; "
                    f"see Monte Carlo for many seeds).")
        c = cmp_runs[cmp_runs.scenario == scenario]
        st.dataframe(c.drop(columns="scenario").set_index("policy").reindex(POLICIES).round(4), width="stretch")

    with t_mc:
        mm = mc[mc.scenario == scenario]
        st.markdown(f"**{mm.seed.nunique()} replications** for **{LAB[scenario]}**.")
        fmc = px.box(mm, x="policy", y="realized_access", color="policy", color_discrete_map=POLICY_COLORS,
                     category_orders={"policy": POLICIES}, points="outliers")
        st.plotly_chart(style(fmc, height=340, y_title="Realized access", y_fmt=".1%", legend=False, hover="closest"), width="stretch")
        gg = mm.groupby("policy")["realized_access"].agg(["mean", "std", "count"]).reindex(POLICIES)
        half = 1.96 * gg["std"] / np.sqrt(gg["count"])
        st.dataframe(pd.DataFrame({"Mean": gg["mean"].map("{:.2%}".format), "95% interval low": (gg["mean"] - half).map("{:.2%}".format),
                                   "95% interval high": (gg["mean"] + half).map("{:.2%}".format),
                                   "Replications": gg["count"].astype(int)}), width="stretch")

    with t_sens:
        st.markdown("Realized access as one input changes (line = mean, band = 5th to 95th percentile).")
        pars = list(dict.fromkeys(sens.parameter))
        n_rows = int(np.ceil(len(pars) / 3))
        fs = make_subplots(rows=n_rows, cols=3, subplot_titles=pars, vertical_spacing=0.16)
        for k, par in enumerate(pars):
            s_ = sens[sens.parameter == par].sort_values("value")
            rr, cc = k // 3 + 1, k % 3 + 1
            fs.add_trace(go.Scatter(x=list(s_.value) + list(s_.value[::-1]),
                                    y=list(s_.realized_access_p95) + list(s_.realized_access_p05[::-1]),
                                    fill="toself", fillcolor="rgba(34,211,238,0.14)", line=dict(width=0),
                                    hoverinfo="skip", showlegend=False), row=rr, col=cc)
            fs.add_trace(go.Scatter(x=s_.value, y=s_.realized_access_mean, mode="lines+markers",
                                    line=dict(color="#22d3ee", width=2.5), marker=dict(size=8, color="#22d3ee"), showlegend=False), row=rr, col=cc)
        fs.update_yaxes(tickformat=".1%", gridcolor=GRID)
        fs.update_xaxes(gridcolor=GRID)
        fs.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                         font=dict(family="Inter, sans-serif", color=INK), height=260 * n_rows, margin=dict(l=10, r=10, t=50, b=10), hovermode="x")
        st.plotly_chart(fs, width="stretch")
        rg = sens.groupby("parameter").realized_access_mean.agg(lambda x: x.max() - x.min()).sort_values(ascending=False)
        st.dataframe(pd.DataFrame({"Change in mean access across the range (pts)": (rg * 100).round(2)}), width="stretch")

    with t_cal:
        st.markdown("**Calibration:** day-one checks against the AI Part 1 planner.")
        c_ = calib.copy()
        c_["difference"] = (c_.model_value - c_.target).round(3)
        st.dataframe(c_, hide_index=True, width="stretch")
        st.markdown("**Validation:** outside benchmarks the model was never tuned on.")
        st.dataframe(bench, hide_index=True, width="stretch",
                     column_config={"url": st.column_config.LinkColumn("Source link")})
        st.caption("Benchmarks come from published studies of provider-directory accuracy and appointment access; "
                   "the links go to the agency page or a news summary of each study. Our model's share of listed "
                   "providers with no new-patient appointment (about 77%) is higher than the 51% benchmark, so treat the "
                   "absolute access levels as indicative and the comparisons between policies as the main result.")

# --------------------------------------------------------------------------- 6. Report
with tab_report:
    st.subheader("Report")
    if IS_SAMPLE:
        st.info("Draft layout. Numbers come from SAMPLE data - rewrite after the real runs.")
    mcm = mc.groupby(["scenario", "policy"]).realized_access.mean().unstack()
    n_seeds = int(mc.groupby(["scenario", "policy"]).seed.nunique().min())
    b_near, b_earl = mcm.loc["baseline", "Nearest provider"], mcm.loc["baseline", "Earliest appointment"]
    w_near = mcm.loc["exit_westchester", "Nearest provider"]
    p_near = mcm.loc["exit_pinecrest", "Nearest provider"]
    base = ann[(ann.scenario == "baseline") & (ann.policy == "Nearest provider")].iloc[0]
    sv = sens.set_index(["parameter", "value"]).realized_access_mean
    asc = sens[sens.parameter == "apptsPerWeekScale"].set_index("value").realized_access_mean
    bg = sens[sens.parameter == "backgroundShare"].set_index("value").realized_access_mean
    rs = sens[sens.parameter == "recruitSuccess"].set_index("value").realized_access_mean
    best_opt = opt.realized_access_after_exit.max()
    st.caption(f"Draft written from the saved model runs ({n_seeds} Monte Carlo seeds per scenario and policy). "
               "Team: edit the wording before the final.")
    st.markdown("### What did the model reveal that was not obvious before?")
    st.markdown(
        f"- On paper the network covers **{base.geo_adequacy:.1%}** of members (distance only), but realized access is "
        f"about **{b_near:.1%}**: open appointment slots and panel seats, not just distance, decide who gets care.\n"
        f"- Losing the largest group (Westchester) drops realized access to **{w_near:.1%}** under the nearest-provider rule, "
        f"more than losing Pinecrest (**{p_near:.1%}**).\n"
        f"- Access depends on how full provider calendars already are (`backgroundShare`, the share of slots taken by patients outside our 600 members): it stays near "
        f"{bg.loc[0.60]:.0%} to {bg.loc[0.80]:.0%} up to 0.80, then falls to {bg.loc[0.90]:.0%} at 0.90 and {bg.loc[0.95]:.0%} at 0.95.\n"
        f"- More appointment slots help up to a point: access rises from {asc.loc[0.5]:.0%} at half the slots to "
        f"{asc.loc[1.5]:.0%} at 1.5 times, then levels off.\n"
        f"- Recruiting new providers barely moves access ({rs.loc[0.2]:.1%} at 20% success, {rs.loc[1.0]:.1%} at 100%).\n"
        f"- Not one of the {len(opt)} designs tried reached the 90% target after the exit; the best reached "
        f"**{best_opt:.1%}**.")
    plan_text = ""
    if ("Earliest appointment", _ro) in _pl.index and len(_paid):
        _r1, _r0 = _pl.loc[("Earliest appointment", _ro)], _pl.loc[("Nearest provider", _ro)]
        _pp = _paid.sort_values("cost").iloc[-1]
        plan_text = (f"- Smart routing beats buying capacity. Over 20 seeds after the Pinecrest exit, earliest-appointment "
                     f"routing with recruiting reaches **{_r1.access:.1%}** for about **${_r1.cost / 1000:,.0f}K**, while paying "
                     f"every provider $50 per extra slot with nearest-provider routing reaches **{_pp.access:.1%}** for "
                     f"**${_pp.cost / 1e6:,.2f}M**. Once routing is smart, paid slots add about half a point at several times the cost.\n")
    st.markdown("### What decisions or policies could improve the system?")
    st.markdown(
        f"- Routing members to the earliest open appointment raises baseline access from **{b_near:.1%}** to "
        f"**{b_earl:.1%}** with no added providers. The learned policies (Q-learning, PPO) land close to it but do not beat it; "
        "see the RL tab for the 200-seed results and the equity check.\n"
        "- Protecting appointment slots matters more than recruiting: keep slots open before adding more providers.\n"
        + plan_text +
        "- Watch how full provider calendars already are. Once more than about 85% of slots are taken by other patients, access drops sharply.")
    st.markdown("### Recommendations for stakeholders")
    st.markdown(
        "- Members: offer the earliest open appointment and show wait times, not only the nearest office.\n"
        "- Providers and clinics: keep new-patient slots open; panel-full status is what turns a nearby provider into a miss.\n"
        "- Provider Relations / network development: plan for the loss of a large group before it happens; "
        "Westchester is the largest exposure.\n"
        "- Regulators and leadership: the 90% target after a large exit was not met by any design tried here, so decide "
        "whether the target or the levers need to change.")
    st.markdown("### Limitations")
    st.markdown("- Providers, locations and acceptance status come from public directories; members, panel sizes, seats "
                "and appointment slots are made up.\n- Distances use a 1-mile grid, not road routing.\n"
                "- A synthetic model cannot show that a real plan is compliant.\n- Calibration is not validation; see the validation tab.")

st.divider()
st.markdown('<div class="foot">CAI4830C group project, Miami Dade College. '
            'Synthetic members, panel sizes and appointment slots; providers and locations from public directories; '
            'provider names are made up. Results are saved runs of the AnyLogic model, not live runs.</div>',
            unsafe_allow_html=True)

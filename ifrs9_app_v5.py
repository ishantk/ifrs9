# app_v4.py
# IFRS 9 — ECL (Multi-Scenario) with per-scenario frequency/final date,
# Generate/Compute button, automatic EMI count, dynamic editable tables,
# correct IFRS9 interest/PV math, and auto/override Accrued Interest.

import streamlit as st
import pandas as pd
import numpy as np
from datetime import date, datetime, timedelta
import io

st.set_page_config(page_title="IFRS 9 — ECL", layout="wide")

# ----------------------- Helpers -----------------------
FREQ_TO_MONTHS = {"Monthly": 1, "Quarterly": 3, "Half-Yearly": 6, "Yearly": 12}

def add_months(d: date, months: int) -> date:
    y = d.year + (d.month - 1 + months) // 12
    m = (d.month - 1 + months) % 12 + 1
    for dd in (31, 30, 29, 28):
        try:
            return date(y, m, min(d.day, dd))
        except ValueError:
            continue
    return date(y, m, 28)

def generate_schedule(last_ipd: date, final_date: date, frequency: str) -> list[date]:
    months = FREQ_TO_MONTHS[frequency]
    d = last_ipd
    out = []
    while True:
        d = add_months(d, months)
        if d > final_date:
            break
        out.append(d)
    if final_date > last_ipd and (not out or out[-1] != final_date):
        out.append(final_date)
    return out

def discount_factor(eir_pct: float, t_days: int, basis: int) -> float:
    return 1.0 / ((1.0 + eir_pct/100.0) ** (t_days / basis))

def compute_accrued(principal: float, eir_pct: float, d0: date, d1: date, basis: int) -> float:
    days = max(0, (d1 - d0).days)
    return round(principal * (eir_pct/100.0) * (days / basis), 2)

def make_empty_table(principal: float, dates: list[date]) -> pd.DataFrame:
    rows = []
    for i, d in enumerate(sorted(dates), start=1):
        rows.append({
            "CashFlow no.": i,
            "Date": d,
            "Facility Principal": float(principal),
            "Principal Repayment": 0.0,
            "Interest Repayment": 0.0,
            "CashFlow Value": 0.0,
            "Discount Rate": 0.0,
            "Present Value": 0.0,
        })
    return pd.DataFrame(rows, columns=[
        "CashFlow no.","Date","Facility Principal","Principal Repayment",
        "Interest Repayment","CashFlow Value","Discount Rate","Present Value"
    ])

def recompute_table(df_in: pd.DataFrame, principal: float, eir_pct: float,
                    calc_date: date, last_ipd: date, basis: int) -> tuple[pd.DataFrame, float, float]:
    if df_in is None or df_in.empty or "Date" not in df_in.columns:
        return make_empty_table(principal, []), 0.0, 0.0

    df = df_in.copy()
    if not np.issubdtype(df["Date"].dtype, np.datetime64):
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df["Date"] = df["Date"].dt.date
    df = df.dropna(subset=["Date"]).sort_values("Date").reset_index(drop=True)

    df["CashFlow no."] = np.arange(1, len(df)+1, dtype=int)
    df["Facility Principal"] = float(principal)

    prev_date = last_ipd
    pv_sum = 0.0
    cf_sum = 0.0
    out_rows = []

    for i, row in df.iterrows():
        d: date = row["Date"]
        pr: float = float(row.get("Principal Repayment", 0.0) or 0.0)

        days_diff = max(0, (d - prev_date).days)
        interest = round(principal * (eir_pct/100.0) * (days_diff / basis), 2)

        cashflow = round(pr + interest, 2)
        dfac = discount_factor(eir_pct, max(0, (d - calc_date).days), basis)
        pv = round(cashflow * dfac, 2)

        out_rows.append({
            "CashFlow no.": int(i + 1),
            "Date": d,
            "Facility Principal": float(principal),
            "Principal Repayment": round(pr, 2),
            "Interest Repayment": interest,
            "CashFlow Value": cashflow,
            "Discount Rate": round(dfac, 8),
            "Present Value": pv,
        })
        pv_sum += pv
        cf_sum += cashflow
        prev_date = d

    out = pd.DataFrame(out_rows, columns=[
        "CashFlow no.","Date","Facility Principal","Principal Repayment",
        "Interest Repayment","CashFlow Value","Discount Rate","Present Value"
    ])
    return out, round(pv_sum, 2), round(cf_sum, 2)

# ----------------------- Session -----------------------
if "tables" not in st.session_state:
    st.session_state.tables = {}    # scen -> editable df
if "computed" not in st.session_state:
    st.session_state.computed = {}  # scen -> computed df/pv/cf/ecl
if "last_accrued_inputs" not in st.session_state:
    st.session_state.last_accrued_inputs = None

# ----------------------- Header Inputs (aligned) -----------------------
st.title("IFRS 9 — Expected Credit Loss")

col_pr, col_calc, col_lipd, col_base, col_spread, col_basis = st.columns([1,1,1,1,1,0.8])
with col_pr:
    principal = st.number_input("Principal", min_value=0.0, value=50_000_000.0, step=1000.0, format="%.2f")
with col_calc:
    calc_date = st.date_input("IFRS9 Calc Date", value=date.today())
with col_lipd:
    last_ipd = st.date_input("Last Interest Payment Date", value=date.today()-timedelta(days=90))
with col_base:
    base_rate = st.number_input("Base Rate (%)", min_value=0.0, step=0.01, value=3.08, format="%.4f")
with col_spread:
    spread = st.number_input("Spread (%)", min_value=0.0, step=0.01, value=3.00, format="%.4f")
with col_basis:
    use_365 = st.checkbox("Use 365 days", value=False)
basis = 365 if use_365 else 360
eir = round(base_rate + spread, 6)

# Accrued Interest – auto compute from aligned inputs, but editable
inputs_tuple = (principal, eir, last_ipd, calc_date, basis)
auto_ai = compute_accrued(principal, eir, last_ipd, calc_date, basis)

# If the dependency tuple changed since last run AND user hasn't typed a custom value this run,
# refresh the default in the number_input by using key & session_state.
if st.session_state.last_accrued_inputs != inputs_tuple:
    st.session_state["accrued_val"] = auto_ai
    st.session_state.last_accrued_inputs = inputs_tuple

accrued = st.number_input(
    "Accrued Interest (auto; editable)",
    key="accrued_val",
    step=100.0, format="%.2f"
)

facility_balance = round(principal + accrued, 2)
m1, m2, m3 = st.columns(3)
m1.metric("Facility Balance", f"{facility_balance:,.0f}")
m2.metric("Base Rate", f"{base_rate:.4f}%")
m3.metric("EIR (Base+Spread)", f"{eir:.4f}%")
st.caption(f"Accrued = Principal × EIR × (IFRS9 Calc Date − Last Interest Payment Date) / {basis}")

# ----------------------- Scenario Settings -----------------------
st.markdown("---")
st.subheader("Scenario Settings (per scenario frequency & final date)")

def scenario_row(label_prefix: str, default_freq="Quarterly"):
    cA, cB, cC = st.columns([1,1,0.7])
    freq = cA.selectbox(f"{label_prefix} — Interest Serving Frequency", list(FREQ_TO_MONTHS.keys()), index=list(FREQ_TO_MONTHS.keys()).index(default_freq), key=f"{label_prefix}_freq")
    final_date = cB.date_input(f"{label_prefix} — Final Payment Date", value=calc_date + timedelta(days=365), key=f"{label_prefix}_final")
    sched = generate_schedule(last_ipd, final_date, freq)
    cC.metric(f"{label_prefix} — Number of EMIs", f"{len(sched)}")
    return sched

base_dates  = scenario_row("Base")
upper_dates = scenario_row("Upper")
lower_dates = scenario_row("Lower")
str2_dates  = scenario_row("Strategy 2")

st.markdown("")
gen = st.button("🔁 Generate / Compute Tables")

# When user clicks Generate: (re)seed editable tables with new schedules
if gen:
    st.session_state.tables["Base"]       = make_empty_table(principal, base_dates)
    st.session_state.tables["Upper"]      = make_empty_table(principal, upper_dates)
    st.session_state.tables["Lower"]      = make_empty_table(principal, lower_dates)
    st.session_state.tables["Strategy 2"] = make_empty_table(principal, str2_dates)
    # clear computed caches so they will recompute from fresh edit tables
    st.session_state.computed = {}

# ----------------------- Tabs & Tables -----------------------
st.markdown("---")
tab_base, tab_upper, tab_lower, tab_str2 = st.tabs(["Base", "Upper", "Lower", "Strategy 2"])

def do_editor(tab, scen_key: str):
    with tab:
        seed_df = st.session_state.tables.get(scen_key, make_empty_table(principal, []))

        cfg = {
            "Date": st.column_config.DateColumn("Date"),
            "Principal Repayment": st.column_config.NumberColumn("Principal Repayment", step=1000.0, format="%.2f"),
            "Facility Principal": st.column_config.NumberColumn("Facility Principal", disabled=True, format="%.2f"),
            "Interest Repayment": st.column_config.NumberColumn("Interest Repayment", disabled=True, format="%.2f"),
            "CashFlow Value": st.column_config.NumberColumn("CashFlow Value", disabled=True, format="%.2f"),
            "Discount Rate": st.column_config.NumberColumn("Discount Rate", disabled=True, format="%.6f"),
            "Present Value": st.column_config.NumberColumn("Present Value", disabled=True, format="%.2f"),
        }
        edited = st.data_editor(
            seed_df,
            key=f"ed_{scen_key}",
            num_rows="dynamic",
            use_container_width=True,
            column_config=cfg
        )

        # Recompute every render so edits (rows/dates/amounts) take effect immediately
        out_df, pv_sum, cf_sum = recompute_table(edited, principal, eir, calc_date, last_ipd, basis)
        ecl = round(facility_balance - pv_sum, 2)

        kpi1, kpi2, kpi3 = st.columns(3)
        kpi1.metric("Cashflow Sum", f"{cf_sum:,.0f}")
        kpi2.metric("PV Sum", f"{pv_sum:,.0f}")
        kpi3.metric("ECL (Outstanding − PV)", f"{ecl:,.0f}")

        st.dataframe(out_df, use_container_width=True)

        # Persist
        st.session_state.tables[scen_key] = edited.copy()
        st.session_state.computed[scen_key] = {"df": out_df, "pv": pv_sum, "cf": cf_sum, "ecl": ecl}

        return out_df, pv_sum, cf_sum, ecl

base_out, base_pv, base_cf, base_ecl = do_editor(tab_base, "Base")
upper_out, upper_pv, upper_cf, upper_ecl = do_editor(tab_upper, "Upper")
lower_out, lower_pv, lower_cf, lower_ecl = do_editor(tab_lower, "Lower")
str2_out, str2_pv, str2_cf, str2_ecl = do_editor(tab_str2, "Strategy 2")

# ----------------------- Export (optional) -----------------------
st.markdown("---")
st.subheader("Export")
def export_workbook(payload: dict) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="xlsxwriter") as w:
        for scen, pack in payload.items():
            df = pack["df"].copy()
            if not df.empty:
                df["Date"] = pd.to_datetime(df["Date"]).dt.strftime("%d-%b-%Y")
            df.to_excel(w, sheet_name=scen, index=False)
            ws = w.sheets[scen]
            r = len(df) + 2
            ws.write(r, 4, "Cashflow Sum"); ws.write(r, 5, pack["cf"])
            ws.write(r+1, 4, "PV Sum"); ws.write(r+1, 5, pack["pv"])
            ws.write(r+2, 4, "ECL"); ws.write(r+2, 5, pack["ecl"])
    buf.seek(0)
    return buf.getvalue()

xls = export_workbook(st.session_state.computed)
st.download_button(
    "📥 Download Excel Workbook",
    data=xls,
    file_name="IFRS9_ECL_Tables.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)

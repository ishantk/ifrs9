import streamlit as st
import pandas as pd
from datetime import date

st.set_page_config(page_title="IFRS 9 ECL Calculator - Asia", layout="wide")

st.title("IFRS 9 Expected Credit Loss (ECL) Calculator - Asia")

# ====================================================
# 1) COMPANY / CUSTOMER DETAILS
# ====================================================
st.header("Company / Customer Details")
c1, c2 = st.columns(2)
customer_name = c1.text_input("Customer Name", "ABC Limited")
calculation_date = c2.date_input("Date of Impairment Calculation", value=date.today())

st.markdown("---")

# ====================================================
# 2) FACILITY DETAILS (with auto-calculations + delete icon + auto Sr No)
# ====================================================
st.header("Facility Details")

FACILITY_COLUMNS = [
    "Sr No",
    "Borrower Name",
    "Facility Type",
    "Facility Accounty Number",
    "Additional Description",
    "Relationship ID",
    "Currency",
    "Amount Outstanding at Review Date",
    "Existing Impairment",
    "Interest in Suspense",
    "Interest provided before B&D",
    "Interest received before B&D",
    "Interest after B&D",
    "Total IIS",
    "Interest received on Non-Performing Advances",
    "Net Outstanding",
    "Base Rate",
    "Margin",
    "EIR/ All in rate (Base Rate + Margin)",
]

if "facility_data" not in st.session_state:
    st.session_state.facility_data = pd.DataFrame(columns=FACILITY_COLUMNS)

with st.form("facility_form", clear_on_submit=True):
    st.subheader("Add New Facility")

    f1, f2, f3 = st.columns(3)
    borrower = f1.text_input("Borrower Name")
    facility_type = f2.text_input("Facility Type")
    facility_accty = f3.text_input("Facility Accounty Number")

    f4, f5, f6 = st.columns(3)
    addl_desc = f4.text_input("Additional Description")
    carm_id = f5.text_input("Relationship ID")
    currency = f6.text_input("Currency", "HKD")

    f7, f8, f9 = st.columns(3)
    amt_outstanding = f7.number_input("Amount Outstanding at Review Date", min_value=0.0, step=1000.0, format="%.2f")
    existing_imp = f8.number_input("Existing Impairment", min_value=0.0, step=100.0, format="%.2f")
    i_suspense = f9.number_input("Interest in Suspense", min_value=0.0, step=100.0, format="%.2f")

    f10, f11, f12 = st.columns(3)
    i_prov_before_bd = f10.number_input("Interest provided before B&D", min_value=0.0, step=100.0, format="%.2f")
    i_recv_before_bd = f11.number_input("Interest received before B&D", min_value=0.0, step=100.0, format="%.2f")
    i_after_bd = f12.number_input("Interest after B&D", min_value=0.0, step=100.0, format="%.2f")

    f13, f14 = st.columns(2)
    base_rate = f13.number_input("Base Rate (%)", min_value=0.0, step=0.1, format="%.4f")
    margin = f14.number_input("Margin (%)", min_value=0.0, step=0.1, format="%.4f")

    add_fac_btn = st.form_submit_button("Add Facility")

    if add_fac_btn:
        # ---- Auto-computations ----
        total_iis = i_prov_before_bd + i_recv_before_bd - i_after_bd
        int_recv_npa = i_recv_before_bd + i_after_bd
        net_outstanding = amt_outstanding - (total_iis + int_recv_npa)
        eir_all_in = base_rate + margin

        new_row = {
            "Sr No": len(st.session_state.facility_data) + 1,
            "Borrower Name": borrower,
            "Facility Type": facility_type,
            "Facility Accounty Number": facility_accty,
            "Additional Description": addl_desc,
            "Relationship ID": carm_id,
            "Currency": currency,
            "Amount Outstanding at Review Date": amt_outstanding,
            "Existing Impairment": existing_imp,
            "Interest in Suspense": i_suspense,
            "Interest provided before B&D": i_prov_before_bd,
            "Interest received before B&D": i_recv_before_bd,
            "Interest after B&D": i_after_bd,
            "Total IIS": total_iis,
            "Interest received on Non-Performing Advances": int_recv_npa,
            "Net Outstanding": net_outstanding,
            "Base Rate": base_rate,
            "Margin": margin,
            "EIR/ All in rate (Base Rate + Margin)": eir_all_in,
        }

        st.session_state.facility_data = pd.concat(
            [st.session_state.facility_data, pd.DataFrame([new_row])],
            ignore_index=True
        )

st.subheader("Facility Details Table")
if not st.session_state.facility_data.empty:
    df = st.session_state.facility_data.copy()

    # --- Render Header Row ---
    header_cols = st.columns(len(FACILITY_COLUMNS) + 1)
    for j, col in enumerate(FACILITY_COLUMNS):
        header_cols[j].markdown(f"**{col}**")
    header_cols[len(FACILITY_COLUMNS)].markdown("**Action**")

    # --- Render Data Rows ---
    for i, row in df.iterrows():
        cols = st.columns(len(FACILITY_COLUMNS) + 1)
        for j, col in enumerate(FACILITY_COLUMNS):
            cols[j].write(row[col])
        if cols[len(FACILITY_COLUMNS)].button("🗑️", key=f"del_fac_{i}"):
            st.session_state.facility_data.drop(i, inplace=True)
            st.session_state.facility_data.reset_index(drop=True, inplace=True)
            st.session_state.facility_data["Sr No"] = range(1, len(st.session_state.facility_data) + 1)
            st.rerun()


st.markdown("---")

# ====================================================
# 3) SECURITY DETAILS (with auto SCU + auto Sr No + delete icon)
# ====================================================
st.header("Security Details")

SEC_COLUMNS = [
    "SR No.",
    "Security Full Name",
    "Relationshp Security Number",
    "Valuation Source",
    "Valuation Type - CMV",
    "Valuation Type - FSV",
    "Valuation Type - Policy Value (88.5% of CMV)",
]

if "security_data" not in st.session_state:
    st.session_state.security_data = pd.DataFrame(columns=SEC_COLUMNS)

with st.form("security_form", clear_on_submit=True):
    st.subheader("Add New Security")

    s1, s2, s3 = st.columns(3)
    sec_full_name = s1.text_input("Security Full Name")
    carm_sec_no = s2.text_input("Relationshp Security Number")
    val_source = s3.text_input("Valuation Source")

    s4, s5 = st.columns(2)
    cmv = s4.number_input("Valuation Type - CMV", min_value=0.0, step=100.0, format="%.2f")
    fsv = s5.number_input("Valuation Type - FSV", min_value=0.0, step=100.0, format="%.2f")

    add_sec_btn = st.form_submit_button("Add Security")

    if add_sec_btn:
        scu = round(cmv * 0.885, 2)  # 88.5% of CMV
        new_row = {
            "SR No.": len(st.session_state.security_data) + 1,
            "Security Full Name": sec_full_name,
            "Relationshp Security Number": carm_sec_no,
            "Valuation Source": val_source,
            "Valuation Type - CMV": cmv,
            "Valuation Type - FSV": fsv,
            "Valuation Type - Policy Value (88.5% of CMV)": scu,
        }
        st.session_state.security_data = pd.concat(
            [st.session_state.security_data, pd.DataFrame([new_row])],
            ignore_index=True
        )
        
# ==============================
# Security Details Table with Headers
# ==============================
st.subheader("Security Details Table")

if not st.session_state.security_data.empty:
    sdf = st.session_state.security_data.copy()

    # Render headers
    header_cols = st.columns(len(SEC_COLUMNS) + 1)  # +1 for delete icon
    for j, col in enumerate(SEC_COLUMNS):
        header_cols[j].markdown(f"**{col}**")
    header_cols[len(SEC_COLUMNS)].markdown("**Delete**")

    # Render rows
    for i, row in sdf.iterrows():
        cols = st.columns(len(SEC_COLUMNS) + 1)
        for j, col in enumerate(SEC_COLUMNS):
            cols[j].write(row[col])
        if cols[len(SEC_COLUMNS)].button("🗑️", key=f"del_sec_{i}"):
            st.session_state.security_data.drop(i, inplace=True)
            st.session_state.security_data.reset_index(drop=True, inplace=True)
            st.session_state.security_data["SR No."] = range(1, len(st.session_state.security_data) + 1)
            st.rerun()

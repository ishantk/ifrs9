
# IFRS 9 ECL (Facility-wise) – Streamlit Starter

A minimal, production-grade starter app for IFRS 9 Expected Credit Loss (ECL) at facility level.

## Features
- Stage inference (1/2/3) from DaysPastDue, SICR, CreditImpaired (or use provided Stage)
- Stage 1: 12-month ECL
- Stage 2/3: Lifetime ECL using term-structure columns (`PD_t1..n`, `EAD_t1..n`, `LGD_t1..n`) or a fallback (`PD_Lifetime`, `EAD`, `LGD`)
- Discounting via Effective Interest Rate (EIR)
- Excel/CSV upload and Excel export (results + summary)
- Clean, extendable code with a separate `ecl.py` engine

## Quickstart
```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

## Input Columns (common)
- `FacilityID` (string)
- `EAD` (numeric)
- `LGD` (0–1)
- `PD_12m` (0–1) – for Stage 1

### Optional quality & stage columns
- `Stage` (1/2/3)
- `DaysPastDue` (int)
- `SICR` (True/False)
- `CreditImpaired` (True/False)

### Lifetime (Stage 2/3) columns
- `PD_Lifetime` (0–1, cumulative total); app distributes across `HorizonPeriods` if `PD_t*` not provided
- `HorizonPeriods` (int, default 12)
- `CompoundingPerYear` (int, default 12)
- `PD_t1..n` marginal period PDs
- `EAD_t1..n`
- `LGD_t1..n`
- `EIR` annual effective rate

## Notes
- If you provide **cumulative** lifetime PD, convert to **marginal** if you want precise period attribution. The app will evenly distribute cumulative PD across periods as a reasonable fallback.
- The engine is intentionally simple; plug in your bank’s PD/LGD/EAD models as needed.

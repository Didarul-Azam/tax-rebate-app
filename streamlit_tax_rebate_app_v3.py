from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd
import streamlit as st


st.set_page_config(
    page_title="Bangladesh Tax Rebate Calculator",
    page_icon="💹",
    layout="wide",
)
st.markdown("""
<style>
/* FINTRA theme base */
.stApp {
    background-color: #F5F5F5;
}

/* Fix metric text visibility */
[data-testid="stMetricValue"] {
    color: #000000 !important;   /* main number */
    font-weight: 600;
}

[data-testid="stMetricLabel"] {
    color: #0B3D2E !important;  /* label */
    font-weight: 500;
}

[data-testid="stMetricDelta"] {
    color: #0B3D2E !important;
}

/* Optional: make metric card slightly styled */
[data-testid="metric-container"] {
    background-color: #FFFFFF;
    border: 1px solid #E0E0E0;
    padding: 10px;
    border-radius: 10px;
}
</style>
""", unsafe_allow_html=True)

APP_DIR = Path(__file__).resolve().parent
LOGO_CANDIDATES = [
    APP_DIR / "fintra_logo.png",
    APP_DIR / "logo.png",
    APP_DIR / "assets" / "fintra_logo.png",
]

FINTRA_LOGO = next((p for p in LOGO_CANDIDATES if p.exists()), None)

# -----------------------------
# Law model
# -----------------------------
@dataclass(frozen=True)
class Slab:
    label: str
    amount: float
    rate: float


TAXPAYER_ZERO_SLABS = {
    "General / male": 375_000.0,
    "Female": 425_000.0,
    "Age 65+": 425_000.0,
    "Third gender": 500_000.0,
    "Person with disability": 500_000.0,
    "Gazetted war hero": 525_000.0,
    "Gazetted July hero": 525_000.0,
}

MIN_TAX_FLOOR = 5_000.0
REBATE_ABSOLUTE_CAP = 1_000_000.0

# Statutory/working caps for rebate-eligible investment buckets used in the app.
OPTION_CAPS = {
    "Listed securities": None,  # no separate item-level cap in the clause
    "Government securities / savings instrument": 500_000.0,
    "DPS": 120_000.0,
    "Unit certificate / mutual fund / ETF / JIS": 500_000.0,
    "Provident fund / recognized provident fund / superannuation": None,
    "Donation block": None,
}

# A conservative working cap for the comparison section so the model stays
# aligned with the rebate ceiling logic and does not overstate benefits.
COMPARISON_STOCK_REBATE_CAP_ELIGIBLE_PRINCIPAL = 1_000_000.0/0.15


def money(x: float) -> str:
    return f"৳{x:,.0f}"


def clamp_eligible(amount: float, cap: Optional[float]) -> float:
    if cap is None:
        return max(0.0, amount)
    return min(max(0.0, amount), cap)


def inject_theme() -> None:
    st.markdown(
        """
        <style>
            :root {
                --fintra-green: #0c3b31;
                --fintra-green-2: #14574a;
                --fintra-lime: #b7e83b;
                --fintra-bg: #f6f8f7;
                --fintra-card: #ffffff;
                --fintra-text: #10201c;
                --fintra-muted: #5d6f69;
                --fintra-border: #d9e3df;
            }

            .stApp {
                background: var(--fintra-bg);
                color: var(--fintra-text);
            }

            [data-testid="stSidebar"] {
                background: linear-gradient(180deg, #0b332a 0%, #0f4438 100%);
            }

            [data-testid="stSidebar"] * {
                color: #ffffff !important;
            }

            h1, h2, h3, h4 {
                color: var(--fintra-green);
                letter-spacing: -0.02em;
            }

            p, li, label, .stMarkdown, .stCaption {
                color: var(--fintra-text);
            }

            .fintra-hero {
                background: linear-gradient(135deg, #0c3b31 0%, #124a3d 100%);
                padding: 1.1rem 1.2rem;
                border-radius: 18px;
                border: 1px solid rgba(183, 232, 59, 0.18);
                box-shadow: 0 12px 30px rgba(12, 59, 49, 0.12);
                margin-bottom: 0.75rem;
            }

            .fintra-hero h1,
            .fintra-hero h2,
            .fintra-hero p {
                color: white !important;
                margin: 0;
            }

            .fintra-accent {
                color: var(--fintra-lime);
                font-weight: 700;
            }

            div[data-testid="metric-container"] {
                background: var(--fintra-card);
                border: 1px solid var(--fintra-border);
                border-radius: 16px;
                padding: 0.75rem 0.9rem;
                box-shadow: 0 6px 18px rgba(16, 32, 28, 0.05);
            }

            div[data-testid="metric-container"] label {
                color: var(--fintra-muted) !important;
            }

            div[data-testid="metric-container"] [data-testid="stMetricValue"] {
                color: var(--fintra-green);
            }

            .block-container {
                padding-top: 1.2rem;
                padding-bottom: 2rem;
            }

            div[data-baseweb="select"] > div {
                border-radius: 12px;
            }

            input, textarea {
                border-radius: 12px !important;
            }

            .stButton button {
                border-radius: 12px;
                border: 1px solid rgba(12, 59, 49, 0.18);
                background: var(--fintra-green);
                color: white;
            }

            .stDataFrame {
                border: 1px solid var(--fintra-border);
                border-radius: 14px;
                overflow: hidden;
                background: white;
            }

            hr {
                border-color: var(--fintra-border);
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_header() -> None:
    st.markdown('<div class="fintra-hero">', unsafe_allow_html=True)
    h1_left, h1_right = st.columns([0.16, 0.84], gap="small")
    with h1_left:
        if FINTRA_LOGO is not None:
            st.image(str(FINTRA_LOGO), width=72)
        else:
            st.markdown(
                "<div style='width:72px;height:72px;border-radius:18px;background:#b7e83b;display:flex;align-items:center;justify-content:center;font-weight:800;color:#0c3b31;'>F</div>",
                unsafe_allow_html=True,
            )
    with h1_right:
        st.markdown(
            """
            <h1>FINTRA Tax Rebate Calculator</h1>
            <p>Clean tax computation for presentations, client conversations, and capital-market rebate comparisons.</p>
            """,
            unsafe_allow_html=True,
        )
    st.markdown("</div>", unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def build_slabs(zero_slab: float) -> List[Slab]:
    return [
        Slab("Tax-free slab", zero_slab, 0.00),
        Slab("Next slab", 300_000.0, 0.10),
        Slab("Next slab", 400_000.0, 0.15),
        Slab("Next slab", 500_000.0, 0.20),
        Slab("Next slab", 2_000_000.0, 0.25),
        Slab("Balance", float("inf"), 0.30),
    ]


def calc_tax_breakdown(taxable_income: float, zero_slab: float) -> tuple[float, List[dict]]:
    """Return total tax and a row-wise slab breakdown."""
    remaining = max(0.0, taxable_income)
    rows: List[dict] = []
    total_tax = 0.0

    slabs = build_slabs(zero_slab)

    # slab 1: tax-free band
    first_band = min(remaining, slabs[0].amount)
    rows.append(
        {
            "Slab": slabs[0].label,
            "Income": first_band,
            "Rate": slabs[0].rate,
            "Tax Amount": first_band * slabs[0].rate,
        }
    )
    remaining -= first_band

    # remaining progressive slabs
    for slab in slabs[1:]:
        if remaining <= 0:
            rows.append(
                {
                    "Slab": slab.label,
                    "Income": 0.0,
                    "Rate": slab.rate,
                    "Tax Amount": 0.0,
                }
            )
            continue

        taxable_in_slab = remaining if slab.amount == float("inf") else min(remaining, slab.amount)
        tax = taxable_in_slab * slab.rate
        rows.append(
            {
                "Slab": slab.label if slab.amount == float("inf") else f"Up to {money(slab.amount)}",
                "Income": taxable_in_slab,
                "Rate": slab.rate,
                "Tax Amount": tax,
            }
        )
        total_tax += tax
        remaining -= taxable_in_slab

    return total_tax, rows


@st.cache_data(show_spinner=False)
def rebate_amount(taxable_income_A: float, eligible_amount_B: float) -> Dict[str, float]:
    cap_a = 0.03 * max(0.0, taxable_income_A)
    cap_b = 0.15 * max(0.0, eligible_amount_B)
    cap_c = REBATE_ABSOLUTE_CAP
    rebate = min(cap_a, cap_b, cap_c)
    return {"A_cap": cap_a, "B_cap": cap_b, "absolute_cap": cap_c, "rebate": rebate}


inject_theme()
render_header()

st.caption(
    "Built for corporate tax presentations: compute rebate on eligible investments and compare stock, savings instruments, DPS, and FDR."
)

with st.sidebar:
    st.header("Taxpayer profile")
    taxpayer_type = st.selectbox(
        "Category",
        list(TAXPAYER_ZERO_SLABS.keys()),
        index=0,
    )
    zero_slab = TAXPAYER_ZERO_SLABS[taxpayer_type]
    st.write(f"Tax-free slab used: **{money(zero_slab)}**")
    st.write(f"Minimum tax floor used: **{money(MIN_TAX_FLOOR)}**")

    st.divider()
    st.header("Tax input")
    taxable_income = st.number_input(
        "Taxable Income",
        min_value=0.0,
        value=1_000_000.0,
        step=50_000.0,
        help="Use the already-computed taxable income after exemptions and deductions.",
    )

    st.divider()
    st.header("Return assumptions for comparison")
    stock_return = st.number_input("Expected annual return: listed stock", min_value=0.0, value=12.0, step=0.5)
    govt_return = st.number_input("Expected annual return: govt savings instrument", min_value=0.0, value=10.0, step=0.5)
    dps_return = st.number_input("Expected annual return: DPS", min_value=0.0, value=8.0, step=0.5)
    fdr_return = st.number_input("Expected annual return: FDR", min_value=0.0, value=9.0, step=0.5)
    fdr_tax_rate = st.number_input("Tax rate on FDR interest for comparison", min_value=0.0, max_value=100.0, value=20.0, step=1.0)


# -----------------------------
# Main layout
# -----------------------------
left, right = st.columns([1.1, 0.9], gap="large")

with left:
    st.subheader("Eligible investment inputs")

    c1, c2 = st.columns(2)
    with c1:
        stock_amt = st.number_input(
            "Listed securities / stock exchange investment",
            min_value=0.0,
            value=200_000.0,
            step=10_000.0,
            help="Eligible under Sixth Schedule Part 3; no separate item-level cap is applied here.",
        )
        govt_sec_amt = st.number_input(
            "Government securities / savings instrument / savings certificate",
            min_value=0.0,
            value=0.0,
            step=10_000.0,
            help="Capped by the calculator at the statutory working limit used for comparison.",
        )
        dps_amt = st.number_input(
            "Deposit Pension Scheme (DPS)",
            min_value=0.0,
            value=120_000.0,
            step=10_000.0,
            help="Capped at the statutory working limit used for comparison.",
        )
    with c2:
        mutual_amt = st.number_input(
            "Unit certificate / mutual fund / ETF / JIS",
            min_value=0.0,
            value=0.0,
            step=10_000.0,
        )
        provfund_amt = st.number_input(
            "Provident fund / recognized provident fund / superannuation",
            min_value=0.0,
            value=0.0,
            step=10_000.0,
        )

    st.caption(
        "Donation-type items are kept as eligible investments in the calculation block."
    )

    with st.expander("Donation / benevolent fund items", expanded=False):
        col_a, col_b = st.columns(2)
        with col_a:
            zakat_amt = st.number_input("Zakat Fund / Zakat Act 2023 donation", min_value=0.0, value=0.0, step=10_000.0)
            benevolent_amt = st.number_input("Benevolent fund / approved group insurance", min_value=0.0, value=0.0, step=10_000.0)
        with col_b:
            philanthropy_amt = st.number_input("Philanthropic / educational institution donation", min_value=0.0, value=0.0, step=10_000.0)
            liberation_amt = st.number_input("Liberation War memorial institution donation", min_value=0.0, value=0.0, step=10_000.0)

with right:
    st.subheader("Law-based caps applied by the calculator")

    donation_cap = 0.10 * taxable_income
    capped_items = {
        "Listed securities": clamp_eligible(stock_amt, OPTION_CAPS["Listed securities"]),
        "Government securities / savings instrument": clamp_eligible(govt_sec_amt, OPTION_CAPS["Government securities / savings instrument"]),
        "DPS": clamp_eligible(dps_amt, OPTION_CAPS["DPS"]),
        "Unit certificate / mutual fund / ETF / JIS": clamp_eligible(mutual_amt, OPTION_CAPS["Unit certificate / mutual fund / ETF / JIS"]),
        "Provident fund / recognized provident fund / superannuation": clamp_eligible(provfund_amt, OPTION_CAPS["Provident fund / recognized provident fund / superannuation"]),
        "Zakat": clamp_eligible(zakat_amt, donation_cap),
        "Benevolent fund": clamp_eligible(benevolent_amt, donation_cap),
        "Philanthropic / educational donation": clamp_eligible(philanthropy_amt, donation_cap),
        "Liberation War memorial donation": clamp_eligible(liberation_amt, donation_cap),
    }

    eligible_B = sum(capped_items.values())
    rebate = rebate_amount(taxable_income, eligible_B)
    tax_before, _breakdown_unused = calc_tax_breakdown(taxable_income, zero_slab)
    tax_after_rebate = max(tax_before - rebate["rebate"], MIN_TAX_FLOOR if taxable_income > zero_slab else 0.0)
    tax_saved = max(0.0, tax_before - tax_after_rebate)

    st.markdown("### Summary")
    k1, k2 = st.columns(2)
    k1.metric("Tax before rebate", money(tax_before))
    k2.metric("Tax after rebate", money(tax_after_rebate), delta=money(-tax_saved))

    k3, k4 = st.columns(2)
    k3.metric("Eligible investment/expenditure B", money(eligible_B))
    k4.metric("Rebate allowed", money(rebate["rebate"]))

    st.caption(
        "Rebate formula used: min(3% of taxable income, 15% of eligible investments, ৳10 lakh), with the minimum-tax floor applied only after the tax-free slab is crossed."
    )

    st.markdown("#### Cap check")
    cap_rows = [
        ("Listed securities", stock_amt, OPTION_CAPS["Listed securities"], capped_items["Listed securities"]),
        ("Government securities / savings instrument", govt_sec_amt, OPTION_CAPS["Government securities / savings instrument"], capped_items["Government securities / savings instrument"]),
        ("DPS", dps_amt, OPTION_CAPS["DPS"], capped_items["DPS"]),
        ("Unit certificate / mutual fund / ETF / JIS", mutual_amt, OPTION_CAPS["Unit certificate / mutual fund / ETF / JIS"], capped_items["Unit certificate / mutual fund / ETF / JIS"]),
    ]
    for name, entered, cap, allowed in cap_rows:
        if cap is None:
            st.write(f"- {name}: entered {money(entered)} → allowed {money(allowed)}")
        else:
            st.write(f"- {name}: entered {money(entered)} / cap {money(cap)} → allowed {money(allowed)}")

st.divider()

st.subheader("Tax Slab Breakdown")
tax_before, breakdown_rows = calc_tax_breakdown(taxable_income, zero_slab)
breakdown_df = pd.DataFrame(breakdown_rows)
breakdown_df["Rate"] = (breakdown_df["Rate"] * 100).map(lambda x: f"{x:.0f}%")
for col in ["Income", "Tax Amount"]:
    breakdown_df[col] = breakdown_df[col].map(lambda x: f"৳{x:,.0f}")

st.dataframe(
    breakdown_df[["Slab", "Income", "Rate", "Tax Amount"]],
    use_container_width=True,
    hide_index=True,
)

st.divider()

# Comparison section
st.subheader("One-year comparison across popular options")

comparison_amount = st.number_input(
    "Comparison principal for each option",
    min_value=0.0,
    value=200_000.0,
    step=10_000.0,
    help="Tax rebate is capped by the statutory eligible principal for each option; any amount above the cap still earns the expected return, but no extra rebate.",
)

# Eligible principal caps for rebate calculation
stock_cap = 1_000_000.0 / 0.15   # principal needed to hit the absolute rebate cap of ৳10 lakh
govt_cap = 500_000.0
dps_cap = 120_000.0

option_rows = [
    ("Listed stock", stock_return, stock_cap),
    ("Government savings instrument", govt_return, govt_cap),
    ("DPS", dps_return, dps_cap),
]

cards = st.columns(4)

for idx, (label, return_rate, cap) in enumerate(option_rows):
    eligible_principal = min(comparison_amount, cap)
    option_rebate = rebate_amount(taxable_income, eligible_principal)["rebate"]
    gross_return = comparison_amount * (return_rate / 100.0)
    total_value = comparison_amount + gross_return + option_rebate

    cards[idx].metric(
        label,
        money(total_value),
        help=f"Expected return on the full principal plus rebate on eligible principal capped at {money(cap)}.",
    )
    cards[idx].caption(
        f"Eligible for rebate: {money(eligible_principal)} · Rebate used: {money(option_rebate)}"
    )

fdr_after_tax = comparison_amount + comparison_amount * (fdr_return / 100.0) * (1 - fdr_tax_rate / 100.0)
cards[3].metric(
    "FDR",
    money(fdr_after_tax),
    help="Interest is taxed at the comparison rate; no rebate is assumed.",
)
cards[3].caption("No rebate in this comparison")

st.divider()

law_tab, note_tab = st.tabs(["Law snapshot", "Presentation notes"])

with law_tab:
    st.markdown(
        """
        **Core rule**: under section 78, an individual resident or Bangladeshi non-resident gets a general tax rebate equal to the lowest of:
        1. **3% of taxable income**;
        2. **15% of eligible investment/expenditure**; and
        3. **৳10 lakh**.

        **Tax-free slab used in this calculator**:
        - General / male: **৳3,75,000**
        - Female and age 65+: **৳4,25,000**
        - Third gender and person with disability: **৳5,00,000**
        - Gazetted July hero and gazetted war hero: **৳5,25,000**

        **Eligible buckets kept in this app**:
        - Listed securities on a stock exchange.
        - Government securities / savings instruments.
        - DPS.
        - Unit certificate / mutual fund / ETF / JIS.
        - Provident fund / recognized provident fund / superannuation.
        - Donation-type items you can optionally include.
        """
    )

with note_tab:
    st.markdown(
        """
        This version is designed for a corporate presentation workflow.

        Use case:
        - show the client’s taxable income directly,
        - compute the rebate instantly,
        - compare stock, savings instruments, DPS, and FDR,
        - and surface the result into Zoho Show as a linked value, embed, or slide callout.

        A practical presentation pattern is:
        1. keep the live calculator in Streamlit,
        2. link the final outputs into Zoho Sheet or use them as slide data fields,
        3. place a button or QR code in Zoho Show that opens the live calculator.
        """
    )

st.caption("Always verify final filing eligibility and proof requirements before relying on the result in a return.")

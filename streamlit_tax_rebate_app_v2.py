from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

import streamlit as st


st.set_page_config(
    page_title="Bangladesh Tax Rebate Calculator",
    page_icon="💹",
    layout="wide",
)



# -----------------------------
# Law model
# -----------------------------
@dataclass(frozen=True)
class Slab:
    upper: Optional[float]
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


@st.cache_data(show_spinner=False)
def build_slabs(zero_slab: float) -> List[Slab]:
    return [
        Slab(zero_slab, 0.00),
        Slab(300_000.0, 0.10),
        Slab(400_000.0, 0.15),
        Slab(500_000.0, 0.20),
        Slab(2_000_000.0, 0.25),
        Slab(None, 0.30),
    ]


@st.cache_data(show_spinner=False)
def calc_tax_on_regular_income(taxable_income: float, zero_slab: float) -> float:
    """Progressive tax on taxable income using the chosen zero-tax slab.

    Slabs after the zero band are kept intact: 300k @10%, 400k @15%,
    500k @20%, 2m @25%, balance @30%.
    """
    remaining = max(0.0, taxable_income)
    if remaining <= zero_slab:
        return 0.0

    remaining -= zero_slab
    tax = 0.0
    for slab in build_slabs(zero_slab)[1:]:
        if remaining <= 0:
            break
        base = remaining if slab.upper is None else min(remaining, slab.upper)
        tax += base * slab.rate
        remaining -= base
    return tax


@st.cache_data(show_spinner=False)
def rebate_amount(taxable_income_A: float, eligible_amount_B: float) -> Dict[str, float]:
    cap_a = 0.03 * max(0.0, taxable_income_A)
    cap_b = 0.15 * max(0.0, eligible_amount_B)
    cap_c = REBATE_ABSOLUTE_CAP
    rebate = min(cap_a, cap_b, cap_c)
    return {"A_cap": cap_a, "B_cap": cap_b, "absolute_cap": cap_c, "rebate": rebate}


def money(x: float) -> str:
    return f"৳{x:,.0f}"


def clamp_eligible(amount: float, cap: Optional[float]) -> float:
    if cap is None:
        return max(0.0, amount)
    return min(max(0.0, amount), cap)


st.title("Bangladesh Tax Rebate Calculator")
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
    tax_before = calc_tax_on_regular_income(taxable_income, zero_slab)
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

# Comparison section
st.subheader("One-year comparison across popular options")

comparison_amount = st.number_input(
    "Comparison principal for each option",
    min_value=0.0,
    value=200_000.0,
    step=10_000.0,
    help="Tax rebate is capped by the statutory eligible principal for each option; any amount above the cap still earns the expected return, but no extra rebate.",
)

stock_cap = (1_000_000.0/0.15)
option_rows = [
    ("Listed stock", stock_return, stock_cap),
    ("Government savings instrument", govt_return, 500_000.0),
    ("DPS", dps_return, 120_000.0),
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

        **Working caps used in the calculator**:
        - Government securities / savings instruments: **৳5 lakh**.
        - DPS: **৳1.2 lakh**.
        - Mutual fund / ETF / JIS: **৳5 lakh**.
        - Listed securities: no separate item cap is applied in the eligibility block, but for the comparison view a **৳10 lakh** eligible principal cap is used so the rebate does not grow indefinitely.
        - Donation block: capped at **10% of taxable income** in this implementation.
        - Minimum tax floor: **৳5,000**, applied only after the relevant zero-tax slab is crossed.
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

import math
from dataclasses import dataclass
from typing import Dict, List

import streamlit as st


st.set_page_config(
    page_title="Bangladesh Tax Rebate Calculator",
    page_icon="💹",
    layout="wide",
)


# -----------------------------
# Law model
# -----------------------------
@dataclass
class Slab:
    upper: float | None
    rate: float


DEFAULT_SLABS = [
    Slab(375_000, 0.00),
    Slab(300_000, 0.10),
    Slab(400_000, 0.15),
    Slab(500_000, 0.20),
    Slab(2_000_000, 0.25),
    Slab(None, 0.30),
]

SPECIAL_MIN_TAX = {
    "General / male": 5_000,
    "Female": 5_000,
    "Age 65+": 5_000,
    "Third gender": 5_000,
    "Person with disability": 5_000,
    "Gazetted war hero": 5_000,
    "Gazetted July hero": 5_000,
    "New taxpayer": 1_000,
}


@st.cache_data(show_spinner=False)
def calc_tax_on_regular_income(taxable_income: float, slabs: List[Slab] | None = None) -> float:
    slabs = slabs or DEFAULT_SLABS
    remaining = max(0.0, taxable_income)
    tax = 0.0
    for slab in slabs:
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
    cap_c = 1_000_000.0
    rebate = min(cap_a, cap_b, cap_c)
    return {"A_cap": cap_a, "B_cap": cap_b, "absolute_cap": cap_c, "rebate": rebate}


def money(x: float) -> str:
    return f"৳{x:,.0f}"


st.title("Bangladesh Tax Rebate Calculator")
st.caption(
    "Built for corporate-tax presentations: calculate rebate on eligible investments and compare stock, savings instruments, DPS, life insurance, and FDR."
)

with st.sidebar:
    st.header("Taxpayer profile")
    taxpayer_type = st.selectbox(
        "Category",
        list(SPECIAL_MIN_TAX.keys()),
        index=0,
    )
    min_tax = SPECIAL_MIN_TAX[taxpayer_type]
    st.write(f"Minimum tax used: **{money(min_tax)}**")

    st.divider()
    st.header("Income inputs")
    gross_income = st.number_input(
        "Gross income before exclusions",
        min_value=0.0,
        value=1_000_000.0,
        step=50_000.0,
        help="Enter the income base first, then subtract tax-exempt / reduced-rate / minimum-tax income below to get A.",
    )
    tax_exempt_income = st.number_input(
        "Tax-exempt / reduced-rate / minimum-tax income excluded",
        min_value=0.0,
        value=0.0,
        step=50_000.0,
    )
    taxable_A = max(0.0, gross_income - tax_exempt_income)

    st.divider()
    st.header("Return assumptions for comparison")
    stock_return = st.number_input("Expected annual return: listed stock", min_value=0.0, value=12.0, step=0.5)
    govt_return = st.number_input("Expected annual return: govt savings instrument", min_value=0.0, value=10.0, step=0.5)
    dps_return = st.number_input("Expected annual return: DPS", min_value=0.0, value=8.0, step=0.5)
    life_return = st.number_input("Expected annual return: life insurance cash value / bonus", min_value=0.0, value=6.0, step=0.5)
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
            help="Eligible under Sixth Schedule Part 3, item 8.",
        )
        govt_sec_amt = st.number_input(
            "Government securities / savings instrument / savings certificate",
            min_value=0.0,
            value=0.0,
            step=10_000.0,
            help="Use this bucket for government securities up to the statutory cap.",
        )
        dps_amt = st.number_input(
            "Deposit Pension Scheme (DPS)",
            min_value=0.0,
            value=120_000.0,
            step=10_000.0,
        )
        ups_amt = st.number_input(
            "Universal Pension Scheme contribution",
            min_value=0.0,
            value=0.0,
            step=10_000.0,
        )
    with c2:
        mutual_amt = st.number_input(
            "Unit certificate / mutual fund / ETF / JIS",
            min_value=0.0,
            value=0.0,
            step=10_000.0,
        )
        life_premium = st.number_input(
            "Life insurance premium / deferred annuity",
            min_value=0.0,
            value=0.0,
            step=10_000.0,
        )
        sum_assured = st.number_input(
            "Actual sum assured for life insurance cap",
            min_value=0.0,
            value=0.0,
            step=50_000.0,
            help="The law caps insurance premium at 10% of the actual sum assured.",
        )
        provfund_amt = st.number_input(
            "Provident fund / recognized provident fund / superannuation",
            min_value=0.0,
            value=0.0,
            step=10_000.0,
        )

    st.caption(
        "Optional donation-style items can also be included, but the presentation focus here is on the most common investment options used in tax planning."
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

    life_cap = 0.10 * sum_assured if sum_assured > 0 else life_premium
    gov_cap = 500_000.0
    mutual_cap = 500_000.0
    dps_cap = 120_000.0
    donation_cap = min(0.10 * taxable_A, 10_000_000.0)

    capped_items = {
        "Life insurance / deferred annuity": min(life_premium, life_cap),
        "Government securities / savings instrument": min(govt_sec_amt, gov_cap),
        "Mutual fund / ETF / JIS": min(mutual_amt, mutual_cap),
        "DPS": min(dps_amt, dps_cap),
        "Universal Pension Scheme": ups_amt,
        "Listed securities": stock_amt,
        "Provident / superannuation": provfund_amt,
        "Zakat": min(zakat_amt, donation_cap),
        "Benevolent fund": min(benevolent_amt, donation_cap),
        "Philanthropic / educational donation": min(philanthropy_amt, donation_cap),
        "Liberation War memorial donation": min(liberation_amt, donation_cap),
    }

    eligible_B = sum(capped_items.values())
    rebate = rebate_amount(taxable_A, eligible_B)
    tax_before = calc_tax_on_regular_income(taxable_A)
    tax_after_rebate = max(tax_before - rebate["rebate"], min_tax)
    tax_saved = max(0.0, tax_before - tax_after_rebate)

    st.markdown("### Summary")
    k1, k2 = st.columns(2)
    k1.metric("Tax before rebate", money(tax_before))
    k2.metric("Tax after rebate", money(tax_after_rebate), delta=money(-tax_saved))

    k3, k4 = st.columns(2)
    k3.metric("Eligible investment/expenditure B", money(eligible_B))
    k4.metric("Rebate allowed", money(rebate["rebate"]))

    st.caption(
        "Rebate formula used: min(3% of A, 15% of B, ৳10 lakh), subject to the minimum tax floor. Here, A = gross income minus excluded income."
    )

    st.markdown("#### Cap check")
    cap_rows = [
        ("Life insurance / deferred annuity", life_premium, life_cap, capped_items["Life insurance / deferred annuity"]),
        ("Government securities / savings instrument", govt_sec_amt, gov_cap, capped_items["Government securities / savings instrument"]),
        ("Mutual fund / ETF / JIS", mutual_amt, mutual_cap, capped_items["Mutual fund / ETF / JIS"]),
        ("DPS", dps_amt, dps_cap, capped_items["DPS"]),
        ("Listed securities", stock_amt, None, capped_items["Listed securities"]),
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
)

opt_rebate = rebate_amount(taxable_A, comparison_amount)["rebate"]
stock_after_tax = comparison_amount + comparison_amount * (stock_return / 100.0) + opt_rebate
gov_after_tax = comparison_amount + comparison_amount * (govt_return / 100.0) + opt_rebate
dps_after_tax = comparison_amount + comparison_amount * (dps_return / 100.0) + opt_rebate
life_after_tax = comparison_amount + comparison_amount * (life_return / 100.0) + opt_rebate
fdr_after_tax = comparison_amount + comparison_amount * (fdr_return / 100.0) * (1 - fdr_tax_rate / 100.0)

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Listed stock", money(stock_after_tax), help="Assumes tax rebate plus expected price return.")
col2.metric("Govt savings instrument", money(gov_after_tax), help="Assumes tax rebate plus expected coupon/interest.")
col3.metric("DPS", money(dps_after_tax), help="Assumes tax rebate plus expected DPS yield.")
col4.metric("Life insurance", money(life_after_tax), help="Assumes tax rebate plus expected bonus / cash value.")
col5.metric("FDR", money(fdr_after_tax), help="No rebate assumed; interest taxed at the comparison rate.")

st.divider()

law_tab, note_tab = st.tabs(["Law snapshot", "Presentation notes"])

with law_tab:
    st.markdown(
        """
        **Core rule**: under section 78, an individual resident or Bangladeshi non-resident gets a general tax rebate equal to the lowest of:
        1. **3% of A**, where A is the income base after excluding tax-exempt income, reduced-rate income, and minimum-tax income;
        2. **15% of B**, where B is the eligible investment/expenditure amount under Sixth Schedule Part 3; and
        3. **৳10 lakh**.

        **Part 3 eligible buckets used in this app**:
        - Life insurance / deferred annuity on self, spouse, or minor child.
        - Provident fund / recognized provident fund / superannuation contributions.
        - Government securities, including savings instruments commonly used as savings certificates.
        - Unit certificate / mutual fund / ETF / JIS.
        - Deposit Pension Scheme.
        - Universal Pension Scheme.
        - Listed securities on a stock exchange.
        - Donation-based items, when you choose to include them.

        **Important caps**:
        - Life insurance premium: capped at **10% of actual sum assured**.
        - Government securities: **৳5 lakh**.
        - Mutual fund / ETF / JIS: **৳5 lakh**.
        - DPS: **৳1.2 lakh**.
        - Listed securities: no separate cap in the clause, but the overall section 78 cap still applies.
        - Donation aggregate: this calculator uses the common **10% of A** ceiling for the donation block.
        """
    )

with note_tab:
    st.markdown(
        """
        This is designed for a corporate presentation workflow.

        Use case:
        - show the client’s input values live,
        - calculate the rebate instantly,
        - compare the rebate-friendly capital market route against FDR and other savings routes,
        - and surface the key result into Zoho Show as a linked value or a slide callout.

        For a presentation deck, a clean pattern is:
        1. keep the live calculator in Streamlit,
        2. link the final outputs into Zoho Sheet or use them as slide data fields,
        3. then place a button or QR code in Zoho Show that opens the live calculator.
        """
    )

st.caption("Always verify final filing eligibility and proof requirements before relying on the result in a return.")

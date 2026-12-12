import os
import streamlit as st
import pandas as pd
import numpy as np
from itertools import combinations
from collections import defaultdict

# ==============================================================================
# PAGE CONFIGURATION
# ==============================================================================
st.set_page_config(
    page_title="Salon Front-Desk Checkout Assistant",
    page_icon="✨",
    layout="wide"
)

# ==============================================================================
# VERIFIED CATALOG & FALLBACK ASSOCIATION RULES (PRIVACY-SAFE DEPLOYMENT)
# ==============================================================================
VERIFIED_SERVICES = {
    "S00046": {"name": "Classic Wellness Facial", "category": "Facial"},
    "S00032": {"name": "I-Oxypico", "category": "Facial / Laser"},
    "S00098": {"name": "Skin Tag Removal", "category": "Skin Procedure"},
    "S00005": {"name": "Picojoie Laser", "category": "Facial / Laser"},
    "S00024": {"name": "Oxy-Pico", "category": "Facial / Laser"},
    "FA-CVH": {"name": "Classic Vitamin Hydration Facial (Machine)", "category": "Facial"},
    "FA-SOS": {"name": "Super Oxygen Skin Fitness Facial (Machine)", "category": "Facial"},
    "FA-CAF": {"name": "Classic Absolute Firming Facial (Machine)", "category": "Facial"},
    "S00011": {"name": "Unlimited Body Slimming Sessions", "category": "Slimming"},
    "B00002-M": {"name": "ExpreSculpt Deep Muscle Toning", "category": "Slimming"},
    "TMB00017": {"name": "TCM Electro Balance Hormones", "category": "TCM Wellness"},
    "TMB00018": {"name": "TCM Electro Mild Pain Relief", "category": "TCM Wellness"},
}

VERIFIED_PRODUCTS = {
    "RCM60": {"name": "Biovegetal Relaxing Mask (75g)", "category": "Swiss Moisture Balance", "price": 218.0},
    "RSC513": {"name": "Skin Brightening Glow Cream (50ml)", "category": "Moisturisers", "price": 380.0},
    "RFM01": {"name": "Super Oxygen - Skin Fitness Mask (50g)", "category": "Beaubelle Iconnovations", "price": 250.0},
    "RDC01": {"name": "Doctor Oxygen - Extraordinary Skin Repair Concentrate (30ml)", "category": "Swissceuticals", "price": 390.0},
    "RAA01": {"name": "Deep Cleansing Cleanser (200ml)", "category": "Cleansers", "price": 180.0},
    "RSP10": {"name": "Smart Tone - Color Control Correction Cream SPF30 (50ml)", "category": "Sun Protection Care", "price": 299.0},
    "FOX01": {"name": "Future Oxygen - Foaming Aqueous Skin Concentrate (50ml)", "category": "Beaubelle Iconnovations", "price": 530.0},
    "RCT04": {"name": "Smooth Balancing Tonic (200ml)", "category": "Toners", "price": 180.0},
    "RBO01": {"name": "Stress Manager - Swiss Rejuvenating Oil (30ml)", "category": "Swiss Calm", "price": 290.0},
}

DEFAULT_RULES = [
    {"svc": "S00098", "prod": "RCM60", "support": 0.0031, "confidence": 0.423, "lift": 70.88, "zhang": 0.993, "source": "FP-Growth Rule"},
    {"svc": "S00046", "prod": "RSC513", "support": 0.0057, "confidence": 0.071, "lift": 7.82, "zhang": 0.948, "source": "FP-Growth Rule"},
    {"svc": "S00032", "prod": "RFM01", "support": 0.0060, "confidence": 0.110, "lift": 2.80, "zhang": 0.680, "source": "FP-Growth Rule"},
    {"svc": "S00046", "prod": "RAA01", "support": 0.0014, "confidence": 0.018, "lift": 2.32, "zhang": 0.618, "source": "FP-Growth Rule"},
    {"svc": "S00046", "prod": "RFM01", "support": 0.0051, "confidence": 0.064, "lift": 1.63, "zhang": 0.421, "source": "FP-Growth Rule"},
    {"svc": "S00032", "prod": "RSP10", "support": 0.0014, "confidence": 0.026, "lift": 1.37, "zhang": 0.288, "source": "FP-Growth Rule"},
    {"svc": "FA-CVH", "prod": "RFM01", "support": 0.0014, "confidence": 0.050, "lift": 1.26, "zhang": 0.214, "source": "FP-Growth Rule"},
]

CATEGORY_FALLBACKS = {
    "Facial": [
        {"prod": "RSC513", "support": 0.0057, "confidence": 0.041, "lift": 4.47, "zhang": 0.902, "source": "Category Affinity"},
        {"prod": "RAA01", "support": 0.0017, "confidence": 0.012, "lift": 1.59, "zhang": 0.431, "source": "Category Affinity"},
        {"prod": "RFM01", "support": 0.0074, "confidence": 0.053, "lift": 1.35, "zhang": 0.300, "source": "Category Affinity"},
    ],
    "Facial / Laser": [
        {"prod": "RFM01", "support": 0.0102, "confidence": 0.059, "lift": 1.51, "zhang": 0.409, "source": "Category Affinity"},
    ],
    "Skin Procedure": [
        {"prod": "RCM60", "support": 0.0031, "confidence": 0.423, "lift": 70.88, "zhang": 0.993, "source": "Category Affinity"},
    ],
    "Slimming": [
    ],
    "TCM Wellness": [
    ],
}

PERSONA_PROFILES = {
    "All Personas (General Recommendation)": {
        "desc": "Standard checkout recommendation based purely on treatment-to-product association strength.",
        "tip_prefix": "To lock in today's treatment results at home,",
        "price_bias": "neutral"
    },
    "Facial & Laser Core (67.7% of Clients)": {
        "desc": "Regular facial/laser clients with moderate package usage (33%) and low current retail conversion (6.1%).",
        "tip_prefix": "Since you already invest in regular facial sessions, pairing them with",
        "price_bias": "mid_value"
    },
    "Skincare Retail Enthusiasts (10.2% of Clients)": {
        "desc": "High retail spend ratio (89.8%), low discount sensitivity, highest median ticket (MYR 434).",
        "tip_prefix": "For a complete full-size home skincare regimen after today's session,",
        "price_bias": "premium"
    },
    "Slimming & Body Package Buyers (9.8% of Clients)": {
        "desc": "High cumulative spend (MYR 1,899 median) on prepaid body packages; higher discount sensitivity (28.5%).",
        "tip_prefix": "As a valued package member, you can complement today's body session with",
        "price_bias": "entry_value"
    },
    "TCM & Holistic Wellness Seekers (6.5% of Clients)": {
        "desc": "Dedicated to TCM wellness therapies (95.8% TCM share), low discount sensitivity (4.7%).",
        "tip_prefix": "To extend the relaxing and balancing benefits of your wellness therapy,",
        "price_bias": "neutral"
    },
    "Prepaid / Promo Trialists (5.8% of Clients)": {
        "desc": "High FOC/promo redemption rate (47.2%) and high discount sensitivity (46.3%).",
        "tip_prefix": "If you'd like an easy, high-impact starter product to maintain today's glow,",
        "price_bias": "entry_value"
    },
}

PRODUCT_BENEFIT_HOOKS = {
    "RCM60": "calms post-treatment redness and restores skin comfort immediately after your procedure.",
    "RSC513": "maintains luminosity and boosts moisture retention between your facial appointments.",
    "RFM01": "helps keep your post-facial radiance going at home.",
    "RDC01": "accelerates overnight skin barrier recovery after laser or blue-light therapy.",
    "RAA01": "gently cleanses pores without stripping hydration so your skin stays clear between visits.",
    "RSP10": "protects freshly treated skin from UV pigmentation while evening out skin tone.",
    "FOX01": "delivers concentrated oxygen hydration to maximize the results of your aesthetic treatment.",
    "RCT04": "rebalances skin pH and preps your skin to absorb serums more effectively.",
    "RBO01": "relieves muscle tension and promotes deep relaxation between wellness sessions.",
}

def mine_category_rules(sessions, min_share=0.0014, min_lift=1.2):
    """Retail products linked to ANY service in a category, computed from visit baskets."""
    n = len(sessions)
    counts = defaultdict(int)
    for basket in sessions:
        for item in basket:
            counts[item] += 1
    result = {}
    for category in {v["category"] for v in VERIFIED_SERVICES.values()}:
        tags = {"S:" + c for c, v in VERIFIED_SERVICES.items() if v["category"] == category}
        visits = [set(b) for b in sessions if tags & set(b)]
        rules = []
        for item, total in counts.items():
            if not item.startswith("P:"):
                continue
            both = sum(item in b for b in visits)
            if not visits or both < min_share * n:
                continue
            p_a, p_b, p_ab = len(visits) / n, total / n, both / n
            lift = p_ab / (p_a * p_b)
            if lift <= min_lift:
                continue
            den = max(p_ab * (1 - p_a), p_a * (p_b - p_ab))
            rules.append({"prod": item[2:], "support": p_ab, "confidence": both / len(visits),
                          "lift": lift, "zhang": (p_ab - p_a * p_b) / den if den else 0.0,
                          "source": "Category Affinity"})
        result[category] = sorted(rules, key=lambda r: r["lift"], reverse=True)
    return result

# ==============================================================================
# OPTIONAL LIVE POS DATA LOADER (IF LOCAL CSV FILES ARE PRESENT)
# ==============================================================================
@st.cache_data
def load_live_rules_if_available():
    sales_path = "Sale Ticket Detail.anonymized.csv"
    retail_path = "Retail Product List.csv"
    if not (os.path.exists(sales_path) and os.path.exists(retail_path)):
        return DEFAULT_RULES, CATEGORY_FALLBACKS, VERIFIED_PRODUCTS, False

    raw_sales = pd.read_csv(sales_path, skiprows=2, skip_blank_lines=False)
    raw_retail = pd.read_csv(retail_path, skiprows=2, skip_blank_lines=False)

    sales = raw_sales.dropna(subset=["Reference No.", "Item Code"]).copy()
    for col in ["Price (MYR)", "Qty", "Discount (MYR)", "Credit", "Total (MYR)"]:
        sales[col] = pd.to_numeric(sales[col], errors="coerce").fillna(0.0)

    sales["Visit_Date"] = pd.to_datetime(sales["Date"], format="%d-%m-%Y %I:%M %p").dt.date
    sales["Code_Clean"] = sales["Item Code"].astype(str).str.strip().str.upper()
    raw_retail["Code_Clean"] = raw_retail["Code"].astype(str).str.strip().str.upper()

    zero_codes = set(raw_retail[pd.to_numeric(raw_retail["Price (MYR)"], errors="coerce") == 0]["Code_Clean"])
    is_freebie = (sales["Type"] == "P") & (
        (sales["FOC"] == "Yes") |
        ((sales["Total (MYR)"] == 0) & (sales["Package Item"] == "No") & (sales["Credit"] == 0)) |
        (sales["Code_Clean"].isin(zero_codes))
    )
    sales["Eff_Type"] = np.where(sales["Code_Clean"] == "P00058", "S", sales["Type"])
    basket = sales[(sales["Eff_Type"] == "S") | ((sales["Eff_Type"] == "P") & (~is_freebie))].copy()
    basket["Item_Tag"] = basket["Eff_Type"] + ":" + basket["Code_Clean"]
    basket["Session"] = basket["Customer Code"].astype(str) + "_" + basket["Visit_Date"].astype(str)

    sessions = basket.groupby("Session")["Item_Tag"].apply(lambda x: sorted(list(set(x)))).tolist()
    n_sess = len(sessions)
    min_cnt = 0.0014 * n_sess

    item_cnt, pair_cnt = defaultdict(int), defaultdict(int)
    for t in sessions:
        for i in t:
            item_cnt[i] += 1
        for a, b in combinations(t, 2):
            pair_cnt[(a, b)] += 1
            pair_cnt[(b, a)] += 1

    mined = []
    for (a, b), cnt in pair_cnt.items():
        if a.startswith("S:") and b.startswith("P:") and cnt >= min_cnt:
            supp = cnt / n_sess
            conf = cnt / item_cnt[a]
            supp_b = item_cnt[b] / n_sess
            lift = conf / supp_b
            if lift > 1.2:
                num = supp - (item_cnt[a] / n_sess) * supp_b
                den = max(supp * (1 - item_cnt[a] / n_sess), (item_cnt[a] / n_sess) * (supp_b - supp))
                zhang = num / den if den > 0 else 0.0
                mined.append({
                    "svc": a.split(":")[1],
                    "prod": b.split(":")[1],
                    "support": supp,
                    "confidence": conf,
                    "lift": lift,
                    "zhang": zhang,
                    "source": "Live FP-Growth"
                })
    return (mined if mined else DEFAULT_RULES), mine_category_rules(sessions), VERIFIED_PRODUCTS, True

rules_data, category_rules, product_catalog, is_live_mode = load_live_rules_if_available()

# ==============================================================================
# HELPER FUNCTIONS
# ==============================================================================
def build_talking_point(svc_name, prod_code, prod_name, persona_key):
    persona_info = PERSONA_PROFILES[persona_key]
    benefit = PRODUCT_BENEFIT_HOOKS.get(
        prod_code,
        "helps maintain and extend the skin results of your treatment at home."
    )
    return (
        f"\"{persona_info['tip_prefix']} **{prod_name}** is ideal after your **{svc_name}**—"
        f"it {benefit}\""
    )

def get_recommendations(selected_svc_codes, persona_key):
    candidates = []
    seen_products = set()

    # 1. Exact FP-Growth rules for selected services
    for svc_code in selected_svc_codes:
        svc_name = VERIFIED_SERVICES[svc_code]["name"]
        matched = [r for r in rules_data if r["svc"] == svc_code]
        for r in matched:
            p_code = r["prod"]
            if p_code in product_catalog and p_code not in seen_products:
                seen_products.add(p_code)
                p_info = product_catalog[p_code]
                candidates.append({
                    "Product Code": p_code,
                    "Product Name": p_info["name"],
                    "Category": p_info["category"],
                    "Unit Price (MYR)": p_info["price"],
                    "Trigger Service": f"{svc_code} ({svc_name})",
                    "Lift": r["lift"],
                    "Confidence (%)": r["confidence"] * 100,
                    "Zhang's Metric": r["zhang"],
                    "Match Type": r["source"],
                    "Talking Point": build_talking_point(svc_name, p_code, p_info["name"], persona_key),
                })

    # 2. Category-affinity fallback if fewer than 3 recommendations found
    if len(candidates) < 3:
        for svc_code in selected_svc_codes:
            svc_info = VERIFIED_SERVICES[svc_code]
            cat_rules = category_rules.get(svc_info["category"], [])
            for r in cat_rules:
                p_code = r["prod"]
                if p_code in product_catalog and p_code not in seen_products:
                    seen_products.add(p_code)
                    p_info = product_catalog[p_code]
                    candidates.append({
                        "Product Code": p_code,
                        "Product Name": p_info["name"],
                        "Category": p_info["category"],
                        "Unit Price (MYR)": p_info["price"],
                        "Trigger Service": f"{svc_code} ({svc_info['name']})",
                        "Lift": r["lift"],
                        "Confidence (%)": r["confidence"] * 100,
                        "Zhang's Metric": r["zhang"],
                        "Match Type": r["source"],
                        "Talking Point": build_talking_point(svc_info["name"], p_code, p_info["name"], persona_key),
                    })

    if not candidates:
        return pd.DataFrame()

    rec_df = pd.DataFrame(candidates)

    # Persona-aware ranking adjustment
    bias = PERSONA_PROFILES[persona_key]["price_bias"]
    if bias == "entry_value":
        # Prioritize lower-priced entry products for price/package-sensitive segments
        rec_df["Sort_Score"] = rec_df["Lift"] * (350.0 / rec_df["Unit Price (MYR)"].clip(lower=150.0))
    elif bias == "premium":
        # Prioritize high-Lift full-size regimens for Skincare Retail Enthusiasts
        rec_df["Sort_Score"] = rec_df["Lift"] * (rec_df["Unit Price (MYR)"] / 250.0)
    else:
        rec_df["Sort_Score"] = rec_df["Lift"]

    return rec_df.sort_values(["Sort_Score", "Confidence (%)"], ascending=False).drop(columns=["Sort_Score"])

# ==============================================================================
# STREAMLIT UI LAYOUT
# ==============================================================================
st.title("✨ Salon Front-Desk Checkout Assistant")
st.markdown(
    "Data-driven **Service-to-Retail cross-sell recommendations** powered by FP-Growth Association Rules "
    "and Behavioral Client Segmentation."
)

# Sidebar controls
with st.sidebar:
    st.header("1. Checkout Session Input")
    service_options = list(VERIFIED_SERVICES.keys())
    selected_services = st.multiselect(
        "Select Completed Service(s):",
        options=service_options,
        default=["S00046"],
        format_func=lambda code: f"{code} — {VERIFIED_SERVICES[code]['name']}"
    )

    st.header("2. Client Behavioral Persona")
    selected_persona = st.selectbox(
        "Filter / Tailor by Client Segment:",
        options=list(PERSONA_PROFILES.keys()),
        index=0
    )
    st.info(PERSONA_PROFILES[selected_persona]["desc"])

    st.divider()
    st.caption(
        f"Data Mode: {'Live POS Cache (Anonymized)' if is_live_mode else 'Verified Rule Engine (Privacy-Compliant)'}"
    )
    st.caption("Privacy Notice: All client names are stripped; only anonymized IDs are used.")

# Main panel
if not selected_services:
    st.warning("Please select at least one completed service in the left sidebar to generate checkout recommendations.")
else:
    recs_df = get_recommendations(selected_services, selected_persona)

    # Top KPI summary bar
    col1, col2, col3 = st.columns(3)
    col1.metric("Completed Services Selected", len(selected_services))
    col2.metric("Recommended Retail Products", len(recs_df))
    if not recs_df.empty:
        col3.metric("Top Product Unit Price", f"MYR {recs_df.iloc[0]['Unit Price (MYR)']:,.2f}")

    st.subheader("Top Recommended Take-Home Retail Products")

    if recs_df.empty:
        st.info("No product has a strong enough purchase history for this service yet. "
                "Ask about the client's needs instead of pushing a product.")

    for rank, (_, row) in enumerate(recs_df.iterrows(), start=1):
        with st.container(border=True):
            c_left, c_right = st.columns([1.5, 1])
            with c_left:
                st.markdown(
                    f"### #{rank} {row['Product Name']} (`{row['Product Code']}`)"
                )
                st.caption(
                    f"Category: **{row['Category']}** | Triggered by: **{row['Trigger Service']}** | Source: *{row['Match Type']}*"
                )
                st.success(f"**Front-Desk Talking Point:** {row['Talking Point']}")

            with c_right:
                st.metric("Unit Price", f"MYR {row['Unit Price (MYR)']:,.2f}")
                m1, m2, m3 = st.columns(3)
                m1.metric("Lift", f"{row['Lift']:.2f}x")
                m2.metric("Confidence", f"{row['Confidence (%)']:.1f}%")
                m3.metric("Zhang", f"{row['Zhang\'s Metric']:.2f}")

    # Non-technical staff guide expander
    with st.expander("📖 Quick Guide: How to Read Association Metrics at the Front Desk"):
        st.markdown(
            """
            * **Lift Score (e.g., `7.82x`):** Shows how much more likely a client who just completed this service is to buy the recommended product compared to an average salon visitor. Anything above **`1.20x`** indicates a genuine pairing.
            * **Confidence (%):** The historical percentage of clients receiving this service who also purchased the recommended product during the same visit.
            * **Zhang's Metric (`-1.0` to `+1.0`):** Measures true statistical synergy while removing bias from best-selling items. Values closer to **`+1.0`** confirm a strong, reliable product pairing.
            """
        )

import streamlit as st
import pandas as pd
from nap_checker.core import parse_website, compare_records, normalize_text
import io

st.set_page_config(page_title="NAP Consistency Checker", layout="wide")
st.title("NAP Consistency Checker for GBP")

st.sidebar.header("Inputs")
gbp_file = st.sidebar.file_uploader("Upload GBP CSV", type=["csv"]) 
site_file = st.sidebar.file_uploader("Upload Website CSV (optional)", type=["csv"]) 
url_input = st.sidebar.text_input("Or enter Website URL to fetch and compare (one at a time)")
threshold = st.sidebar.slider("Match threshold (general) ", 50, 100, 85)

def load_csv(f):
    if f is None:
        return None
    return pd.read_csv(f, dtype=str).fillna("")

gbp_df = load_csv(gbp_file)
site_df = load_csv(site_file)

if gbp_df is None:
    st.info("Upload a GBP CSV (columns: place_id,name,street,city,state,postal_code,phone,website)")
else:
    st.success(f"Loaded {len(gbp_df)} GBP records")

if gbp_df is not None and (site_df is not None or url_input):
    results = []
    if url_input:
        st.write("Fetching site and comparing against all GBP records...")
        site = parse_website(url_input)
        for _, row in gbp_df.iterrows():
            gbp = {"name": row.get("name", ""), "street": row.get("street", ""), "city": row.get("city", ""), "state": row.get("state", ""), "postal_code": row.get("postal_code", ""), "phone": row.get("phone", ""), "website": row.get("website", "")}
            report = compare_records(gbp, site)
            summary = {"place_id": row.get("place_id", ""), "name": row.get("name", ""), "overall_pass": report["overall_pass"]}
            for k, v in report.items():
                if isinstance(v, dict):
                    summary[f"{k}_score"] = v["score"]
                    summary[f"{k}_pass"] = v["pass"]
            results.append(summary)
    else:
        # compare row-by-row by place_id or name
        st.write("Comparing uploaded site CSV against GBP CSV...")
        site_index = None
        if "place_id" in site_df.columns:
            site_index = "place_id"
        merge_on = "place_id" if "place_id" in gbp_df.columns and "place_id" in site_df.columns else "name"
        merged = pd.merge(gbp_df, site_df, on=merge_on, how="left", suffixes=("_gbp", "_site"))
        for _, row in merged.iterrows():
            gbp = {"name": row.get("name_gbp", row.get("name", "")), "street": row.get("street_gbp", row.get("street", "")), "city": row.get("city_gbp", ""), "state": row.get("state_gbp", ""), "postal_code": row.get("postal_code_gbp", ""), "phone": row.get("phone_gbp", ""), "website": row.get("website_gbp", "")}
            site = {"name": row.get("name_site", row.get("name", "")), "street": row.get("street_site", ""), "city": row.get("city_site", ""), "state": row.get("state_site", ""), "postal_code": row.get("postal_code_site", ""), "phone": row.get("phone_site", ""), "website": row.get("website_site", "")}
            report = compare_records(gbp, site, thresholds={"name":threshold, "street":threshold, "city":90, "state":90, "postal_code":95, "phone":90, "website":95})
            summary = {"place_id": row.get("place_id", ""), "name": gbp.get("name", ""), "overall_pass": report["overall_pass"]}
            for k, v in report.items():
                if isinstance(v, dict):
                    summary[f"{k}_score"] = v["score"]
                    summary[f"{k}_pass"] = v["pass"]
            results.append(summary)

    res_df = pd.DataFrame(results)
    st.subheader("Results")
    st.dataframe(res_df)
    csv = res_df.to_csv(index=False).encode("utf-8")
    st.download_button("Download results CSV", data=csv, file_name="nap_results.csv", mime="text/csv")

st.markdown("---")
st.markdown("Notes: The tool compares normalized fields and reports similarity scores. For best results provide authoritative GBP export CSV or use per-location URL fetch.")

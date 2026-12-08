import os
import json
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline


def compute_composite_risk_and_ml(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    scored = df.copy()

    tier_points = scored["risk_tier"].map({
        "Tier 1 - Critical": 30,
        "Tier 2 - High": 18,
        "Tier 3 - Moderate": 8,
    }).fillna(15)

    class_points = scored["data_classification"].map({
        "Restricted (PII/Financial)": 25,
        "Confidential": 15,
        "Internal": 5,
        "Public": 0,
    }).fillna(20)

    genai_points = scored["genai_usage_type"].map({
        "Training/Fine-Tuning": 20,
        "Customer-Facing LLM": 18,
        "Internal Copilots": 10,
        "None": 0,
    }).fillna(5)

    cert_penalty = np.where(scored["soc2_status"] == "Expired", 12, 0) + np.where(scored["iso27001_status"] == "Expired", 8, 0)
    stale_penalty = np.clip((scored["days_since_last_assessment"] - 180) / 25.0, 0, 15)
    incident_penalty = np.clip(scored["historical_incidents_12m"] * 8 + scored["sla_breach_pct"] * 0.5, 0, 20)

    raw_score = tier_points + class_points + genai_points + cert_penalty + stale_penalty + incident_penalty
    scored["inherent_risk_score"] = np.clip(np.round(raw_score, 1), 0, 100)

    scored["risk_rating_band"] = pd.cut(
        scored["inherent_risk_score"],
        bins=[-1, 35, 65, 100],
        labels=["Low", "Medium", "High/Critical"]
    ).astype(str)

    target = (scored["inherent_risk_score"] >= 60).astype(int)
    cat_cols = ["industry", "country", "data_classification", "soc2_status", "iso27001_status", "genai_usage_type"]
    num_cols = ["annual_contract_value_usd", "days_since_last_assessment", "historical_incidents_12m", "sla_breach_pct"]

    preprocessor = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), cat_cols),
            ("num", "passthrough", num_cols),
        ]
    )
    clf = Pipeline(steps=[
        ("prep", preprocessor),
        ("model", RandomForestClassifier(n_estimators=100, max_depth=6, random_state=42)),
    ])
    clf.fit(scored[cat_cols + num_cols], target)
    scored["ml_high_risk_probability"] = np.round(clf.predict_proba(scored[cat_cols + num_cols])[:, 1], 3)

    ohe_names = list(clf.named_steps["prep"].named_transformers_["cat"].get_feature_names_out(cat_cols))
    feature_names = ohe_names + num_cols
    importances = clf.named_steps["model"].feature_importances_
    top_idx = np.argsort(importances)[::-1][:8]
    top_features = {feature_names[i]: round(float(importances[i]), 4) for i in top_idx}

    ml_meta = {
        "high_risk_threshold_score": 60,
        "predicted_high_risk_count": int((scored["ml_high_risk_probability"] >= 0.5).sum()),
        "top_risk_drivers": top_features,
    }
    return scored, ml_meta


def generate_executive_brief(dq_summary: dict, ml_meta: dict, top_vendors_df: pd.DataFrame) -> str:
    top_list = top_vendors_df[["vendor_id", "vendor_name", "inherent_risk_score", "genai_usage_type", "soc2_status"]].to_dict(orient="records")

    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        try:
            import urllib.request
            prompt = (
                "You are a Risk & Compliance Senior Analyst. Write a concise Risk & Governance "
                "executive briefing based on these Data Quality and Vendor Risk metrics:\n"
                f"DQ Summary: {json.dumps(dq_summary)}\n"
                f"ML Risk Summary: {json.dumps(ml_meta)}\n"
                f"Top Vendors: {json.dumps(top_list)}"
            )
            req = urllib.request.Request(
                "https://api.openai.com/v1/chat/completions",
                data=json.dumps({
                    "model": "gpt-4o-mini",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.2,
                }).encode("utf-8"),
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                return body["choices"][0]["message"]["content"]
        except Exception:
            pass

    lines = [
        "# AI & Vendor Risk Governance Assessment — Executive Briefing",
        "",
        "## 1. Data Quality & Governance Posture",
        f"- **Overall Data Quality Score:** {dq_summary['overall_dq_score']}% across {dq_summary['total_raw_records']} raw vendor records ({dq_summary['total_cleaned_vendors']} unique vendors).",
        f"- **Dimension Breakdown:** Completeness {dq_summary['dimension_scores']['completeness']}%, Uniqueness {dq_summary['dimension_scores']['uniqueness']}%, Validity {dq_summary['dimension_scores']['validity']}%, Timeliness {dq_summary['dimension_scores']['timeliness']}%, Consistency {dq_summary['dimension_scores']['consistency']}%.",
        f"- **Key Control & Governance Gaps:** {dq_summary['issues_detected']['governance_or_control_gaps']} vendors exhibit data classification or AI/SOC2 control gaps; {dq_summary['issues_detected']['stale_assessments_gt_365d']} have assessments older than 365 days; {dq_summary['issues_detected']['orphaned_control_findings']} control finding(s) reference missing vendor IDs.",
        "",
        "## 2. Prioritized High-Risk Vendors",
    ]
    for v in top_list:
        lines.append(
            f"- **{v['vendor_name']} ({v['vendor_id']})**: Inherent Risk Score **{v['inherent_risk_score']}/100** | GenAI: {v['genai_usage_type']} | SOC2: {v['soc2_status']}"
        )
    lines.extend([
        "",
        "## 3. Recommended Remediation Actions",
        "1. **Master Data & Tax/Email Hygiene:** Enforce mandatory schema validation, unique constraints, and tax/classification checks at vendor onboarding.",
        "2. **AI & Data Governance Controls:** Require active SOC2/ISO27001 attestation and data residency sign-off before approving GenAI or Restricted data access.",
        "3. **Out-of-Cycle Reassessments:** Prioritize immediate reassessment for vendors with expired certifications or risk scores >= 60.",
    ])
    return "\n".join(lines)

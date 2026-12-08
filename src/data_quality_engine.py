import re
import json
import numpy as np
import pandas as pd

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def run_data_quality_checks(vendors_df: pd.DataFrame, findings_df: pd.DataFrame | None = None) -> dict:
    df = vendors_df.copy()
    n = len(df)

    critical_cols = ["vendor_id", "vendor_name", "data_classification", "risk_tier", "contact_email", "tax_registration_id"]
    missing_counts = {col: int(df[col].isna().sum() + (df[col].astype(str).str.strip() == "").sum()) for col in critical_cols}
    total_cells = n * len(critical_cols)
    total_missing = sum(missing_counts.values())
    completeness_score = round(((total_cells - total_missing) / max(total_cells, 1)) * 100, 2)

    dup_vendor_ids = int(df.duplicated(subset=["vendor_id"], keep="first").sum())
    normalized_email = df["contact_email"].fillna("").astype(str).str.strip().str.lower()
    valid_email_mask = normalized_email.str.match(EMAIL_REGEX)
    dup_emails = int(df[valid_email_mask].duplicated(subset=["contact_email"], keep="first").sum())
    uniqueness_score = round(((n - dup_vendor_ids) / max(n, 1)) * 100, 2)

    invalid_email_rows = int((~valid_email_mask).sum())
    non_positive_acv = int((df["annual_contract_value_usd"] <= 0).sum())
    q1, q3 = df["annual_contract_value_usd"].quantile([0.25, 0.75])
    iqr = q3 - q1
    acv_outliers = int(((df["annual_contract_value_usd"] < q1 - 1.5 * iqr) | (df["annual_contract_value_usd"] > q3 + 1.5 * iqr)).sum())
    validity_failures = invalid_email_rows + non_positive_acv
    validity_score = round(((n - min(validity_failures, n)) / max(n, 1)) * 100, 2)

    stale_assessments = int((df["days_since_last_assessment"] > 365).sum())
    timeliness_score = round(((n - stale_assessments) / max(n, 1)) * 100, 2)

    governance_gap_mask = (
        df["data_classification"].isna()
        | ((df["data_classification"] == "Restricted (PII/Financial)") & (df["soc2_status"] == "Expired"))
        | ((df["genai_usage_type"] != "None") & (df["soc2_status"].isin(["Expired", "None"])))
    )
    governance_gap_count = int(governance_gap_mask.sum())
    consistency_score = round(((n - governance_gap_count) / max(n, 1)) * 100, 2)

    overall_dq_score = round(float(np.mean([
        completeness_score, uniqueness_score, validity_score, timeliness_score, consistency_score
    ])), 2)

    orphaned_findings = 0
    if findings_df is not None and not findings_df.empty:
        valid_ids = set(df["vendor_id"].dropna().unique())
        orphaned_findings = int((~findings_df["vendor_id"].isin(valid_ids)).sum())

    cleaned_df = df.drop_duplicates(subset=["vendor_id"], keep="first").copy()
    cleaned_df["data_classification"] = cleaned_df["data_classification"].fillna("Unclassified - Needs Review")
    cleaned_df["tax_registration_id"] = cleaned_df["tax_registration_id"].fillna("PENDING_VERIFICATION")
    cleaned_df["dq_governance_gap_flag"] = governance_gap_mask.loc[cleaned_df.index].astype(int)

    summary = {
        "total_raw_records": n,
        "total_cleaned_vendors": int(len(cleaned_df)),
        "overall_dq_score": overall_dq_score,
        "dimension_scores": {
            "completeness": completeness_score,
            "uniqueness": uniqueness_score,
            "validity": validity_score,
            "timeliness": timeliness_score,
            "consistency": consistency_score,
        },
        "issues_detected": {
            "missing_field_instances": total_missing,
            "missing_by_column": missing_counts,
            "duplicate_vendor_ids": dup_vendor_ids,
            "duplicate_emails": dup_emails,
            "invalid_emails": invalid_email_rows,
            "non_positive_acv_records": non_positive_acv,
            "acv_statistical_outliers": acv_outliers,
            "stale_assessments_gt_365d": stale_assessments,
            "governance_or_control_gaps": governance_gap_count,
            "orphaned_control_findings": orphaned_findings,
        },
    }
    return {"summary": summary, "cleaned_df": cleaned_df}


if __name__ == "__main__":
    raw = pd.read_csv("data/vendors_raw.csv")
    findings = pd.read_csv("data/control_findings.csv")
    res = run_data_quality_checks(raw, findings)
    print(json.dumps(res["summary"], indent=2))

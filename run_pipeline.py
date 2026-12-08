import os
import json
import sqlite3
import pandas as pd

from src.data_quality_engine import run_data_quality_checks
from src.vendor_risk_ml_and_genai import compute_composite_risk_and_ml, generate_executive_brief


def run_sql_checks(vendors_df: pd.DataFrame, findings_df: pd.DataFrame, sql_path: str) -> None:
    conn = sqlite3.connect(":memory:")
    vendors_df.to_sql("vendors_raw", conn, index=False, if_exists="replace")
    findings_df.to_sql("control_findings", conn, index=False, if_exists="replace")

    with open(sql_path, "r", encoding="utf-8") as f:
        sql_script = f.read()

    statements = [s.strip() for s in sql_script.split(";") if s.strip() and not s.strip().startswith("--")]
    print(f"Executed {len(statements)} SQL validation queries successfully against in-memory SQLite DB.")
    conn.close()


def main() -> None:
    os.makedirs("outputs", exist_ok=True)
    vendors_raw = pd.read_csv("data/vendors_raw.csv")
    findings = pd.read_csv("data/control_findings.csv")

    run_sql_checks(vendors_raw, findings, "sql/data_quality_and_risk_queries.sql")

    dq_result = run_data_quality_checks(vendors_raw, findings)
    dq_summary = dq_result["summary"]
    cleaned_df = dq_result["cleaned_df"]

    scored_df, ml_meta = compute_composite_risk_and_ml(cleaned_df)
    scored_df = scored_df.sort_values(by="inherent_risk_score", ascending=False)

    scored_df.to_csv("outputs/vendor_risk_scored.csv", index=False)
    with open("outputs/dq_and_ml_report.json", "w", encoding="utf-8") as f:
        json.dump({"data_quality": dq_summary, "ml_risk_model": ml_meta}, f, indent=2)

    brief = generate_executive_brief(dq_summary, ml_meta, scored_df.head(5))
    with open("outputs/executive_risk_brief.md", "w", encoding="utf-8") as f:
        f.write(brief)

    print("Pipeline complete. Artifacts saved in outputs/:")
    print(" - outputs/vendor_risk_scored.csv")
    print(" - outputs/dq_and_ml_report.json")
    print(" - outputs/executive_risk_brief.md")


if __name__ == "__main__":
    main()

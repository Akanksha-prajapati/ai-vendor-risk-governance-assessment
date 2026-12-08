# AI & Vendor Risk Governance Assessment

End-to-end **Risk & Compliance** analytics project combining **SQL validation**, **Python data quality profiling**, **ML/rule-based risk scoring**, **AI & data governance gap detection**, and **executive/audit reporting**.

## Project Structure

- `data/vendors_raw.csv` — Third-party vendor dataset with injected data quality issues and GenAI/SOC2/ISO27001 control attributes.
- `data/control_findings.csv` — Control findings across IAM, Data Privacy, AI/Model Governance, Incident Response, and Business Continuity.
- `sql/data_quality_and_risk_queries.sql` — SQL checks for completeness, uniqueness, validity, staleness, referential integrity, and risk-tier aggregation.
- `src/data_quality_engine.py` — 5-dimension DQ scoring engine and AI/data governance gap detector.
- `src/vendor_risk_ml_and_genai.py` — Auditable composite risk score, Random Forest high-risk prioritization model, and executive briefing generator.
- `run_pipeline.py` — End-to-end pipeline script outputting results to `outputs/`.

## Quickstart

```bash
pip install -r requirements.txt
python run_pipeline.py
```

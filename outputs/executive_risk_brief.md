# AI & Vendor Risk Governance Assessment — Executive Briefing

## 1. Data Quality & Governance Posture
- **Overall Data Quality Score:** 84.73% across 62 raw vendor records (60 unique vendors).
- **Dimension Breakdown:** Completeness 97.85%, Uniqueness 96.77%, Validity 91.94%, Timeliness 58.06%, Consistency 79.03%.
- **Key Control & Governance Gaps:** 13 vendors exhibit data classification or AI/SOC2 control gaps; 26 have assessments older than 365 days; 1 control finding(s) reference missing vendor IDs.

## 2. Prioritized High-Risk Vendors
- **EnterprisePartner_27 Ltd (VND-1027)**: Inherent Risk Score **100.0/100** | GenAI: Customer-Facing LLM | SOC2: Expired
- **EnterprisePartner_48 Ltd (VND-1048)**: Inherent Risk Score **100.0/100** | GenAI: Customer-Facing LLM | SOC2: Pending
- **EnterprisePartner_44 Ltd (VND-1044)**: Inherent Risk Score **100.0/100** | GenAI: Customer-Facing LLM | SOC2: Expired
- **StratosEdge Cloud (VND-1016)**: Inherent Risk Score **96.6/100** | GenAI: Customer-Facing LLM | SOC2: Valid
- **CloudPulse Systems (VND-1000)**: Inherent Risk Score **93.5/100** | GenAI: nan | SOC2: Not Applicable

## 3. Recommended Remediation Actions
1. **Master Data & Tax/Email Hygiene:** Enforce mandatory schema validation, unique constraints, and tax/classification checks at vendor onboarding.
2. **AI & Data Governance Controls:** Require active SOC2/ISO27001 attestation and data residency sign-off before approving GenAI or Restricted data access.
3. **Out-of-Cycle Reassessments:** Prioritize immediate reassessment for vendors with expired certifications or risk scores >= 60.
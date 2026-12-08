-- ============================================================================
-- AI & Vendor Risk Governance Assessment - SQL Validation & Governance Suite
-- ============================================================================

-- 1. COMPLETENESS CHECK
SELECT
    vendor_id,
    vendor_name,
    CASE WHEN data_classification IS NULL OR TRIM(data_classification) = '' THEN 1 ELSE 0 END AS missing_data_class,
    CASE WHEN tax_registration_id IS NULL OR TRIM(tax_registration_id) = '' THEN 1 ELSE 0 END AS missing_tax_id,
    CASE WHEN contact_email IS NULL OR TRIM(contact_email) = '' THEN 1 ELSE 0 END AS missing_email
FROM vendors_raw
WHERE data_classification IS NULL OR TRIM(data_classification) = ''
   OR tax_registration_id IS NULL OR TRIM(tax_registration_id) = ''
   OR contact_email IS NULL OR TRIM(contact_email) = '';

-- 2. UNIQUENESS CHECK
SELECT
    vendor_id,
    COUNT(*) AS record_count
FROM vendors_raw
GROUP BY vendor_id
HAVING COUNT(*) > 1;

-- 3. VALIDITY CHECK
SELECT
    vendor_id,
    vendor_name,
    contact_email,
    annual_contract_value_usd
FROM vendors_raw
WHERE contact_email NOT LIKE '%@%.%'
   OR annual_contract_value_usd <= 0;

-- 4. TIMELINESS & AI/COMPLIANCE CONTROL CHECK
SELECT
    vendor_id,
    vendor_name,
    risk_tier,
    data_classification,
    genai_usage_type,
    days_since_last_assessment,
    soc2_status,
    iso27001_status
FROM vendors_raw
WHERE days_since_last_assessment > 365
   OR soc2_status = 'Expired'
   OR iso27001_status = 'Expired'
ORDER BY days_since_last_assessment DESC;

-- 5. REFERENTIAL INTEGRITY CHECK
SELECT
    f.finding_id,
    f.vendor_id,
    f.control_domain,
    f.severity,
    f.status
FROM control_findings f
LEFT JOIN vendors_raw v ON f.vendor_id = v.vendor_id
WHERE v.vendor_id IS NULL;

-- 6. EXECUTIVE RISK SUMMARY BY RISK TIER
SELECT
    COALESCE(risk_tier, 'Unclassified') AS risk_tier,
    COUNT(*) AS total_records,
    ROUND(AVG(annual_contract_value_usd), 2) AS avg_acv_usd,
    SUM(CASE WHEN genai_usage_type != 'None' THEN 1 ELSE 0 END) AS genai_enabled_vendors,
    SUM(CASE WHEN soc2_status = 'Expired' OR days_since_last_assessment > 365 THEN 1 ELSE 0 END) AS stale_or_expired_count
FROM vendors_raw
GROUP BY COALESCE(risk_tier, 'Unclassified')
ORDER BY risk_tier;

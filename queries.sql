-- Query used to build the daily campaign monitoring summary.
SELECT
    campaign_id,
    call_date,
    COUNT(*) AS total_calls,
    SUM(CASE WHEN status = 'connected' THEN 1 ELSE 0 END) AS connected_calls,
    SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) AS failed_calls,
    ROUND(100.0 * SUM(CASE WHEN status = 'connected' THEN 1 ELSE 0 END)
          / COUNT(*), 2) AS connectivity_pct,
    ROUND(100.0 * SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END)
          / COUNT(*), 2) AS failure_rate_pct
FROM calls
GROUP BY campaign_id, call_date
ORDER BY call_date, campaign_id;

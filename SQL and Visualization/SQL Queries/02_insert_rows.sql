INSERT INTO companies (ticker, sic, sic_description)
SELECT DISTINCT ticker, sic, sic_description
FROM sec_financials;

INSERT INTO financials (ticker, date, metric_name, metric_value)
SELECT ticker, date, metric_name, metric_value
FROM sec_financials;
create view profit_margin as
with metric_data as
(select 
ticker, 
date,
sum(case when metric_name = 'NetIncomeLoss' 
then metric_value end) as net_income,
sum(case when metric_name = 'Revenues'
then metric_value end) as revenue
from financials group by ticker, date)

select m.ticker, m.date, c.sic, c.sic_description,
round(m.net_income/nullif(m.revenue, 0) * 100, 2)
as profit_margin_pct
from metric_data m
join(select distinct ticker, sic, sic_description from companies) c
on m.ticker = c.ticker;



create view debt_to_equity as
with metric_data as
(select 
ticker, 
date,
sum(case when metric_name = 'Liabilities' 
then metric_value end) as liabilities,
sum(case when metric_name = 'StockholdersEquity'
then metric_value end) as equity
from financials group by ticker, date)

select m.ticker, m.date, c.sic, c.sic_description,
round(m.liabilities/nullif(m.equity, 0), 2) 
as debt_to_equity_ratio
from metric_data m
join(select distinct ticker, sic, sic_description 
from companies) c
on m.ticker = c.ticker;



create view return_on_assets as
with metric_data as
(select 
ticker, 
date,
sum(case when metric_name = 'NetIncomeLoss' 
then metric_value end) as net_income,
sum(case when metric_name = 'Assets'
then metric_value end) as assets
from financials group by ticker, date)

select m.ticker, m.date, c.sic, c.sic_description,
round(m.net_income/nullif(m.assets, 0), 4)
as return_on_assets																	
from metric_data m
join(select distinct ticker, sic, sic_description from companies) c
on m.ticker = c.ticker;



create view revenue_growth as
with revenue_data as
(select ticker, date,
sum(case when metric_name = 'Revenues' 
then metric_value end) as revenue
from financials group by ticker, date),

revenue_with_prior as
(select r1.ticker, r1.date, 
r1.revenue as current_revenue, r2.revenue as prior_year_revenue
from revenue_data r1
left join revenue_data r2 on r1.ticker = r2.ticker
and r1.date = r2.date + interval '1 year')

select rwp.ticker, rwp.date, c.sic, c.sic_description,
round((rwp.current_revenue - rwp.prior_year_revenue)/
nullif(rwp.prior_year_revenue, 0), 4)
as revenue_growth from revenue_with_prior rwp
join(select distinct ticker, sic, sic_description from companies) c
on rwp.ticker = c.ticker;



create view industry_average_metrics as
with unique_companies as
(select distinct ticker, sic, sic_description
from companies),

metric_data as 
(select f.ticker, f.date, f.metric_name, f.metric_value,
uc.sic,	uc.sic_description
from financials f join unique_companies uc
on f.ticker = uc.ticker)

select sic, sic_description, date, metric_name,
round(avg(metric_value), 0) as industry_avg_value,
count(*) as companies_in_industry
from metric_data
group by sic, sic_description, date, metric_name
order by sic, date, metric_name;

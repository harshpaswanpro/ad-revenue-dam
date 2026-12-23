-- name: clean
-- One row for each day, website, ad space, country, device, buyer and order.
-- "House" lines are the line types that never earned anything all month.
create table ads as
with line as (
  select line_item_type_id, sum(total_revenue) = 0 as house
  from raw group by line_item_type_id
)
select date::date as day, site_id as site, ad_unit_id as space, geo_id as country,
       device_category_id as device, os_id as os, advertiser_id as buyer, order_id as deal,
       line.house, sum(total_impressions) as views, sum(total_revenue) as income,
       sum(viewable_impressions) as seen, sum(measurable_impressions) as measured
from raw join line using (line_item_type_id)
where total_impressions > 0 and total_revenue >= 0
group by all;

-- name: checks
select count(*) as rows,
       count(*) filter (total_revenue < 0) as negative_income,
       count(*) filter (total_impressions = 0) as no_views,
       count(*) filter (total_impressions = 0 and total_revenue > 0) as income_without_views,
       count(*) filter (viewable_impressions > measurable_impressions) as seen_more_than_measured,
       count(*) filter (total_impressions % 2 = 1) as odd_view_counts,
       count(distinct revenue_share_percent) as revenue_shares
from raw;

-- name: sites
select site, sum(views)::bigint as views, sum(income) as income,
       1000 * sum(income) / sum(views) as price,
       coalesce(sum(views) filter (house), 0)::bigint as unpaid
from ads group by site order by income desc;

-- name: buyers
select buyer, sum(views)::bigint as views, sum(income) as income,
       100 * sum(income) / sum(sum(income)) over () as share
from ads where not house group by buyer having sum(income) > 0 order by income desc;

-- name: site_buyers
select site, buyer, sum(views)::bigint as views, sum(income) as income
from ads group by site, buyer order by site, buyer;

-- name: attention
-- Price by how often the ads in a space are really seen. Band 0 is under 20% of the time, band 4 is 80% or more.
with space as (
  select site, space, sum(views) as views, sum(income) as income, sum(seen) / sum(measured) as seen
  from ads where not house group by site, space having sum(measured) > 0
)
select least(floor(seen * 5), 4)::int as band, count(*) as spaces,
       sum(views)::bigint as views, 1000 * sum(income) / sum(views) as price
from space group by band order by band;

-- name: attention_by_site
-- Does the same pattern hold inside each website? 1 is a perfect match, 0 is none, below 0 is the reverse.
with space as (
  select site, space, 1000 * sum(income) / sum(views) as price, sum(seen) / sum(measured) as seen
  from ads where not house group by site, space having sum(measured) > 0 and sum(views) >= $busy
)
select site, count(*) as spaces, corr(price, seen) as match
from space group by site having count(*) >= 5 order by site;

-- name: price_steps
-- How many ads sold in each price step. A step is five cents for 1,000 views.
select site, space, day >= $test_from as later,
       least(floor(1000 * income / views / $step + 1e-9), $steps)::int as step,
       sum(views)::bigint as views, sum(income) as income
from ads where not house group by site, space, later, step order by site, space, later, step;

-- name: daily
select site, day, sum(views)::bigint as views, sum(income) as income
from ads group by site, day order by site, day;

-- name: weeks
-- Why did income change? Split it into the number of ads and the price of each ad.
with week as (
  select site, date_trunc('week', day)::date as week,
         sum(views) as views, sum(income) as income, count(distinct day) as days
  from ads group by site, week
)
select a.week as week_before, b.week as week_after, site,
       a.income as income_before, b.income as income_after,
       (b.views - a.views) * (a.income / a.views + b.income / b.views) / 2 as from_views,
       (b.income / b.views - a.income / a.views) * (a.views + b.views) / 2 as from_price
from week a join week b using (site)
where a.days = 7 and b.days = 7 and b.week > a.week
order by week_before, week_after, site;

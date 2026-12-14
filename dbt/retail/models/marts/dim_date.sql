with bounds as (
    select min(sale_date) as d0, max(sale_date) as d1 from {{ ref('stg_sales') }}
)
select
    d::date                     as date_day,
    extract(isodow from d)::int as day_of_week,
    to_char(d, 'Dy')            as day_name,
    extract(week from d)::int   as iso_week,
    extract(month from d)::int  as month,
    extract(isodow from d) in (6, 7) as is_weekend
from bounds, generate_series(d0, d1, interval '1 day') as d

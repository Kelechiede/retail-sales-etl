select
    sale_date,
    store_id,
    count(distinct order_id)                  as orders,
    sum(qty)                                  as units,
    sum(revenue)::numeric(12,2)               as revenue,
    round(sum(revenue) / nullif(count(distinct order_id), 0), 2) as avg_order_value
from {{ ref('fct_sales') }}
group by sale_date, store_id

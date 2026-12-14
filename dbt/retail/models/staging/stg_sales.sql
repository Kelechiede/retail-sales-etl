with src as (
    select * from {{ source('raw', 'sales') }}
),
dedup as (
    select *,
           row_number() over (partition by order_id, product_id
                              order by _source_file desc) as rn
    from src
)
select
    order_id || '-' || product_id   as order_line_id,
    order_id,
    store_id,
    product_id,
    qty::int                        as qty,
    unit_price::numeric(10,2)       as unit_price,
    ts                              as sold_at,
    ts::date                        as sale_date,
    _source_file
from dedup
where rn = 1

{{ config(materialized='incremental', unique_key='order_line_id') }}

select
    order_line_id, order_id, store_id, product_id,
    sale_date, sold_at, qty, unit_price,
    (qty * unit_price)::numeric(12,2) as revenue
from {{ ref('stg_sales') }}
{% if is_incremental() %}
where sale_date >= (select coalesce(max(sale_date), '1900-01-01') from {{ this }})
{% endif %}

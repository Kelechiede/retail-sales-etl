select product_id, max(unit_price) as current_price
from {{ ref('stg_sales') }}
group by product_id

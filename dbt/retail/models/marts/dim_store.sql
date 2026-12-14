select distinct store_id, 'Store ' || right(store_id, 2) as store_name
from {{ ref('stg_sales') }}

{{
    config(
        materialized='table',
        tags=['core', 'dimension']
    )
}}

/*
    Payer dimension with plan details.
*/

with rates as (
    select distinct
        payer_name,
        plan_name,
        plan_id,
        plan_market_type
    from {{ ref('stg_negotiated_rates') }}
),

payer_ref as (
    select * from {{ ref('ref_payers') }}
),

final as (
    select
        -- Surrogate key
        {{ dbt_utils.generate_surrogate_key(['r.payer_name', 'r.plan_id']) }} as payer_key,
        
        -- Payer info
        r.payer_name,
        coalesce(p.payer_display_name, r.payer_name) as payer_display_name,
        coalesce(p.payer_type, 'Unknown') as payer_type,
        
        -- Plan info
        r.plan_name,
        r.plan_id,
        r.plan_market_type,
        
        -- Derived
        case r.plan_market_type
            when 'individual' then 'Individual/ACA'
            when 'group' then 'Employer Group'
            when 'small_group' then 'Small Group'
            when 'large_group' then 'Large Group'
            else 'Other'
        end as market_segment
        
    from rates r
    left join payer_ref p on upper(r.payer_name) = upper(p.payer_name)
)

select * from final

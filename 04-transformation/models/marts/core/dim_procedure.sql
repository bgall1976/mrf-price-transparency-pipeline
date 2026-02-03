{{
    config(
        materialized='table',
        tags=['core', 'dimension']
    )
}}

/*
    Procedure dimension based on billing codes (CPT/HCPCS).
*/

with billing_codes as (
    select * from {{ ref('ref_billing_codes') }}
),

-- Get distinct codes from rates if seed not available
rate_codes as (
    select distinct
        billing_code,
        billing_code_type
    from {{ ref('stg_negotiated_rates') }}
),

combined as (
    select
        coalesce(bc.billing_code, rc.billing_code) as billing_code,
        coalesce(bc.billing_code_type, rc.billing_code_type) as billing_code_type,
        bc.procedure_name,
        bc.procedure_category,
        bc.is_surgical
    from rate_codes rc
    left join billing_codes bc on rc.billing_code = bc.billing_code
),

final as (
    select
        -- Surrogate key
        {{ dbt_utils.generate_surrogate_key(['billing_code']) }} as procedure_key,
        
        -- Natural key
        billing_code,
        billing_code_type,
        
        -- Attributes
        coalesce(procedure_name, 'Unknown Procedure') as procedure_name,
        coalesce(procedure_category, 'Uncategorized') as procedure_category,
        coalesce(is_surgical, false) as is_surgical,
        
        -- Derived
        case
            when billing_code_type = 'CPT' then 'Physician Services'
            when billing_code_type = 'HCPCS' then 'Medical Equipment/Supplies'
            when billing_code_type = 'DRG' then 'Hospital Services'
            else 'Other'
        end as service_type
        
    from combined
)

select * from final

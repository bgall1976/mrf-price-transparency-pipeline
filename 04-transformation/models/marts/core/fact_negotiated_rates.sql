{{
    config(
        materialized='table',
        tags=['core', 'fact']
    )
}}

/*
    Fact table for negotiated rates.
    
    Grain: One row per rate agreement between payer-plan-provider-procedure combination.
    
    This is the central fact table for price transparency analysis.
*/

with rates as (
    select * from {{ ref('stg_negotiated_rates') }}
),

dim_provider as (
    select provider_key, npi 
    from {{ ref('dim_provider') }}
    where is_current = true
),

dim_procedure as (
    select procedure_key, billing_code 
    from {{ ref('dim_procedure') }}
),

dim_payer as (
    select payer_key, payer_name, plan_id 
    from {{ ref('dim_payer') }}
),

dim_date as (
    select date_key, full_date 
    from {{ ref('dim_date') }}
),

final as (
    select
        -- Surrogate key
        {{ dbt_utils.generate_surrogate_key([
            'r.rate_id'
        ]) }} as rate_key,
        
        -- Natural key
        r.rate_id,
        
        -- Dimension foreign keys
        coalesce(dp.provider_key, {{ dbt_utils.generate_surrogate_key(["'UNKNOWN'"]) }}) as provider_key,
        coalesce(dproc.procedure_key, {{ dbt_utils.generate_surrogate_key(["'UNKNOWN'"]) }}) as procedure_key,
        coalesce(dpy.payer_key, {{ dbt_utils.generate_surrogate_key(["'UNKNOWN'"]) }}) as payer_key,
        coalesce(dd.date_key, '19000101') as effective_date_key,
        
        -- Degenerate dimensions
        r.provider_npi,
        r.billing_code,
        r.billing_code_type,
        r.negotiated_type,
        r.billing_class,
        r.service_codes,
        
        -- Measures
        r.negotiated_rate,
        
        -- Dates
        r.effective_date,
        r.expiration_date,
        
        -- Metadata
        r.file_id,
        r.ingested_at,
        current_timestamp as dbt_loaded_at
        
    from rates r
    left join dim_provider dp on r.provider_npi = dp.npi
    left join dim_procedure dproc on r.billing_code = dproc.billing_code
    left join dim_payer dpy on r.payer_name = dpy.payer_name and r.plan_id = dpy.plan_id
    left join dim_date dd on r.effective_date = dd.full_date
)

select * from final

{{
    config(
        materialized='view',
        tags=['staging', 'rates']
    )
}}

/*
    Staging model for negotiated rates from MRF files.
    
    Applies:
    - Data type casting
    - Basic cleaning and standardization
    - Deduplication
    - Valid record filtering
*/

with source as (
    select * from {{ source('bronze', 'raw_negotiated_rates') }}
),

cleaned as (
    select
        -- Primary key
        rate_id,
        
        -- Payer info
        upper(trim(payer_name)) as payer_name,
        trim(plan_name) as plan_name,
        trim(plan_id) as plan_id,
        upper(trim(plan_market_type)) as plan_market_type,
        
        -- Billing code
        upper(trim(billing_code)) as billing_code,
        upper(trim(billing_code_type)) as billing_code_type,
        
        -- Rate information
        cast(negotiated_rate as decimal(12, 2)) as negotiated_rate,
        upper(trim(negotiated_type)) as negotiated_type,
        upper(trim(billing_class)) as billing_class,
        
        -- Provider info
        trim(provider_npi) as provider_npi,
        trim(provider_tin) as provider_tin,
        
        -- Service codes (place of service)
        service_codes,
        
        -- Metadata
        cast(effective_date as date) as effective_date,
        cast(expiration_date as date) as expiration_date,
        file_id,
        cast(ingested_at as timestamp) as ingested_at
        
    from source
    where 
        -- Filter out invalid records
        negotiated_rate is not null
        and negotiated_rate > 0
        and billing_code is not null
        and provider_npi is not null
        and length(provider_npi) = 10
),

-- Remove exact duplicates
deduplicated as (
    select
        *,
        row_number() over (
            partition by 
                payer_name, 
                plan_id, 
                billing_code, 
                provider_npi, 
                negotiated_type,
                billing_class
            order by ingested_at desc
        ) as row_num
    from cleaned
)

select * except(row_num)
from deduplicated
where row_num = 1

{{
    config(
        materialized='view',
        tags=['staging', 'providers']
    )
}}

/*
    Staging model for provider data.
    Combines data from NPPES registry and MRF provider references.
*/

with source as (
    select * from {{ source('bronze', 'raw_providers') }}
),

cleaned as (
    select
        -- Primary key
        trim(npi) as npi,
        
        -- Provider name
        trim(provider_first_name) as provider_first_name,
        trim(provider_last_name) as provider_last_name,
        trim(provider_organization_name) as provider_organization_name,
        
        -- Derived full name
        case
            when provider_organization_name is not null 
                then trim(provider_organization_name)
            else trim(coalesce(provider_first_name, '') || ' ' || coalesce(provider_last_name, ''))
        end as provider_name,
        
        -- Entity type (1=Individual, 2=Organization)
        cast(entity_type_code as integer) as entity_type_code,
        case entity_type_code
            when '1' then 'Individual'
            when '2' then 'Organization'
            else 'Unknown'
        end as entity_type,
        
        -- Specialty/Taxonomy
        trim(primary_taxonomy_code) as primary_taxonomy_code,
        trim(taxonomy_description) as specialty,
        
        -- Address
        trim(practice_address_line_1) as address_line_1,
        trim(practice_city) as city,
        upper(trim(practice_state)) as state,
        trim(practice_postal_code) as zip_code,
        left(trim(practice_postal_code), 5) as zip5,
        left(trim(practice_postal_code), 3) as zip3,
        
        -- Contact
        trim(practice_phone) as phone,
        
        -- Status
        case 
            when deactivation_date is null then true 
            else false 
        end as is_active,
        cast(deactivation_date as date) as deactivation_date,
        
        -- Metadata
        cast(enumeration_date as date) as enumeration_date,
        cast(last_update_date as date) as last_update_date
        
    from source
    where 
        npi is not null
        and length(trim(npi)) = 10
),

-- Get most recent record per NPI
deduplicated as (
    select
        *,
        row_number() over (
            partition by npi 
            order by last_update_date desc nulls last
        ) as row_num
    from cleaned
)

select * except(row_num)
from deduplicated
where row_num = 1

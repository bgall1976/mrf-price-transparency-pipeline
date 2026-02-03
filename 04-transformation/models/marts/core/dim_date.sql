{{
    config(
        materialized='table',
        tags=['core', 'dimension']
    )
}}

/*
    Standard date dimension.
*/

with date_spine as (
    {{ dbt_utils.date_spine(
        datepart="day",
        start_date="cast('2020-01-01' as date)",
        end_date="cast('2030-12-31' as date)"
    ) }}
),

final as (
    select
        cast({{ dbt.date_trunc('day', 'date_day') }} as varchar) as date_key,
        cast(date_day as date) as full_date,
        
        extract(year from date_day) as year,
        extract(quarter from date_day) as quarter,
        extract(month from date_day) as month,
        extract(day from date_day) as day_of_month,
        extract(dow from date_day) as day_of_week,
        extract(week from date_day) as week_of_year,
        
        case extract(month from date_day)
            when 1 then 'January'
            when 2 then 'February'
            when 3 then 'March'
            when 4 then 'April'
            when 5 then 'May'
            when 6 then 'June'
            when 7 then 'July'
            when 8 then 'August'
            when 9 then 'September'
            when 10 then 'October'
            when 11 then 'November'
            when 12 then 'December'
        end as month_name,
        
        cast(extract(year from date_day) as varchar) || '-' || 
            lpad(cast(extract(month from date_day) as varchar), 2, '0') as year_month,
            
        case 
            when extract(dow from date_day) in (0, 6) then true 
            else false 
        end as is_weekend
        
    from date_spine
)

select * from final

{{
    config(
        materialized='table',
        tags=['analytics', 'aggregates']
    )
}}

/*
    Rate Variance Analysis
    
    Calculates price variance for the same procedure across different payers.
    Key insight: How much prices vary for identical services.
*/

with rates as (
    select
        f.billing_code,
        f.negotiated_rate,
        p.payer_name,
        pr.procedure_name,
        pr.procedure_category,
        prov.state as provider_state,
        prov.zip3
    from {{ ref('fact_negotiated_rates') }} f
    join {{ ref('dim_payer') }} p on f.payer_key = p.payer_key
    join {{ ref('dim_procedure') }} pr on f.procedure_key = pr.procedure_key
    join {{ ref('dim_provider') }} prov on f.provider_key = prov.provider_key
    where prov.is_current = true
),

-- Aggregate by procedure and geography
agg_by_procedure_geo as (
    select
        billing_code,
        procedure_name,
        procedure_category,
        provider_state,
        
        count(*) as rate_count,
        count(distinct payer_name) as payer_count,
        
        min(negotiated_rate) as min_rate,
        max(negotiated_rate) as max_rate,
        avg(negotiated_rate) as avg_rate,
        
        -- Variance metrics
        max(negotiated_rate) - min(negotiated_rate) as rate_spread,
        stddev(negotiated_rate) as rate_stddev,
        
        -- Coefficient of variation (stddev / mean)
        case 
            when avg(negotiated_rate) > 0 
            then stddev(negotiated_rate) / avg(negotiated_rate) 
            else 0 
        end as coefficient_of_variation,
        
        -- Percentiles
        percentile_cont(0.25) within group (order by negotiated_rate) as rate_p25,
        percentile_cont(0.50) within group (order by negotiated_rate) as rate_median,
        percentile_cont(0.75) within group (order by negotiated_rate) as rate_p75,
        percentile_cont(0.90) within group (order by negotiated_rate) as rate_p90
        
    from rates
    group by 
        billing_code,
        procedure_name,
        procedure_category,
        provider_state
    having count(distinct payer_name) >= 2  -- Only include where we have comparison
),

final as (
    select
        {{ dbt_utils.generate_surrogate_key([
            'billing_code',
            'provider_state'
        ]) }} as variance_key,
        
        billing_code,
        procedure_name,
        procedure_category,
        provider_state,
        
        rate_count,
        payer_count,
        
        round(min_rate, 2) as min_rate,
        round(max_rate, 2) as max_rate,
        round(avg_rate, 2) as avg_rate,
        round(rate_median, 2) as median_rate,
        
        round(rate_spread, 2) as rate_spread,
        round(rate_spread / nullif(avg_rate, 0) * 100, 2) as spread_pct_of_avg,
        
        round(rate_stddev, 2) as rate_stddev,
        round(coefficient_of_variation, 4) as coefficient_of_variation,
        
        round(rate_p25, 2) as rate_p25,
        round(rate_p75, 2) as rate_p75,
        round(rate_p90, 2) as rate_p90,
        round(rate_p75 - rate_p25, 2) as interquartile_range,
        
        -- Variance tier for filtering
        case
            when coefficient_of_variation > 0.5 then 'High Variance'
            when coefficient_of_variation > 0.25 then 'Medium Variance'
            else 'Low Variance'
        end as variance_tier,
        
        current_timestamp as generated_at
        
    from agg_by_procedure_geo
)

select * from final
order by rate_spread desc

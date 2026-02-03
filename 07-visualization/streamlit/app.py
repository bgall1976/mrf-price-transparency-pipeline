"""
MRF Price Transparency Dashboard

Interactive Streamlit app for exploring healthcare price transparency data.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

# Page config
st.set_page_config(
    page_title="Healthcare Price Transparency",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .metric-card {
        background-color: #f0f2f6;
        border-radius: 10px;
        padding: 20px;
        margin: 10px 0;
    }
    .big-font {
        font-size: 24px !important;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)


@st.cache_data
def load_sample_data():
    """Load sample data for demo purposes."""
    # In production, this would query your data warehouse
    # For demo, we generate synthetic data
    
    import numpy as np
    np.random.seed(42)
    
    procedures = [
        ("99213", "Office Visit Level 3", "E&M"),
        ("99214", "Office Visit Level 4", "E&M"),
        ("80053", "Comprehensive Metabolic Panel", "Lab"),
        ("71046", "Chest X-Ray", "Radiology"),
        ("72148", "MRI Lumbar Spine", "Radiology"),
        ("45380", "Colonoscopy", "Surgery"),
    ]
    
    payers = ["Aetna", "UnitedHealthcare", "Cigna", "Anthem", "Humana"]
    states = ["MA", "NY", "CA", "TX", "FL"]
    
    data = []
    for proc_code, proc_name, category in procedures:
        base_rate = np.random.uniform(50, 500) if category != "Surgery" else np.random.uniform(500, 5000)
        
        for payer in payers:
            for state in states:
                rate = base_rate * np.random.uniform(0.7, 1.5) * (1 + (hash(payer + state) % 10) / 50)
                data.append({
                    "billing_code": proc_code,
                    "procedure_name": proc_name,
                    "category": category,
                    "payer_name": payer,
                    "state": state,
                    "negotiated_rate": round(rate, 2),
                })
    
    return pd.DataFrame(data)


def main():
    # Header
    st.title("💰 Healthcare Price Transparency Dashboard")
    st.markdown("Explore negotiated rates from Machine Readable Files (MRFs)")
    
    # Load data
    df = load_sample_data()
    
    # Sidebar filters
    st.sidebar.header("🔍 Filters")
    
    selected_procedures = st.sidebar.multiselect(
        "Procedure",
        options=df["procedure_name"].unique(),
        default=df["procedure_name"].unique()[:3]
    )
    
    selected_payers = st.sidebar.multiselect(
        "Payer",
        options=df["payer_name"].unique(),
        default=df["payer_name"].unique()
    )
    
    selected_states = st.sidebar.multiselect(
        "State",
        options=df["state"].unique(),
        default=df["state"].unique()
    )
    
    # Filter data
    filtered_df = df[
        (df["procedure_name"].isin(selected_procedures)) &
        (df["payer_name"].isin(selected_payers)) &
        (df["state"].isin(selected_states))
    ]
    
    # KPI Cards
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "Avg Rate",
            f"${filtered_df['negotiated_rate'].mean():,.2f}",
            delta=None
        )
    
    with col2:
        st.metric(
            "Min Rate",
            f"${filtered_df['negotiated_rate'].min():,.2f}",
        )
    
    with col3:
        st.metric(
            "Max Rate",
            f"${filtered_df['negotiated_rate'].max():,.2f}",
        )
    
    with col4:
        spread = filtered_df['negotiated_rate'].max() - filtered_df['negotiated_rate'].min()
        st.metric(
            "Price Spread",
            f"${spread:,.2f}",
        )
    
    st.markdown("---")
    
    # Charts
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📊 Rate by Payer")
        
        payer_avg = filtered_df.groupby("payer_name")["negotiated_rate"].mean().reset_index()
        payer_avg = payer_avg.sort_values("negotiated_rate", ascending=True)
        
        fig = px.bar(
            payer_avg,
            x="negotiated_rate",
            y="payer_name",
            orientation="h",
            color="negotiated_rate",
            color_continuous_scale="Blues",
            labels={"negotiated_rate": "Avg Rate ($)", "payer_name": "Payer"}
        )
        fig.update_layout(showlegend=False, height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("📍 Rate by State")
        
        state_avg = filtered_df.groupby("state")["negotiated_rate"].mean().reset_index()
        
        fig = px.choropleth(
            state_avg,
            locations="state",
            locationmode="USA-states",
            color="negotiated_rate",
            scope="usa",
            color_continuous_scale="Reds",
            labels={"negotiated_rate": "Avg Rate ($)"}
        )
        fig.update_layout(height=400, margin={"r": 0, "t": 0, "l": 0, "b": 0})
        st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    
    # Rate variance by procedure
    st.subheader("📈 Price Variance by Procedure")
    
    proc_stats = filtered_df.groupby("procedure_name").agg({
        "negotiated_rate": ["min", "max", "mean", "std"]
    }).reset_index()
    proc_stats.columns = ["procedure_name", "min_rate", "max_rate", "avg_rate", "std_rate"]
    proc_stats["spread"] = proc_stats["max_rate"] - proc_stats["min_rate"]
    proc_stats = proc_stats.sort_values("spread", ascending=False)
    
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        name="Min Rate",
        x=proc_stats["procedure_name"],
        y=proc_stats["min_rate"],
        marker_color="lightblue"
    ))
    
    fig.add_trace(go.Bar(
        name="Avg Rate",
        x=proc_stats["procedure_name"],
        y=proc_stats["avg_rate"],
        marker_color="steelblue"
    ))
    
    fig.add_trace(go.Bar(
        name="Max Rate",
        x=proc_stats["procedure_name"],
        y=proc_stats["max_rate"],
        marker_color="darkblue"
    ))
    
    fig.update_layout(
        barmode="group",
        height=400,
        xaxis_title="Procedure",
        yaxis_title="Rate ($)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02)
    )
    st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    
    # Data table
    st.subheader("📋 Detailed Data")
    
    # Format for display
    display_df = filtered_df.copy()
    display_df["negotiated_rate"] = display_df["negotiated_rate"].apply(lambda x: f"${x:,.2f}")
    
    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "billing_code": "Code",
            "procedure_name": "Procedure",
            "category": "Category",
            "payer_name": "Payer",
            "state": "State",
            "negotiated_rate": "Rate"
        }
    )
    
    # Download button
    csv = filtered_df.to_csv(index=False)
    st.download_button(
        label="📥 Download Data as CSV",
        data=csv,
        file_name="mrf_rates.csv",
        mime="text/csv"
    )
    
    # Footer
    st.markdown("---")
    st.markdown("""
    **About this dashboard**: This visualization explores healthcare price transparency data 
    from Machine Readable Files (MRFs) published by health insurers under the No Surprises Act.
    
    *Data shown is synthetic for demonstration purposes.*
    """)


if __name__ == "__main__":
    main()

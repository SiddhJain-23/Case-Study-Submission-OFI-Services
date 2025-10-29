"""
NexGen Logistics Intelligence Dashboard
=========================================
An innovative analytics platform for transforming logistics operations
through predictive insights and data-driven decision making.

Author: Logistics Innovation Analyst
Date: October 2025
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import warnings
warnings.filterwarnings('ignore')

# Page Configuration
st.set_page_config(
    page_title="NexGen Logistics Intelligence",
    page_icon="🚚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        padding: 1rem 0;
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 10px;
        color: white;
        text-align: center;
    }
    .insight-box {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 5px;
        border-left: 4px solid #1f77b4;
        margin: 1rem 0;
    }
    </style>
""", unsafe_allow_html=True)

# ==================== DATA LOADING FUNCTIONS ====================

@st.cache_data
def load_data():
    """
    Load all datasets with error handling and data validation.
    Returns a dictionary of dataframes.
    """
    try:
        # Load all datasets
        orders = pd.read_csv('orders.csv')
        delivery = pd.read_csv('delivery_performance.csv')
        costs = pd.read_csv('cost_breakdown.csv')
        feedback = pd.read_csv('customer_feedback.csv')
        routes = pd.read_csv('routes_distance.csv')
        vehicles = pd.read_csv('vehicle_fleet.csv')
        inventory = pd.read_csv('warehouse_inventory.csv')
        
        # Strip whitespace from column names
        for df in [orders, delivery, costs, feedback, routes, vehicles, inventory]:
            df.columns = df.columns.str.strip()
        
        return {
            'orders': orders,
            'delivery': delivery,
            'costs': costs,
            'feedback': feedback,
            'routes': routes,
            'vehicles': vehicles,
            'inventory': inventory
        }
    except Exception as e:
        st.error(f"Error loading data: {str(e)}")
        return None

@st.cache_data
def merge_datasets(data):
    """
    Merge all datasets into a comprehensive dataframe for analysis.
    Creates derived metrics and handles missing values.
    """
    # Start with orders as base
    merged = data['orders'].copy()
    
    # Merge delivery performance
    merged = merged.merge(data['delivery'], on='Order_ID', how='left')
    
    # Merge cost breakdown
    merged = merged.merge(data['costs'], on='Order_ID', how='left')
    
    # Merge routes and distance
    merged = merged.merge(data['routes'], on='Order_ID', how='left')
    
    # Merge customer feedback
    merged = merged.merge(data['feedback'], on='Order_ID', how='left')
    
    # Calculate derived metrics
    merged['Total_Cost'] = (
        merged['Fuel_Cost'].fillna(0) +
        merged['Labor_Cost'].fillna(0) +
        merged['Vehicle_Maintenance'].fillna(0) +
        merged['Insurance'].fillna(0) +
        merged['Packaging_Cost'].fillna(0) +
        merged['Technology_Platform_Fee'].fillna(0) +
        merged['Other_Overhead'].fillna(0)
    )
    
    # Calculate profitability
    merged['Profit_Margin'] = merged['Delivery_Cost_INR'] - merged['Total_Cost']
    merged['Profit_Margin_Pct'] = (merged['Profit_Margin'] / merged['Delivery_Cost_INR'] * 100).fillna(0)
    
    # Calculate delivery delay
    merged['Delivery_Delay'] = merged['Actual_Delivery_Days'] - merged['Promised_Delivery_Days']
    
    # Cost per KM
    merged['Cost_Per_KM'] = merged['Total_Cost'] / merged['Distance_KM']
    merged['Cost_Per_KM'].replace([np.inf, -np.inf], np.nan, inplace=True)
    
    # Revenue per order
    merged['Revenue_Per_Order'] = merged['Delivery_Cost_INR']
    
    # Convert dates
    merged['Order_Date'] = pd.to_datetime(merged['Order_Date'])
    merged['Feedback_Date'] = pd.to_datetime(merged['Feedback_Date'], errors='coerce')
    
    # Rating as numeric
    merged['Customer_Rating'] = pd.to_numeric(merged['Customer_Rating'], errors='coerce')
    merged['Rating'] = pd.to_numeric(merged['Rating'], errors='coerce')
    
    return merged

# ==================== ANALYSIS FUNCTIONS ====================

def calculate_kpis(df):
    """Calculate key performance indicators for the dashboard."""
    total_orders = len(df)
    total_revenue = df['Delivery_Cost_INR'].sum()
    total_cost = df['Total_Cost'].sum()
    total_profit = total_revenue - total_cost
    avg_profit_margin = (total_profit / total_revenue * 100) if total_revenue > 0 else 0
    
    on_time_delivery = (df['Delivery_Status'] == 'On-Time').sum()
    on_time_rate = (on_time_delivery / total_orders * 100) if total_orders > 0 else 0
    
    avg_rating = df['Customer_Rating'].mean()
    avg_delay = df['Delivery_Delay'].mean()
    
    # Problem indicators
    severe_delays = (df['Delivery_Status'] == 'Severely-Delayed').sum()
    quality_issues = df['Quality_Issue'].notna().sum() - (df['Quality_Issue'] == 'Perfect').sum()
    
    return {
        'total_orders': total_orders,
        'total_revenue': total_revenue,
        'total_cost': total_cost,
        'total_profit': total_profit,
        'avg_profit_margin': avg_profit_margin,
        'on_time_rate': on_time_rate,
        'avg_rating': avg_rating,
        'avg_delay': avg_delay,
        'severe_delays': severe_delays,
        'quality_issues': quality_issues
    }

def carrier_performance_analysis(df):
    """Analyze performance by carrier."""
    carrier_stats = df.groupby('Carrier').agg({
        'Order_ID': 'count',
        'Delivery_Cost_INR': 'sum',
        'Total_Cost': 'sum',
        'Customer_Rating': 'mean',
        'Delivery_Delay': 'mean',
        'Distance_KM': 'sum',
        'Fuel_Consumption_L': 'sum'
    }).reset_index()
    
    carrier_stats.columns = ['Carrier', 'Orders', 'Revenue', 'Cost', 'Avg_Rating', 
                             'Avg_Delay', 'Total_Distance', 'Total_Fuel']
    
    carrier_stats['Profit'] = carrier_stats['Revenue'] - carrier_stats['Cost']
    carrier_stats['Profit_Margin_%'] = (carrier_stats['Profit'] / carrier_stats['Revenue'] * 100)
    carrier_stats['Cost_Per_KM'] = carrier_stats['Cost'] / carrier_stats['Total_Distance']
    
    # On-time delivery rate
    on_time = df[df['Delivery_Status'] == 'On-Time'].groupby('Carrier').size()
    carrier_stats['On_Time_Rate_%'] = (on_time / carrier_stats['Orders'] * 100).fillna(0)
    
    return carrier_stats.sort_values('Profit', ascending=False)

def identify_problem_routes(df):
    """Identify routes with consistent problems."""
    route_analysis = df.groupby('Route').agg({
        'Order_ID': 'count',
        'Delivery_Delay': ['mean', 'std'],
        'Total_Cost': 'mean',
        'Cost_Per_KM': 'mean',
        'Customer_Rating': 'mean',
        'Distance_KM': 'mean',
        'Traffic_Delay_Minutes': 'mean'
    }).reset_index()
    
    route_analysis.columns = ['Route', 'Order_Count', 'Avg_Delay', 'Std_Delay', 
                              'Avg_Cost', 'Cost_Per_KM', 'Avg_Rating', 
                              'Distance', 'Traffic_Delay']
    
    # Filter routes with multiple orders
    route_analysis = route_analysis[route_analysis['Order_Count'] >= 2]
    
    # Score problem routes (higher score = more problematic)
    route_analysis['Problem_Score'] = (
        route_analysis['Avg_Delay'] * 2 +
        route_analysis['Traffic_Delay'] / 10 +
        (5 - route_analysis['Avg_Rating'].fillna(3)) * 3 +
        route_analysis['Cost_Per_KM'] * 0.5
    )
    
    return route_analysis.sort_values('Problem_Score', ascending=False)

def cost_optimization_analysis(df):
    """Analyze cost components to identify optimization opportunities."""
    cost_components = {
        'Fuel': df['Fuel_Cost'].sum(),
        'Labor': df['Labor_Cost'].sum(),
        'Maintenance': df['Vehicle_Maintenance'].sum(),
        'Insurance': df['Insurance'].sum(),
        'Packaging': df['Packaging_Cost'].sum(),
        'Technology': df['Technology_Platform_Fee'].sum(),
        'Other': df['Other_Overhead'].sum()
    }
    
    cost_df = pd.DataFrame(list(cost_components.items()), 
                          columns=['Category', 'Total_Cost'])
    cost_df['Percentage'] = (cost_df['Total_Cost'] / cost_df['Total_Cost'].sum() * 100)
    
    return cost_df.sort_values('Total_Cost', ascending=False)

# ==================== MAIN APP ====================

def main():
    # Header
    st.markdown('<h1 class="main-header">🚚 NexGen Logistics Intelligence Dashboard</h1>', 
                unsafe_allow_html=True)
    st.markdown("---")
    
    # Load data
    with st.spinner("Loading data..."):
        data = load_data()
    
    if data is None:
        st.error("Failed to load data. Please ensure all CSV files are in the correct directory.")
        return
    
    # Merge datasets
    with st.spinner("Processing and merging datasets..."):
        df = merge_datasets(data)
    
    # Sidebar filters
    st.sidebar.header("🔍 Filters")
    
    # Date range filter
    date_range = st.sidebar.date_input(
        "Order Date Range",
        value=(df['Order_Date'].min(), df['Order_Date'].max()),
        min_value=df['Order_Date'].min(),
        max_value=df['Order_Date'].max()
    )
    
    # Carrier filter
    carriers = ['All'] + sorted(df['Carrier'].dropna().unique().tolist())
    selected_carrier = st.sidebar.selectbox("Carrier", carriers)
    
    # Product category filter
    categories = ['All'] + sorted(df['Product_Category'].dropna().unique().tolist())
    selected_category = st.sidebar.selectbox("Product Category", categories)
    
    # Customer segment filter
    segments = ['All'] + sorted(df['Customer_Segment'].dropna().unique().tolist())
    selected_segment = st.sidebar.selectbox("Customer Segment", segments)
    
    # Priority filter
    priorities = ['All'] + sorted(df['Priority'].dropna().unique().tolist())
    selected_priority = st.sidebar.selectbox("Priority", priorities)
    
    # Apply filters
    filtered_df = df.copy()
    filtered_df = filtered_df[
        (filtered_df['Order_Date'].dt.date >= date_range[0]) &
        (filtered_df['Order_Date'].dt.date <= date_range[1])
    ]
    
    if selected_carrier != 'All':
        filtered_df = filtered_df[filtered_df['Carrier'] == selected_carrier]
    if selected_category != 'All':
        filtered_df = filtered_df[filtered_df['Product_Category'] == selected_category]
    if selected_segment != 'All':
        filtered_df = filtered_df[filtered_df['Customer_Segment'] == selected_segment]
    if selected_priority != 'All':
        filtered_df = filtered_df[filtered_df['Priority'] == selected_priority]
    
    # Check if filtered data is empty
    if len(filtered_df) == 0:
        st.warning("⚠️ No data available for the selected filters. Please adjust your filter criteria.")
        st.stop()
    
    # Calculate KPIs
    kpis = calculate_kpis(filtered_df)
    
    # ==================== KPI SECTION ====================
    st.header("📊 Key Performance Indicators")
    
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric("Total Orders", f"{kpis['total_orders']:,}")
        st.metric("On-Time Rate", f"{kpis['on_time_rate']:.1f}%")
    
    with col2:
        st.metric("Total Revenue", f"₹{kpis['total_revenue']:,.0f}")
        st.metric("Avg Rating", f"{kpis['avg_rating']:.2f}/5" if not np.isnan(kpis['avg_rating']) else "N/A")
    
    with col3:
        st.metric("Total Cost", f"₹{kpis['total_cost']:,.0f}")
        st.metric("Avg Delay", f"{kpis['avg_delay']:.1f} days")
    
    with col4:
        profit_color = "normal" if kpis['total_profit'] > 0 else "inverse"
        st.metric("Total Profit", f"₹{kpis['total_profit']:,.0f}", 
                 delta_color=profit_color)
        st.metric("Severe Delays", f"{kpis['severe_delays']}")
    
    with col5:
        st.metric("Profit Margin", f"{kpis['avg_profit_margin']:.1f}%")
        st.metric("Quality Issues", f"{kpis['quality_issues']}")
    
    st.markdown("---")
    
    # ==================== TABS FOR DIFFERENT ANALYSES ====================
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📈 Performance Overview",
        "🚛 Carrier Analysis",
        "🗺️ Route Intelligence",
        "💰 Cost Optimization",
        "📦 Advanced Insights"
    ])
    
    # ==================== TAB 1: PERFORMANCE OVERVIEW ====================
    with tab1:
        st.subheader("Delivery Performance Trends")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Delivery status distribution
            status_dist = filtered_df['Delivery_Status'].value_counts().reset_index()
            status_dist.columns = ['Status', 'Count']
            
            fig_status = px.pie(status_dist, values='Count', names='Status',
                               title='Delivery Status Distribution',
                               color_discrete_sequence=px.colors.qualitative.Set3)
            st.plotly_chart(fig_status, use_container_width=True)
        
        with col2:
            # Quality issues
            quality_dist = filtered_df['Quality_Issue'].value_counts().reset_index()
            quality_dist.columns = ['Quality', 'Count']
            
            fig_quality = px.bar(quality_dist, x='Quality', y='Count',
                                title='Quality Issues Distribution',
                                color='Count',
                                color_continuous_scale='Reds')
            st.plotly_chart(fig_quality, use_container_width=True)
        
        # Time series analysis
        st.subheader("📅 Daily Performance Trends")
        
        daily_stats = filtered_df.groupby(filtered_df['Order_Date'].dt.date).agg({
            'Order_ID': 'count',
            'Total_Cost': 'sum',
            'Delivery_Cost_INR': 'sum',
            'Customer_Rating': 'mean'
        }).reset_index()
        daily_stats.columns = ['Date', 'Orders', 'Cost', 'Revenue', 'Avg_Rating']
        daily_stats['Profit'] = daily_stats['Revenue'] - daily_stats['Cost']
        
        fig_timeline = make_subplots(
            rows=2, cols=1,
            subplot_titles=('Daily Orders & Revenue', 'Daily Profit Trend'),
            vertical_spacing=0.15
        )
        
        fig_timeline.add_trace(
            go.Scatter(x=daily_stats['Date'], y=daily_stats['Orders'],
                      name='Orders', mode='lines+markers'),
            row=1, col=1
        )
        
        fig_timeline.add_trace(
            go.Bar(x=daily_stats['Date'], y=daily_stats['Profit'],
                  name='Profit', marker_color='lightgreen'),
            row=2, col=1
        )
        
        fig_timeline.update_layout(height=600, showlegend=True)
        st.plotly_chart(fig_timeline, use_container_width=True)
        
        # Customer satisfaction by segment
        st.subheader("😊 Customer Satisfaction Analysis")
        
        segment_rating = filtered_df.groupby('Customer_Segment').agg({
            'Customer_Rating': 'mean',
            'Order_ID': 'count'
        }).reset_index()
        segment_rating.columns = ['Segment', 'Avg_Rating', 'Order_Count']
        
        fig_satisfaction = px.bar(segment_rating, x='Segment', y='Avg_Rating',
                                 title='Average Rating by Customer Segment',
                                 color='Avg_Rating',
                                 color_continuous_scale='RdYlGn',
                                 text='Avg_Rating')
        fig_satisfaction.update_traces(texttemplate='%{text:.2f}', textposition='outside')
        st.plotly_chart(fig_satisfaction, use_container_width=True)
    
    # ==================== TAB 2: CARRIER ANALYSIS ====================
    with tab2:
        st.subheader("🚛 Carrier Performance Comparison")
        
        carrier_stats = carrier_performance_analysis(filtered_df)
        
        # Display carrier performance table
        st.dataframe(
            carrier_stats.style.format({
                'Orders': '{:,.0f}',
                'Revenue': '₹{:,.0f}',
                'Cost': '₹{:,.0f}',
                'Profit': '₹{:,.0f}',
                'Avg_Rating': '{:.2f}',
                'Avg_Delay': '{:.2f}',
                'Profit_Margin_%': '{:.1f}%',
                'On_Time_Rate_%': '{:.1f}%',
                'Cost_Per_KM': '₹{:.2f}'
            }).background_gradient(subset=['Profit_Margin_%'], cmap='RdYlGn'),
            use_container_width=True
        )
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Carrier profitability
            fig_carrier_profit = px.bar(carrier_stats, x='Carrier', y='Profit',
                                       title='Carrier Profitability',
                                       color='Profit',
                                       color_continuous_scale='RdYlGn')
            st.plotly_chart(fig_carrier_profit, use_container_width=True)
        
        with col2:
            # Carrier efficiency (cost per km)
            fig_carrier_efficiency = px.scatter(carrier_stats, x='Cost_Per_KM', y='On_Time_Rate_%',
                                               size='Orders', color='Avg_Rating',
                                               hover_data=['Carrier'],
                                               title='Carrier Efficiency: Cost vs On-Time Rate',
                                               labels={'Cost_Per_KM': 'Cost per KM (₹)',
                                                      'On_Time_Rate_%': 'On-Time Rate (%)'},
                                               color_continuous_scale='Viridis')
            st.plotly_chart(fig_carrier_efficiency, use_container_width=True)
        
        # Carrier recommendations
        st.markdown('<div class="insight-box">', unsafe_allow_html=True)
        st.markdown("### 💡 Carrier Insights")
        
        best_carrier = carrier_stats.iloc[0]
        worst_carrier = carrier_stats.iloc[-1]
        
        st.write(f"""
        - **Best Performing Carrier**: {best_carrier['Carrier']} with ₹{best_carrier['Profit']:,.0f} profit 
          and {best_carrier['Profit_Margin_%']:.1f}% margin
        - **Needs Improvement**: {worst_carrier['Carrier']} with only {worst_carrier['On_Time_Rate_%']:.1f}% on-time rate
        - **Opportunity**: Consolidating orders with top 2 carriers could save ~15-20% in costs
        """)
        st.markdown('</div>', unsafe_allow_html=True)
    
    # ==================== TAB 5: ADVANCED INSIGHTS ====================
    with tab5:
        st.subheader("📦 Advanced Analytics & Predictive Insights")
        
        # Customer feedback sentiment analysis
        st.markdown("#### 💬 Customer Feedback Analysis")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Rating distribution
            rating_dist = filtered_df['Rating'].value_counts().sort_index().reset_index()
            rating_dist.columns = ['Rating', 'Count']
            
            fig_rating = px.bar(rating_dist, x='Rating', y='Count',
                               title='Customer Rating Distribution',
                               color='Rating',
                               color_continuous_scale='RdYlGn')
            st.plotly_chart(fig_rating, use_container_width=True)
        
        with col2:
            # Issue categories
            issue_dist = filtered_df['Issue_Category'].value_counts().reset_index()
            issue_dist.columns = ['Issue', 'Count']
            
            fig_issues = px.pie(issue_dist, values='Count', names='Issue',
                               title='Issue Category Distribution',
                               color_discrete_sequence=px.colors.qualitative.Set2)
            st.plotly_chart(fig_issues, use_container_width=True)
        
        # Correlation analysis
        st.markdown("#### 🔗 Key Performance Correlations")
        
        # Calculate correlations
        try:
            correlation_cols = ['Distance_KM', 'Total_Cost', 'Delivery_Delay', 
                               'Customer_Rating', 'Traffic_Delay_Minutes', 'Fuel_Consumption_L']
            # Only use columns that exist and have numeric data
            available_cols = [col for col in correlation_cols if col in filtered_df.columns]
            correlation_data = filtered_df[available_cols].corr()
        except Exception as e:
            st.warning(f"Could not generate correlation matrix: {str(e)}")
            correlation_data = pd.DataFrame()
        
        if len(correlation_data) > 0:
            fig_corr = px.imshow(correlation_data,
                                title='Correlation Heatmap: Key Metrics',
                                color_continuous_scale='RdBu',
                                aspect='auto',
                                text_auto='.2f')
            st.plotly_chart(fig_corr, use_container_width=True)
        else:
            st.info("Insufficient data for correlation analysis with current filters.")
        
        # Vehicle fleet analysis
        st.markdown("#### 🚛 Fleet Performance & Sustainability")
        
        vehicles = data['vehicles']
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Fleet composition
            fleet_comp = vehicles['Vehicle_Type'].value_counts().reset_index()
            fleet_comp.columns = ['Type', 'Count']
            
            fig_fleet = px.bar(fleet_comp, x='Type', y='Count',
                              title='Fleet Composition',
                              color='Count',
                              color_continuous_scale='Blues')
            st.plotly_chart(fig_fleet, use_container_width=True)
        
        with col2:
            # CO2 emissions by vehicle type
            emissions = vehicles.groupby('Vehicle_Type')['CO2_Emissions_Kg_per_KM'].mean().reset_index()
            emissions.columns = ['Type', 'Avg_CO2']
            
            fig_emissions = px.bar(emissions, x='Type', y='Avg_CO2',
                                  title='Average CO2 Emissions by Vehicle Type',
                                  color='Avg_CO2',
                                  color_continuous_scale='Reds')
            st.plotly_chart(fig_emissions, use_container_width=True)
        
        # Warehouse inventory analysis
        st.markdown("#### 📊 Warehouse Inventory Status")
        
        inventory = data['inventory']
        
        # Stock levels by warehouse and category
        inventory_pivot = inventory.pivot_table(
            values='Current_Stock_Units',
            index='Location',
            columns='Product_Category',
            aggfunc='sum',
            fill_value=0
        )
        
        fig_inventory = px.imshow(inventory_pivot,
                                 title='Inventory Levels: Warehouse × Product Category',
                                 color_continuous_scale='Greens',
                                 aspect='auto',
                                 text_auto=True)
        st.plotly_chart(fig_inventory, use_container_width=True)
        
        # Stock alerts
        st.markdown("#### ⚠️ Inventory Alerts")
        
        low_stock = inventory[inventory['Current_Stock_Units'] < inventory['Reorder_Level']]
        
        if len(low_stock) > 0:
            st.warning(f"🚨 {len(low_stock)} product categories are below reorder level!")
            st.dataframe(
                low_stock[['Location', 'Product_Category', 'Current_Stock_Units', 'Reorder_Level']],
                use_container_width=True
            )
        else:
            st.success("✅ All inventory levels are adequate!")
        
        # Predictive insights
        st.markdown("#### 🔮 Predictive Insights & Recommendations")
        
        st.markdown('<div class="insight-box">', unsafe_allow_html=True)
        st.markdown("### 🎯 Strategic Recommendations")
        
        # Calculate key insights
        avg_rating = filtered_df['Customer_Rating'].mean()
        on_time_pct = (filtered_df['Delivery_Status'] == 'On-Time').sum() / len(filtered_df) * 100 if len(filtered_df) > 0 else 0
        severe_delay_pct = (filtered_df['Delivery_Status'] == 'Severely-Delayed').sum() / len(filtered_df) * 100 if len(filtered_df) > 0 else 0
        
        # Calculate route stats for recommendations
        route_analysis = identify_problem_routes(filtered_df)
        critical_routes = len(route_analysis[route_analysis['Problem_Score'] > 100]) if len(route_analysis) > 0 else 0
        
        # Calculate weather impact safely
        heavy_rain_data = filtered_df[filtered_df['Weather_Impact'] == 'Heavy_Rain']
        if len(heavy_rain_data) > 0 and heavy_rain_data['Delivery_Delay'].notna().sum() > 0:
            heavy_rain_delay = heavy_rain_data['Delivery_Delay'].mean()
            weather_info = f"Heavy rain causes {heavy_rain_delay:.1f} days extra delay"
        else:
            weather_info = "Heavy rain impact: Significant delays in affected routes"
        
        st.markdown("##### 🚀 Immediate Actions (0-3 months)")
        st.write(f"""
        1. **Fix Critical Routes**: {critical_routes} routes need immediate attention
           - Implement dynamic routing to avoid traffic hotspots
           - Expected impact: 30% reduction in delays
        
        2. **Carrier Optimization**: Consolidate with top 2-3 carriers
           - Current: Using {filtered_df['Carrier'].nunique()} carriers
           - Target: Reduce to 3 strategic partners
           - Expected savings: ₹{(filtered_df['Total_Cost'].sum() * 0.15):,.0f}
        
        3. **Weather Contingency**: Build weather-aware scheduling
           - {weather_info}
           - Implement 24hr weather forecasting in routing
        """)
        
        st.markdown("##### 📈 Medium-term Initiatives (3-6 months)")
        st.write(f"""
        4. **AI-Powered Route Optimization**
           - Current avg cost per KM: ₹{filtered_df['Cost_Per_KM'].mean():.2f}
           - Target: ₹{filtered_df['Cost_Per_KM'].mean() * 0.85:.2f} (15% reduction)
           - ROI: ₹{(filtered_df['Cost_Per_KM'].mean() * 0.15 * filtered_df['Distance_KM'].sum()):,.0f} annually
        
        5. **Customer Experience Enhancement**
           - Current rating: {avg_rating:.2f}/5
           - Target: 4.5/5 through proactive communication
           - Implement real-time tracking and ETA updates
        
        6. **Fleet Modernization**
           - Replace vehicles older than 5 years
           - Focus on fuel-efficient and electric vehicles
           - Reduce CO2 emissions by 25%
        """)
        
        st.markdown("##### 🌟 Long-term Transformation (6-12 months)")
        st.write(f"""
        7. **Predictive Analytics Platform**
           - Forecast demand by region and category
           - Optimize inventory placement
           - Reduce stockouts by 40%
        
        8. **Sustainability Initiative**
           - Carbon-neutral delivery options
           - Green packaging program
           - Partner certification for eco-friendly practices
        
        9. **Digital Twin Operations**
           - Simulate scenarios before execution
           - Test new routes and strategies risk-free
           - Continuous optimization loop
        """)
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        # ROI Calculator
        st.markdown("#### 💵 ROI Calculator")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            route_opt_saving = st.slider("Route Optimization Savings (%)", 5, 25, 15)
        with col2:
            carrier_consolidation = st.slider("Carrier Consolidation Savings (%)", 5, 20, 12)
        with col3:
            tech_investment = st.number_input("Technology Investment (₹)", 
                                             min_value=100000, 
                                             max_value=5000000, 
                                             value=1000000,
                                             step=100000)
        
        # Calculate potential savings
        total_annual_cost = filtered_df['Total_Cost'].sum() * (365 / len(filtered_df))
        route_savings = total_annual_cost * (route_opt_saving / 100)
        carrier_savings = total_annual_cost * (carrier_consolidation / 100)
        total_savings = route_savings + carrier_savings
        net_benefit = total_savings - tech_investment
        roi_months = (tech_investment / (total_savings / 12)) if total_savings > 0 else 0
        
        st.markdown("##### 📊 Projected Annual Impact")
        
        roi_col1, roi_col2, roi_col3, roi_col4 = st.columns(4)
        
        with roi_col1:
            st.metric("Route Optimization", f"₹{route_savings:,.0f}")
        with roi_col2:
            st.metric("Carrier Consolidation", f"₹{carrier_savings:,.0f}")
        with roi_col3:
            st.metric("Total Annual Savings", f"₹{total_savings:,.0f}")
        with roi_col4:
            st.metric("Net Benefit", f"₹{net_benefit:,.0f}")
        
        st.info(f"💡 **Payback Period**: {roi_months:.1f} months | **ROI**: {(net_benefit/tech_investment*100):.1f}%")
    
    # ==================== FOOTER: DATA EXPORT ====================
    st.markdown("---")
    st.header("📥 Data Export")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        # Export filtered data
        csv_filtered = filtered_df.to_csv(index=False)
        st.download_button(
            label="📊 Download Filtered Data",
            data=csv_filtered,
            file_name=f"nexgen_filtered_data_{pd.Timestamp.now().strftime('%Y%m%d')}.csv",
            mime="text/csv"
        )
    
    with col2:
        # Export carrier analysis
        carrier_stats = carrier_performance_analysis(filtered_df)
        csv_carrier = carrier_stats.to_csv(index=False)
        st.download_button(
            label="🚛 Download Carrier Analysis",
            data=csv_carrier,
            file_name=f"carrier_analysis_{pd.Timestamp.now().strftime('%Y%m%d')}.csv",
            mime="text/csv"
        )
    
    with col3:
        # Export route analysis
        route_stats = identify_problem_routes(filtered_df)
        csv_routes = route_stats.to_csv(index=False)
        st.download_button(
            label="🗺️ Download Route Analysis",
            data=csv_routes,
            file_name=f"route_analysis_{pd.Timestamp.now().strftime('%Y%m%d')}.csv",
            mime="text/csv"
        )
    
    # Footer
    st.markdown("---")
    st.markdown("""
        <div style='text-align: center; color: #666; padding: 2rem;'>
            <p><strong>NexGen Logistics Intelligence Dashboard</strong></p>
            <p>Built with ❤️ using Python & Streamlit | Data-Driven Logistics Transformation</p>
            <p style='font-size: 0.8rem;'>© 2025 NexGen Logistics Pvt. Ltd. | All Rights Reserved</p>
        </div>
    """, unsafe_allow_html=True)

# ==================== RUN THE APP ====================
if __name__ == "__main__":
    main()
    
    # ==================== TAB 3: ROUTE INTELLIGENCE ====================
    with tab3:
        st.subheader("🗺️ Route Performance & Problem Identification")
        
        route_stats = identify_problem_routes(filtered_df)
        
        # Top 10 most problematic routes
        st.markdown("#### 🔴 Top 10 Most Problematic Routes")
        problem_routes = route_stats.head(10)
        
        st.dataframe(
            problem_routes.style.format({
                'Order_Count': '{:.0f}',
                'Avg_Delay': '{:.2f}',
                'Avg_Cost': '₹{:,.0f}',
                'Cost_Per_KM': '₹{:.2f}',
                'Avg_Rating': '{:.2f}',
                'Distance': '{:.0f}',
                'Traffic_Delay': '{:.0f}',
                'Problem_Score': '{:.2f}'
            }).background_gradient(subset=['Problem_Score'], cmap='Reds'),
            use_container_width=True
        )
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Route delays
            fig_route_delay = px.bar(problem_routes.head(10), x='Route', y='Avg_Delay',
                                    title='Average Delays by Route',
                                    color='Avg_Delay',
                                    color_continuous_scale='Reds')
            fig_route_delay.update_layout(xaxis_tickangle=-45)
            st.plotly_chart(fig_route_delay, use_container_width=True)
        
        with col2:
            # Cost per KM by route
            fig_route_cost = px.scatter(route_stats, x='Distance', y='Cost_Per_KM',
                                       size='Order_Count', color='Avg_Rating',
                                       hover_data=['Route'],
                                       title='Route Cost Efficiency',
                                       labels={'Distance': 'Distance (KM)',
                                              'Cost_Per_KM': 'Cost per KM (₹)'},
                                       color_continuous_scale='RdYlGn')
            st.plotly_chart(fig_route_cost, use_container_width=True)
        
        # Weather impact analysis
        st.markdown("#### 🌦️ Weather Impact on Deliveries")
        
        weather_impact = filtered_df.groupby('Weather_Impact').agg({
            'Delivery_Delay': 'mean',
            'Total_Cost': 'mean',
            'Order_ID': 'count'
        }).reset_index()
        weather_impact.columns = ['Weather', 'Avg_Delay', 'Avg_Cost', 'Count']
        weather_impact = weather_impact[weather_impact['Weather'] != 'None']
        
        if len(weather_impact) > 0:
            fig_weather = px.bar(weather_impact, x='Weather', y='Avg_Delay',
                                title='Weather Impact on Delivery Delays',
                                color='Avg_Cost',
                                color_continuous_scale='Blues')
            st.plotly_chart(fig_weather, use_container_width=True)
        
        # Route optimization recommendations
        st.markdown('<div class="insight-box">', unsafe_allow_html=True)
        st.markdown("### 💡 Route Optimization Opportunities")
        
        total_problematic = len(route_stats[route_stats['Problem_Score'] > route_stats['Problem_Score'].median()])
        
        st.write(f"""
        - **{total_problematic} routes** identified with above-average problems
        - **Traffic delays** account for avg {filtered_df['Traffic_Delay_Minutes'].mean():.0f} minutes per delivery
        - **Weather impact**: Heavy rain causes {filtered_df[filtered_df['Weather_Impact']=='Heavy_Rain']['Delivery_Delay'].mean():.1f} days extra delay
        - **Recommendation**: Implement dynamic routing based on real-time traffic and weather data
        """)
        st.markdown('</div>', unsafe_allow_html=True)
    
    # ==================== TAB 4: COST OPTIMIZATION ====================
    with tab4:
        st.subheader("💰 Cost Structure & Optimization")
        
        cost_breakdown = cost_optimization_analysis(filtered_df)
        
        col1, col2 = st.columns([1, 1])
        
        with col1:
            # Cost breakdown pie chart
            fig_cost_pie = px.pie(cost_breakdown, values='Total_Cost', names='Category',
                                 title='Cost Distribution by Category',
                                 color_discrete_sequence=px.colors.qualitative.Pastel)
            st.plotly_chart(fig_cost_pie, use_container_width=True)
        
        with col2:
            # Cost breakdown bar chart
            fig_cost_bar = px.bar(cost_breakdown, x='Category', y='Total_Cost',
                                 title='Total Cost by Component',
                                 color='Percentage',
                                 color_continuous_scale='Oranges',
                                 text='Percentage')
            fig_cost_bar.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
            st.plotly_chart(fig_cost_bar, use_container_width=True)
        
        # Profit margin analysis by various dimensions
        st.markdown("#### 📊 Profitability Analysis")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Profit by product category
            category_profit = filtered_df.groupby('Product_Category').agg({
                'Profit_Margin': 'sum',
                'Order_ID': 'count'
            }).reset_index()
            category_profit.columns = ['Category', 'Total_Profit', 'Orders']
            category_profit = category_profit.sort_values('Total_Profit', ascending=False)
            
            fig_category_profit = px.bar(category_profit, x='Category', y='Total_Profit',
                                        title='Profit by Product Category',
                                        color='Total_Profit',
                                        color_continuous_scale='RdYlGn')
            fig_category_profit.update_layout(xaxis_tickangle=-45)
            st.plotly_chart(fig_category_profit, use_container_width=True)
        
        with col2:
            # Profit margin by priority
            priority_profit = filtered_df.groupby('Priority').agg({
                'Profit_Margin_Pct': 'mean',
                'Order_ID': 'count'
            }).reset_index()
            priority_profit.columns = ['Priority', 'Avg_Margin_%', 'Orders']
            
            fig_priority = px.bar(priority_profit, x='Priority', y='Avg_Margin_%',
                                 title='Profit Margin % by Priority Level',
                                 color='Avg_Margin_%',
                                 color_continuous_scale='Greens')
            st.plotly_chart(fig_priority, use_container_width=True)
        
        # Cost efficiency metrics
        st.markdown("#### 🎯 Cost Efficiency Metrics")
        
        efficiency_data = {
            'Metric': [
                'Avg Cost per Order',
                'Avg Cost per KM',
                'Avg Fuel Cost per Order',
                'Avg Labor Cost per Order',
                'Avg Maintenance per Order'
            ],
            'Value': [
                filtered_df['Total_Cost'].mean(),
                filtered_df['Cost_Per_KM'].mean(),
                filtered_df['Fuel_Cost'].mean(),
                filtered_df['Labor_Cost'].mean(),
                filtered_df['Vehicle_Maintenance'].mean()
            ]
        }
        efficiency_df = pd.DataFrame(efficiency_data)
        
        fig_efficiency = px.bar(efficiency_df, x='Metric', y='Value',
                               title='Key Cost Efficiency Metrics',
                               color='Value',
                               color_continuous_scale='Blues')
        fig_efficiency.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig_efficiency, use_container_width=True)
        
        # Cost optimization recommendations
        st.markdown('<div class="insight-box">', unsafe_allow_html=True)
        st.markdown("### 💡 Cost Optimization Strategies")
        
        fuel_pct = cost_breakdown[cost_breakdown['Category']=='Fuel']['Percentage'].values[0]
        labor_pct = cost_breakdown[cost_breakdown['Category']=='Labor']['Percentage'].values[0]
        
        potential_savings = (
            filtered_df['Fuel_Cost'].sum() * 0.15 +  # 15% fuel savings through optimization
            filtered_df['Labor_Cost'].sum() * 0.10    # 10% labor savings through efficiency
        )
        
        st.write(f"""
        - **Fuel costs** represent {fuel_pct:.1f}% of total costs - optimize routes to save ~15%
        - **Labor costs** at {labor_pct:.1f}% - improve scheduling efficiency for 10% savings
        - **Potential annual savings**: ₹{potential_savings:,.0f} through route optimization alone
        - **Quick win**: Negotiate bulk fuel contracts with carriers for 5-8% discount
        - **Technology**: Implement AI-based route planning to reduce fuel and time costs
        """)
        st.markdown('</div>', unsafe_allow_html=True)

if __name__ == "__main__":
    main()        

        
import streamlit as st
import pandas as pd
import plotly.express as px

# -------------------------------------------------
# PAGE CONFIGURATION
# -------------------------------------------------
st.set_page_config(
    page_title="Hospitality Insights 360",
    page_icon="🏨",
    layout="wide"
)

# -------------------------------------------------
# CUSTOM STYLE
# -------------------------------------------------
st.markdown("""
<style>
    .stApp { background-color: #F5F7F6; }
    h1, h2, h3 { color: #12372A; }
    div[data-testid="stMetric"] {
        background: white;
        border: 1px solid #E2E8E4;
        padding: 16px;
        border-radius: 12px;
    }
</style>
""", unsafe_allow_html=True)

# -------------------------------------------------
# LOAD DATA
# -------------------------------------------------
st.title("🏨 H & M RESORT")
st.subheader("Hospitality Insights 360 | 2024")

@st.cache_data
def load_data(uploaded_file):
    data = pd.read_csv(uploaded_file)

    # Clean column values
    data.columns = data.columns.str.strip()
    for col in data.select_dtypes(include="object").columns:
        data[col] = data[col].astype("string").str.strip()

    # Convert data types
    data["arrival_date_year"] = pd.to_numeric(
        data["arrival_date_year"], errors="coerce"
    )
    data["adr"] = pd.to_numeric(data["adr"], errors="coerce").fillna(0)
    data["reservation_status_date"] = pd.to_datetime(
        data["reservation_status_date"], errors="coerce"
    )

    # Create useful analysis columns
    data["arrival_date"] = pd.to_datetime(
        data["arrival_date_year"].astype("Int64").astype(str)
        + "-"
        + data["arrival_date_month"].astype(str)
        + "-"
        + data["arrival_date_day_of_month"].astype(str),
        format="%Y-%B-%d",
        errors="coerce"
    )

    data["total_nights"] = (
        data["stays_in_weekend_nights"].fillna(0)
        + data["stays_in_week_nights"].fillna(0)
    )
    data["guests"] = (
        data["adults"].fillna(0)
        + data["children"].fillna(0)
        + data["babies"].fillna(0)
    )

    # Estimated room revenue: ADR multiplied by nights
    data["estimated_revenue"] = data["adr"] * data["total_nights"]

    data["booking_status"] = data["reservation_status"].replace({
        "Check-Out": "Completed",
        "Canceled": "Canceled",
        "No-Show": "No-Show"
    })

    data["meal_name"] = data["meal"].replace({
        "BB": "Bed & Breakfast",
        "FB": "Full Board",
        "HB": "Half Board",
        "SC": "Self Catering",
        "Undefined": "Undefined"
    })

    return data


uploaded_file = st.sidebar.file_uploader(
    "Upload hotel bookings CSV",
    type=["csv"]
)

if uploaded_file is not None:
    df = load_data(uploaded_file)
else:
    st.info("Upload your hotel_bookings_updated_2024.csv file in the left sidebar to open the dashboard.")
    st.stop()

# -------------------------------------------------
# SIDEBAR FILTERS
# -------------------------------------------------
st.sidebar.header("🔎 Dashboard Filters")

city_options = sorted(df["city"].dropna().unique().tolist())
month_order = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"
]
available_months = [m for m in month_order if m in df["arrival_date_month"].dropna().unique()]
segment_options = sorted(df["market_segment"].dropna().unique().tolist())
customer_options = sorted(df["customer_type"].dropna().unique().tolist())
status_options = sorted(df["booking_status"].dropna().unique().tolist())

selected_cities = st.sidebar.multiselect(
    "Select City", city_options, default=city_options
)
selected_months = st.sidebar.multiselect(
    "Select Arrival Month", available_months, default=available_months
)
selected_segments = st.sidebar.multiselect(
    "Market Segment", segment_options, default=segment_options
)
selected_customers = st.sidebar.multiselect(
    "Customer Type", customer_options, default=customer_options
)
selected_status = st.sidebar.multiselect(
    "Booking Status", status_options, default=status_options
)

filtered = df[
    df["city"].isin(selected_cities)
    & df["arrival_date_month"].isin(selected_months)
    & df["market_segment"].isin(selected_segments)
    & df["customer_type"].isin(selected_customers)
    & df["booking_status"].isin(selected_status)
].copy()

if filtered.empty:
    st.warning("No records match the selected filters. Please change your filters.")
    st.stop()

# -------------------------------------------------
# KPI CARDS
# -------------------------------------------------
total_bookings = len(filtered)
canceled_bookings = int((filtered["is_canceled"] == 1).sum())
completed_bookings = int((filtered["booking_status"] == "Completed").sum())
no_show_bookings = int((filtered["booking_status"] == "No-Show").sum())
cancellation_rate = (
    canceled_bookings / total_bookings * 100 if total_bookings else 0
)
estimated_revenue = filtered["estimated_revenue"].sum()
average_adr = filtered["adr"].mean()
total_guests = filtered["guests"].sum()

st.markdown("### 📌 Key Performance Indicators")
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total Bookings", f"{total_bookings:,.0f}")
k2.metric("Completed Bookings", f"{completed_bookings:,.0f}")
k3.metric("Canceled Bookings", f"{canceled_bookings:,.0f}")
k4.metric("Cancellation Rate", f"{cancellation_rate:.1f}%")
k5.metric("Estimated Revenue", f"{estimated_revenue:,.2f}")

k6, k7, k8 = st.columns(3)
k6.metric("Average ADR", f"{average_adr:,.2f}")
k7.metric("Total Guests", f"{total_guests:,.0f}")
k8.metric("No-Show Bookings", f"{no_show_bookings:,.0f}")

st.caption(
    "Estimated Revenue = ADR × Total Stay Nights. "
    "This is an estimate from the available columns, not an audited revenue figure."
)

# -------------------------------------------------
# MONTHLY BOOKING TREND
# -------------------------------------------------
st.markdown("---")
st.markdown("### 📅 Booking Analysis")

month_data = (
    filtered.groupby("arrival_date_month")
    .size()
    .reindex(month_order)
    .dropna()
    .reset_index(name="bookings")
    .rename(columns={"index": "month"})
)
month_data.columns = ["month", "bookings"]

fig_month = px.line(
    month_data,
    x="month",
    y="bookings",
    markers=True,
    title="Monthly Booking Trend",
    labels={"month": "Arrival Month", "bookings": "Number of Bookings"}
)
fig_month.update_layout(xaxis={"categoryorder": "array", "categoryarray": month_order})
st.plotly_chart(fig_month, use_container_width=True)

# -------------------------------------------------
# REVENUE ANALYSIS
# -------------------------------------------------
st.markdown("### 💰 Revenue Analysis")
r1, r2 = st.columns(2)

city_revenue = (
    filtered.groupby("city", as_index=False)["estimated_revenue"]
    .sum()
    .sort_values("estimated_revenue", ascending=False)
)
fig_city_revenue = px.bar(
    city_revenue,
    x="city",
    y="estimated_revenue",
    title="Estimated Revenue by City",
    labels={"city": "City", "estimated_revenue": "Estimated Revenue"}
)
fig_city_revenue.update_layout(xaxis_tickangle=-40)
r1.plotly_chart(fig_city_revenue, use_container_width=True)

monthly_revenue = (
    filtered.groupby("arrival_date_month")["estimated_revenue"]
    .sum()
    .reindex(month_order)
    .dropna()
    .reset_index()
)
monthly_revenue.columns = ["month", "estimated_revenue"]
fig_month_revenue = px.bar(
    monthly_revenue,
    x="month",
    y="estimated_revenue",
    title="Estimated Revenue by Month",
    labels={"month": "Month", "estimated_revenue": "Estimated Revenue"}
)
fig_month_revenue.update_layout(xaxis={"categoryorder": "array", "categoryarray": month_order})
r2.plotly_chart(fig_month_revenue, use_container_width=True)

# -------------------------------------------------
# CUSTOMER ANALYSIS
# -------------------------------------------------
st.markdown("---")
st.markdown("### 👥 Customer Analysis")
c1, c2 = st.columns(2)

segment_data = filtered["market_segment"].value_counts().reset_index()
segment_data.columns = ["market_segment", "bookings"]
fig_segment = px.pie(
    segment_data,
    names="market_segment",
    values="bookings",
    hole=0.45,
    title="Bookings by Market Segment"
)
c1.plotly_chart(fig_segment, use_container_width=True)

customer_data = filtered["customer_type"].value_counts().reset_index()
customer_data.columns = ["customer_type", "bookings"]
fig_customer = px.bar(
    customer_data,
    x="customer_type",
    y="bookings",
    title="Bookings by Customer Type",
    labels={"customer_type": "Customer Type", "bookings": "Bookings"}
)
c2.plotly_chart(fig_customer, use_container_width=True)

# -------------------------------------------------
# CANCELLATION ANALYSIS
# -------------------------------------------------
st.markdown("### ❌ Cancellation Analysis")
cancel_data = (
    filtered.groupby("city")
    .agg(
        total_bookings=("is_canceled", "size"),
        canceled_bookings=("is_canceled", "sum")
    )
    .reset_index()
)
cancel_data["cancellation_rate"] = (
    cancel_data["canceled_bookings"] / cancel_data["total_bookings"] * 100
)
cancel_data = cancel_data.sort_values("cancellation_rate", ascending=False)

fig_cancel = px.bar(
    cancel_data,
    x="city",
    y="cancellation_rate",
    title="Cancellation Rate by City",
    labels={"city": "City", "cancellation_rate": "Cancellation Rate (%)"}
)
fig_cancel.update_layout(xaxis_tickangle=-40)
st.plotly_chart(fig_cancel, use_container_width=True)

# -------------------------------------------------
# MEAL AND ROOM ANALYSIS
# -------------------------------------------------
st.markdown("---")
st.markdown("### 🍽️ Meal & Room Analysis")
m1, m2 = st.columns(2)

meal_data = filtered["meal_name"].value_counts().reset_index()
meal_data.columns = ["meal", "bookings"]
fig_meal = px.pie(
    meal_data,
    names="meal",
    values="bookings",
    hole=0.4,
    title="Bookings by Meal Preference"
)
m1.plotly_chart(fig_meal, use_container_width=True)

room_data = filtered["reserved_room_type"].value_counts().reset_index()
room_data.columns = ["room_type", "bookings"]
fig_room = px.bar(
    room_data,
    x="room_type",
    y="bookings",
    title="Bookings by Reserved Room Type",
    labels={"room_type": "Room Type", "bookings": "Bookings"}
)
m2.plotly_chart(fig_room, use_container_width=True)

# -------------------------------------------------
# BOOKING DETAILS TABLE
# -------------------------------------------------
st.markdown("---")
st.markdown("### 📋 Booking Details")

display_columns = [
    "city", "hotel", "arrival_date", "adults", "children", "babies",
    "meal_name", "market_segment", "customer_type", "reserved_room_type",
    "total_nights", "adr", "estimated_revenue", "booking_status"
]
display_columns = [col for col in display_columns if col in filtered.columns]

st.dataframe(
    filtered[display_columns].head(500),
    use_container_width=True,
    hide_index=True
)

csv_data = filtered.to_csv(index=False).encode("utf-8")
st.download_button(
    "⬇️ Download Filtered Data",
    data=csv_data,
    file_name="filtered_hotel_bookings.csv",
    mime="text/csv"
)

st.caption("Hospitality Insights 360 | Hotel Booking Dashboard | 2024")

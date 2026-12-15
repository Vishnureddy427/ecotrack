
import streamlit as st
import pandas as pd
import sqlite3
from datetime import date, timedelta

# ---------------- PAGE CONFIGURATION ----------------

st.set_page_config(
    page_title="ECO TRACK",
    page_icon="🌱",
    layout="wide"
)

DB_NAME = "eco_track.db"

# ---------------- ACTIVITY DATA ----------------
# CO2 factors are approximate estimates, not verified measurements.

ACTIVITIES = {
    "Cycling instead of car": {
        "unit": "km",
        "co2": 0.21,
        "water": 0,
        "energy": 0
    },
    "Walking instead of car": {
        "unit": "km",
        "co2": 0.21,
        "water": 0,
        "energy": 0
    },
    "Public transport instead of car": {
        "unit": "km",
        "co2": 0.15,
        "water": 0,
        "energy": 0
    },
    "Electricity saved": {
        "unit": "kWh",
        "co2": 0.70,
        "water": 0,
        "energy": 1
    },
    "Water saved": {
        "unit": "litres",
        "co2": 0.0003,
        "water": 1,
        "energy": 0
    },
    "Plastic avoided": {
        "unit": "kg",
        "co2": 2.0,
        "water": 0,
        "energy": 0
    },
    "Waste recycled": {
        "unit": "kg",
        "co2": 0.5,
        "water": 0,
        "energy": 0
    }
}


# ---------------- DATABASE ----------------

def get_connection():
    return sqlite3.connect(DB_NAME)


def create_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS activities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                activity_date TEXT NOT NULL,
                activity TEXT NOT NULL,
                amount REAL NOT NULL,
                unit TEXT NOT NULL,
                co2_saved REAL NOT NULL,
                water_saved REAL NOT NULL,
                energy_saved REAL NOT NULL,
                notes TEXT
            )
        """)


def get_data():
    with get_connection() as conn:
        return pd.read_sql_query(
            "SELECT * FROM activities ORDER BY activity_date DESC, id DESC",
            conn
        )


def save_activity(activity_date, activity, amount, notes):
    details = ACTIVITIES[activity]

    co2 = amount * details["co2"]
    water = amount * details["water"]
    energy = amount * details["energy"]

    with get_connection() as conn:
        conn.execute("""
            INSERT INTO activities (
                activity_date, activity, amount, unit,
                co2_saved, water_saved, energy_saved, notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            activity_date.isoformat(),
            activity,
            amount,
            details["unit"],
            co2,
            water,
            energy,
            notes
        ))


def delete_activity(activity_id):
    with get_connection() as conn:
        conn.execute(
            "DELETE FROM activities WHERE id = ?",
            (int(activity_id),)
        )


# ---------------- INITIALIZATION ----------------

create_database()

st.markdown("""
<style>
.main {
    background-color: #f5faf5;
}
h1 {
    color: #16834a;
}
h2, h3 {
    color: #24734b;
}
div[data-testid="stMetric"] {
    background-color: #e9f7ed;
    padding: 15px;
    border-radius: 12px;
}
</style>
""", unsafe_allow_html=True)


# ---------------- HEADER ----------------

st.title("🌱 ECO TRACK")
st.subheader("A Daily Sustainable Logger")

st.write(
    "Track your everyday eco-friendly activities, "
    "measure your environmental impact and build a greener future."
)

st.divider()

# ---------------- NAVIGATION ----------------

menu = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Add Activity",
        "Activity History",
        "Reports"
    ]
)

df = get_data()


# ---------------- DASHBOARD ----------------

if menu == "Dashboard":

    st.header("📊 Environmental Dashboard")

    if df.empty:
        st.info(
            "Welcome to ECO TRACK! Start recording your "
            "eco-friendly activities to see your progress."
        )

        st.write("### 🌍 Start your sustainability journey today!")

    else:
        total_co2 = df["co2_saved"].sum()
        total_water = df["water_saved"].sum()
        total_energy = df["energy_saved"].sum()
        total_activities = len(df)

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "🌍 CO₂ Saved",
            f"{total_co2:.2f} kg"
        )

        col2.metric(
            "💧 Water Saved",
            f"{total_water:.1f} L"
        )

        col3.metric(
            "⚡ Electricity Saved",
            f"{total_energy:.2f} kWh"
        )

        col4.metric(
            "🌱 Activities",
            total_activities
        )

        st.divider()

        st.subheader("📈 Your Activity Progress")

        chart_data = df.groupby(
            "activity"
        )["co2_saved"].sum().sort_values(ascending=False)

        if not chart_data.empty:
            st.bar_chart(chart_data)

        st.subheader("🗓️ Recent Activities")

        st.dataframe(
            df[[
                "activity_date",
                "activity",
                "amount",
                "unit",
                "co2_saved"
            ]].head(10),
            use_container_width=True,
            hide_index=True
        )


# ---------------- ADD ACTIVITY ----------------

elif menu == "Add Activity":

    st.header("➕ Record Your Daily Activity")

    with st.form("activity_form"):

        activity_date = st.date_input(
            "Activity Date",
            value=date.today(),
            max_value=date.today()
        )

        activity = st.selectbox(
            "Select Eco-Friendly Activity",
            list(ACTIVITIES.keys())
        )

        unit = ACTIVITIES[activity]["unit"]

        amount = st.number_input(
            f"Enter Amount ({unit})",
            min_value=0.01,
            max_value=100000.0,
            value=1.0,
            step=1.0
        )

        notes = st.text_area(
            "Description / Notes",
            placeholder="Describe what you did today..."
        )

        submitted = st.form_submit_button(
            "🌱 Save Activity",
            use_container_width=True
        )

        if submitted:
            save_activity(
                activity_date,
                activity,
                amount,
                notes
            )

            st.success("Activity saved successfully!")

            details = ACTIVITIES[activity]

            st.write(
                f"Estimated CO₂ savings: "
                f"{amount * details['co2']:.3f} kg"
            )

            st.rerun()


# ---------------- ACTIVITY HISTORY ----------------

elif menu == "Activity History":

    st.header("📚 Activity History")

    if df.empty:
        st.info("No activities recorded yet.")

    else:
        search = st.text_input(
            "🔍 Search activities",
            placeholder="Enter activity name..."
        )

        filtered = df.copy()

        if search:
            filtered = filtered[
                filtered["activity"].str.contains(
                    search,
                    case=False,
                    na=False
                )
            ]

        st.dataframe(
            filtered,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        st.subheader("🗑️ Delete an Activity")

        activity_ids = filtered["id"].tolist()

        if activity_ids:
            selected_id = st.selectbox(
                "Select Activity ID",
                activity_ids
            )

            if st.button("Delete Selected Activity"):
                delete_activity(selected_id)
                st.success("Activity deleted successfully!")
                st.rerun()


# ---------------- REPORTS ----------------

elif menu == "Reports":

    st.header("📈 Sustainability Reports")

    if df.empty:
        st.info("Add activities to generate your reports.")

    else:
        df["activity_date"] = pd.to_datetime(
            df["activity_date"]
        )

        col1, col2 = st.columns(2)

        with col1:
            start_date = st.date_input(
                "From Date",
                value=date.today() - timedelta(days=30)
            )

        with col2:
            end_date = st.date_input(
                "To Date",
                value=date.today()
            )

        if start_date > end_date:
            st.error("Start date cannot be after end date.")

        else:
            report = df[
                (df["activity_date"].dt.date >= start_date)
                & (df["activity_date"].dt.date <= end_date)
            ].copy()

            if report.empty:
                st.warning("No activities found for this date range.")

            else:
                st.subheader("Period Summary")

                st.metric(
                    "Total CO₂ Savings",
                    f"{report['co2_saved'].sum():.2f} kg"
                )

                st.metric(
                    "Total Water Saved",
                    f"{report['water_saved'].sum():.2f} litres"
                )

                st.metric(
                    "Total Electricity Saved",
                    f"{report['energy_saved'].sum():.2f} kWh"
                )

                st.subheader("Daily CO₂ Savings")

                daily = report.groupby(
                    report["activity_date"].dt.date
                )["co2_saved"].sum()

                st.line_chart(daily)

                st.subheader("Activity Breakdown")

                breakdown = report.groupby(
                    "activity"
                )["amount"].sum()

                st.bar_chart(breakdown)

                csv_data = report.to_csv(
                    index=False
                ).encode("utf-8")

                st.download_button(
                    label="⬇️ Download Report (CSV)",
                    data=csv_data,
                    file_name="eco_track_report.csv",
                    mime="text/csv"
                )


# ---------------- FOOTER ----------------

st.divider()

st.markdown(
    "<center>🌱 ECO TRACK | Small Actions, Greener Future 🌍</center>",
    unsafe_allow_html=True
)

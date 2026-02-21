import streamlit as st
import pandas as pd
import folium
from geopy.distance import geodesic
from streamlit_folium import st_folium
from streamlit_autorefresh import st_autorefresh
from streamlit_js_eval import streamlit_js_eval


# -------------------------------
# PAGE CONFIG
# -------------------------------

st.set_page_config(layout="wide")
st.title("📍 Ola Vehicle Real GPS Tracker")


# -------------------------------
# AUTO REFRESH
# -------------------------------

st_autorefresh(interval=30000)


# -------------------------------
# GET REAL GPS FROM MOBILE
# -------------------------------

loc = streamlit_js_eval(
    js_expressions="""
    new Promise((resolve) => {
        navigator.geolocation.getCurrentPosition(
            (position) => {
                resolve({
                    latitude: position.coords.latitude,
                    longitude: position.coords.longitude
                });
            },
            (error) => {
                resolve(null);
            }
        );
    });
    """,
    key="GPS"
)


if not loc:

    st.warning("📱 Please allow location access")
    st.stop()


user_lat = loc.get("latitude")
user_lon = loc.get("longitude")


if user_lat is None or user_lon is None:

    st.warning("📱 Waiting for GPS...")
    st.stop()


st.success(f"📍 Your Location: {user_lat:.6f}, {user_lon:.6f}")


# -------------------------------
# UPLOAD EXCEL
# -------------------------------

file = st.file_uploader(
    "📂 Upload Vehicle Excel File",
    type=["xlsx"]
)


if file:

    df = pd.read_excel(file)

    # Split location column
    df[['lat', 'lon']] = (
        df['Location']
        .astype(str)
        .str.strip()
        .str.split(',', expand=True)
    )

    df['lat'] = pd.to_numeric(df['lat'], errors='coerce')
    df['lon'] = pd.to_numeric(df['lon'], errors='coerce')

    df = df.dropna(subset=['lat', 'lon'])

    # -------------------------------
    # DISTANCE CALCULATION
    # -------------------------------

    df['Distance (km)'] = df.apply(
        lambda row: geodesic(
            (user_lat, user_lon),
            (row['lat'], row['lon'])
        ).km,
        axis=1
    )

    df = df.sort_values("Distance (km)")

    # -------------------------------
    # SHOW VEHICLE TABLE
    # -------------------------------

    st.subheader("🚗 Nearest Vehicles")

    st.dataframe(
        df[
            [
                'vehicleId',
                'Distance (km)',
                'Battery Charge %'
            ]
        ],
        use_container_width=True
    )

    # -------------------------------
    # VIN SEARCH
    # -------------------------------

    st.subheader("🔎 Search VIN")

    vin = st.text_input("Enter VIN")

    if vin:

        result = df[
            df['vehicleId']
            .astype(str)
            .str.contains(vin)
        ]

        st.dataframe(result)

    # -------------------------------
    # MAP DISPLAY
    # -------------------------------

    st.subheader("🗺 Vehicle Map")

    m = folium.Map(
        location=[user_lat, user_lon],
        zoom_start=14
    )

    # User marker

    folium.Marker(
        [user_lat, user_lon],
        popup="You",
        icon=folium.Icon(color="blue")
    ).add_to(m)

    # Vehicle markers

    for _, row in df.iterrows():

        folium.Marker(
            [row['lat'], row['lon']],
            popup=(
                f"VIN: {row['vehicleId']}<br>"
                f"Distance: {row['Distance (km)']:.2f} km<br>"
                f"Battery: {row['Battery Charge %']}%"
            ),
            icon=folium.Icon(color="green")
        ).add_to(m)

    st_folium(
        m,
        width=1200,
        height=600
    )

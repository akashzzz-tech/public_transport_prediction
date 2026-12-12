from datetime import date
import os

import requests
import streamlit as st


API_URL = os.getenv("TRANSPORT_API_URL", "http://127.0.0.1:8000").rstrip("/")

st.title("Transport delay predictor")
st.write("Enter the trip, schedule, weather, and event details to estimate arrival delay.")


@st.cache_data(ttl=300)
def get_options(api_url):
    response = requests.get(f"{api_url}/options", timeout=5)
    response.raise_for_status()
    return response.json()


try:
    options = get_options(API_URL)
except requests.RequestException as error:
    st.error(
        f"Could not connect to the prediction API at {API_URL}. "
        "Start the API with `uvicorn app:app --reload` and refresh this page."
    )
    st.caption(str(error))
    st.stop()

with st.form("prediction_inputs"):
    st.subheader("Trip")
    service_date = st.date_input("Service date", value=date(2023, 1, 1))
    time = st.selectbox("Trip time", options["time"])
    transport_type = st.selectbox("Transport type", options["transport_type"])
    route_id = st.selectbox("Route", options["route_id"])
    origin_station = st.selectbox("Origin station", options["origin_station"])
    destination_station = st.selectbox(
        "Destination station", options["destination_station"]
    )

    st.subheader("Schedule and conditions")
    scheduled_departure = st.selectbox(
        "Scheduled departure", options["scheduled_departure"]
    )
    scheduled_arrival = st.selectbox(
        "Scheduled arrival", options["scheduled_arrival"]
    )
    actual_departure_delay_min = st.number_input(
        "Departure delay (minutes)", min_value=-2, max_value=19, value=0
    )
    weather_condition = st.selectbox(
        "Weather condition", options["weather_condition"]
    )
    temperature_C = st.number_input(
        "Temperature (°C)", min_value=-5.0, max_value=35.0, value=15.0
    )
    humidity_percent = st.number_input(
        "Humidity (%)", min_value=30, max_value=99, value=65
    )
    wind_speed_kmh = st.number_input(
        "Wind speed (km/h)", min_value=0, max_value=59, value=29
    )
    precipitation_mm = st.number_input(
        "Precipitation (mm)", min_value=0.0, max_value=20.0, value=0.0
    )

    st.subheader("Events and operations")
    event_type = st.selectbox("Event type", options["event_type"])
    event_attendance_est = st.number_input(
        "Estimated event attendance", min_value=0, max_value=50000, value=0
    )
    traffic_congestion_index = st.number_input(
        "Traffic congestion index", min_value=0, max_value=99, value=50
    )
    season = st.selectbox("Season", options["season"])
    holiday = st.checkbox("Holiday")
    peak_hour = st.checkbox("Peak hour")
    delayed = st.checkbox("Trip is already marked as delayed")
    submitted = st.form_submit_button("Predict delay", type="primary")

if submitted:
    payload = {
        "service_date": service_date.isoformat(),
        "time": time,
        "transport_type": transport_type,
        "route_id": route_id,
        "origin_station": origin_station,
        "destination_station": destination_station,
        "scheduled_departure": scheduled_departure,
        "scheduled_arrival": scheduled_arrival,
        "actual_departure_delay_min": actual_departure_delay_min,
        "weather_condition": weather_condition,
        "temperature_C": temperature_C,
        "humidity_percent": humidity_percent,
        "wind_speed_kmh": wind_speed_kmh,
        "precipitation_mm": precipitation_mm,
        "event_type": event_type,
        "event_attendance_est": event_attendance_est,
        "traffic_congestion_index": traffic_congestion_index,
        "holiday": holiday,
        "peak_hour": peak_hour,
        "season": season,
        "delayed": delayed,
    }

    try:
        response = requests.post(
            f"{API_URL}/predict", json=payload, timeout=15
        )
        response.raise_for_status()
        result = response.json()
    except requests.RequestException as error:
        st.error(f"Prediction request failed: {error}")
    else:
        st.success(f"Predicted arrival delay: {result['predicted_delay']:.2f} minutes")

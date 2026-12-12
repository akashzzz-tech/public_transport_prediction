from datetime import date, datetime
from pathlib import Path
import pickle

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import pandas as pd
from sklearn.preprocessing import LabelEncoder


BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "model.pkl"
DATA_PATH = BASE_DIR / "public_transport_delays.csv"
CATEGORICAL_FEATURES = (
    "time",
    "transport_type",
    "route_id",
    "origin_station",
    "destination_station",
    "scheduled_departure",
    "scheduled_arrival",
    "weather_condition",
    "event_type",
    "season",
)

with MODEL_PATH.open("rb") as model_file:
    model = pickle.load(model_file)

dataset = pd.read_csv(DATA_PATH)
dataset["event_type"] = dataset["event_type"].fillna("No Event")
encoders = {}
for feature in CATEGORICAL_FEATURES:
    encoder = LabelEncoder()
    encoders[feature] = encoder.fit(dataset[feature].astype(str))

model_features = list(model.feature_names_in_)
app = FastAPI()


class DelayInput(BaseModel):
    service_date: date
    time: str
    transport_type: str
    route_id: str
    origin_station: str
    destination_station: str
    scheduled_departure: str
    scheduled_arrival: str
    actual_departure_delay_min: int
    weather_condition: str
    temperature_C: float
    humidity_percent: int
    wind_speed_kmh: int
    precipitation_mm: float
    event_type: str
    event_attendance_est: int
    traffic_congestion_index: int
    holiday: bool
    peak_hour: bool
    season: str
    delayed: bool


@app.get("/")
def home():
    return {"message": "Transport Delay Prediction API", "status": "ready"}


@app.get("/options")
def get_options():
    return {
        feature: encoders[feature].classes_.tolist()
        for feature in CATEGORICAL_FEATURES
    }


@app.post("/predict")
def predict(data: DelayInput):
    values = data.model_dump()
    service_date = values.pop("service_date")
    values["month"] = service_date.month
    values["day"] = service_date.day
    values["year"] = service_date.year
    values["weekday"] = service_date.weekday()
    try:
        values["hour"] = datetime.strptime(values["time"], "%H:%M:%S").hour
        for feature, encoder in encoders.items():
            values[feature] = int(encoder.transform([values[feature]])[0])
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    values["holiday"] = int(values["holiday"])
    values["peak_hour"] = int(values["peak_hour"])
    values["delayed"] = int(values["delayed"])
    features = pd.DataFrame(
        [{feature: values[feature] for feature in model_features}],
        columns=model_features,
    )
    prediction = model.predict(features)
    return {"predicted_delay": float(prediction[0])}

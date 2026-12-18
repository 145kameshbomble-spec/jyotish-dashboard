from fastapi.testclient import TestClient

from backend.api.main import app

client = TestClient(app)


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["schema_version"] == "1.0"


def test_plain_health_endpoint_for_render_healthcheck():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_places_endpoint():
    response = client.get("/api/places?q=Delhi&limit=3")
    assert response.status_code == 200
    assert "places" in response.json()


def test_chart_endpoint():
    response = client.post("/api/chart", json={
        "name": "Test Birth",
        "date_of_birth": "2000-02-29",
        "time_of_birth": "06:45",
        "time_uncertain_minutes": 15,
        "latitude": 13.0827,
        "longitude": 80.2707,
        "timezone": "Asia/Kolkata",
    })
    assert response.status_code == 200
    data = response.json()
    assert data["schema_version"] == "1.0"
    assert "D9" in data["divisional_charts"]
    assert "D60" in data["divisional_charts"]
    assert data["panchang"]["sunrise_utc"]

    assert len(data["yogas"]) > 0
    assert len(data["doshas"]) > 0
    assert set(data["readings"].keys()) == {"planet_in_house", "lord_in_house", "lagna_sign", "moon_nakshatra"}
    assert set(data["life_areas"].keys()) == {
        "career", "wealth", "marriage", "health", "children", "education", "family", "spirituality",
    }
    assert "planets" in data["remedies"] and "doshas" in data["remedies"]


BIRTH_FIELDS = {
    "name": "Test Birth", "date_of_birth": "2000-02-29", "time_of_birth": "06:45",
    "time_uncertain_minutes": 15, "latitude": 13.0827, "longitude": 80.2707, "timezone": "Asia/Kolkata",
}


def test_forecast_monthly_endpoint():
    response = client.post("/api/forecast/monthly", json={**BIRTH_FIELDS, "start": "2027-01-01", "months": 12})
    assert response.status_code == 200
    data = response.json()
    assert len(data["months"]) == 12
    assert set(data["areas"].keys()) == {
        "career", "wealth", "marriage", "health", "children", "education", "family", "spirituality",
    }
    assert len(data["areas"]["career"]) == 12


def test_forecast_daily_endpoint():
    response = client.post("/api/forecast/daily", json={**BIRTH_FIELDS, "target_date": "2027-03-15"})
    assert response.status_code == 200
    data = response.json()
    assert data["date"] == "2027-03-15"
    assert "tara_bala" in data and "chandra_bala" in data
    assert "rahu_kaal" in data["day_quality_periods"]


def test_forecast_sade_sati_endpoint():
    response = client.post("/api/forecast/sade-sati", json={**BIRTH_FIELDS, "reference_date": "2027-01-01", "horizon_years": 40})
    assert response.status_code == 200
    data = response.json()
    assert "sade_sati_periods" in data and "dhaiya_periods" in data
    assert "current_sade_sati_phase" in data

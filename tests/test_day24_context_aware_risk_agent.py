import pytest

from backend.agents.context_aware_risk_agent import (
    ContextAwareRiskAssessmentAgent,
    ContextRiskConfig,
)


@pytest.fixture
def agent():
    return ContextAwareRiskAssessmentAgent()


@pytest.fixture
def normal_reading():
    return {
        "asset_id": "TR-01",
        "batch_id": "B001",
        "temperature": 5.0,
        "excursion_duration_min": 0,
        "cumulative_exposure_c_min": 0,
        "temperature_rate": 0,
        "anomaly_probability": 0,
        "cooling_on": True,
        "door_open": False,
    }


@pytest.fixture
def normal_weather():
    return {
        "temperature_2m": 25,
        "relative_humidity_2m": 60,
        "precipitation": 0,
        "time": "2026-12-29T14:00",
        "source_type": "forecast",
    }


@pytest.fixture
def normal_route():
    return {
        "distance_km": 10,
        "travel_minutes": 20,
        "source": "OSRM",
    }


def test_normal_context_is_low(
    agent, normal_reading, normal_weather, normal_route
):
    result = agent.assess(
        normal_reading, normal_weather, normal_route
    )

    assert result["sensor_assessment"]["risk_level"] == "LOW"
    assert result["context_assessment"]["context_score"] == 0
    assert result["context_assessment"]["context_level"] == "LOW"


def test_extreme_context_is_high(
    agent, normal_reading, normal_route
):
    weather = {
        "temperature_2m": 36,
        "relative_humidity_2m": 82,
        "precipitation": 3,
    }

    route = {
        **normal_route,
        "travel_minutes": 65,
    }

    result = agent.assess(
        normal_reading, weather, route
    )

    assert result["context_assessment"]["context_score"] == 50
    assert result["context_assessment"]["context_level"] == "HIGH"


def test_sensor_and_context_assessments_are_separate(
    agent, normal_reading, normal_weather, normal_route
):
    reading = {
        **normal_reading,
        "temperature": 9.0,
    }

    result = agent.assess(
        reading, normal_weather, normal_route
    )

    assert (
        result["sensor_assessment"]["risk_level"] == "MEDIUM"
    )
    assert (
        result["context_assessment"]["context_level"] == "LOW"
    )


def test_missing_weather_values_are_allowed(
    agent, normal_reading, normal_route
):
    result = agent.assess(
        normal_reading, {}, normal_route
    )

    assert result["weather_context"]["ambient_temperature_c"] is None
    assert result["context_assessment"]["context_score"] == 0


def test_negative_precipitation_is_rejected(
    agent, normal_reading, normal_route
):
    with pytest.raises(ValueError):
        agent.assess(
            normal_reading,
            {"precipitation": -1},
            normal_route,
        )


def test_invalid_humidity_is_rejected(
    agent, normal_reading, normal_weather, normal_route
):
    weather = {
        **normal_weather,
        "relative_humidity_2m": 110,
    }

    with pytest.raises(ValueError):
        agent.assess(normal_reading, weather, normal_route)


def test_negative_route_duration_is_rejected(
    agent, normal_reading, normal_weather
):
    with pytest.raises(ValueError):
        agent.assess(
            normal_reading,
            normal_weather,
            {"travel_minutes": -5},
        )


def test_invalid_config_is_rejected():
    with pytest.raises(ValueError):
        ContextAwareRiskAssessmentAgent(
            ContextRiskConfig(
                hot_weather_c=35,
                very_hot_weather_c=30,
            )
        )


def test_context_score_is_capped(
    agent, normal_reading
):
    weather = {
        "temperature_2m": 40,
        "relative_humidity_2m": 95,
        "precipitation": 10,
    }

    route = {
        "distance_km": 100,
        "travel_minutes": 120,
    }

    result = agent.assess(
        normal_reading, weather, route
    )

    assert result["context_assessment"]["context_score"] == 50

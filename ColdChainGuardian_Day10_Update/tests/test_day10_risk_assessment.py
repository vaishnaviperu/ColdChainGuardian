import pytest

from backend.agents.risk_assessment_agent import RiskAssessmentAgent, RiskConfig


def test_normal_reading_is_low_risk():
    result = RiskAssessmentAgent().assess({
        "temperature": 5.0, "cooling_on": True,
        "door_open": False, "anomaly_probability": 0.1,
    })
    assert result.risk_level == "LOW"
    assert result.risk_score == 0


def test_temperature_excursion_increases_risk():
    result = RiskAssessmentAgent().assess({
        "temperature": 9.0, "excursion_duration_min": 8,
    })
    assert result.risk_score >= 41
    assert result.risk_level == "HIGH"
    assert "TEMPERATURE_OUT_OF_CONFIGURED_RANGE" in result.reason_codes


def test_multiple_fault_signals_can_reach_critical():
    result = RiskAssessmentAgent().assess({
        "temperature": 11.0,
        "excursion_duration_min": 35,
        "cumulative_exposure_c_min": 100,
        "temperature_rate": 0.4,
        "cooling_on": False,
        "door_open": True,
        "anomaly_probability": 0.95,
    })
    assert result.risk_level == "CRITICAL"
    assert result.risk_score == 100
    assert result.recommended_action.startswith("ISOLATE_AND_ESCALATE")


def test_custom_temperature_band_is_respected():
    agent = RiskAssessmentAgent(RiskConfig(min_temperature_c=0, max_temperature_c=5))
    result = agent.assess({"temperature": 4.0})
    assert result.risk_level == "LOW"


def test_negative_exposure_is_rejected():
    with pytest.raises(ValueError, match="cannot be negative"):
        RiskAssessmentAgent().assess({"cumulative_exposure_c_min": -1})


def test_probability_outside_unit_interval_is_rejected():
    with pytest.raises(ValueError, match="between 0 and 1"):
        RiskAssessmentAgent().assess({"anomaly_probability": 1.2})


def test_invalid_numeric_value_is_rejected():
    with pytest.raises(ValueError, match="must be numeric"):
        RiskAssessmentAgent().assess({"temperature": "warm"})

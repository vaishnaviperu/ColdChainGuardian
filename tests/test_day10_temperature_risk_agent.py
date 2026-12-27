import pytest

from backend.agents.temperature_risk_agent import (
    RiskLevel,
    TemperatureProfile,
    TemperatureRiskAssessmentAgent,
    assess_batch_risk,
)


def test_normal_readings_are_low_risk():
    agent = TemperatureRiskAssessmentAgent()
    result = agent.assess(
        "BATCH-001",
        [{"temperature_c": 5.0}, {"temperature_c": 5.2}, {"temperature_c": 4.9}],
    )
    assert result.risk_level == RiskLevel.LOW.value
    assert result.decision == "CONTINUE_MONITORING"
    assert result.cumulative_exposure_c_min == 0


def test_out_of_range_reading_increases_risk():
    agent = TemperatureRiskAssessmentAgent()
    result = agent.assess(
        "BATCH-002",
        [{"temperature_c": 10.0, "dt_min": 2}],
    )
    assert result.current_out_of_range is True
    assert result.risk_level == RiskLevel.MODERATE.value
    assert result.cumulative_exposure_c_min == 4.0


def test_sustained_exposure_triggers_authorised_review():
    agent = TemperatureRiskAssessmentAgent()
    result = agent.assess(
        "BATCH-003",
        [{"temperature_c": 12.0, "dt_min": 10}],
    )
    assert result.risk_level == RiskLevel.HIGH.value
    assert result.decision == "HOLD_FOR_AUTHORISED_REVIEW"
    assert any("segregate" in action.lower() for action in result.recommended_actions)


def test_critical_exposure_triggers_critical_risk():
    agent = TemperatureRiskAssessmentAgent()
    result = agent.assess(
        "BATCH-004",
        [{"temperature_c": 14.0, "dt_min": 30}],
    )
    assert result.risk_level == RiskLevel.CRITICAL.value


def test_ml_probability_is_validated_and_used_as_supporting_signal():
    agent = TemperatureRiskAssessmentAgent()
    result = agent.assess(
        "BATCH-005",
        [{"temperature_c": 5.0}],
        anomaly_probability=0.9,
    )
    assert result.risk_level == RiskLevel.MODERATE.value
    with pytest.raises(ValueError, match="between 0 and 1"):
        agent.assess("BATCH-005", [{"temperature_c": 5.0}], anomaly_probability=1.5)


def test_custom_profile_is_respected():
    profile = TemperatureProfile(
        min_temp_c=0,
        max_temp_c=5,
        moderate_exposure_c_min=2,
        high_exposure_c_min=5,
        critical_exposure_c_min=10,
        moderate_duration_min=1,
        high_duration_min=3,
        critical_duration_min=5,
    )
    result = TemperatureRiskAssessmentAgent(profile).assess(
        "BATCH-006", [{"temperature_c": 7, "dt_min": 2}]
    )
    assert result.current_out_of_range is True
    assert result.cumulative_exposure_c_min == 4


def test_empty_input_requires_exposure_history():
    agent = TemperatureRiskAssessmentAgent()
    with pytest.raises(ValueError, match="At least one reading"):
        agent.assess("BATCH-007", [])


def test_negative_exposure_is_rejected():
    agent = TemperatureRiskAssessmentAgent()
    with pytest.raises(ValueError, match="cannot be negative"):
        agent.assess("BATCH-008", [], additional_exposure_c_min=-1)


def test_convenience_function_returns_dict():
    result = assess_batch_risk("BATCH-009", [{"temperature_c": 5.0}])
    assert isinstance(result, dict)
    assert result["batch_id"] == "BATCH-009"
    assert "recommended_actions" in result

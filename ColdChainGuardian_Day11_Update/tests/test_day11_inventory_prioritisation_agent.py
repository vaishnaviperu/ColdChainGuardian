import pytest
from backend.agents.inventory_prioritisation_agent import InventoryPrioritisationAgent, prioritise_batches

def test_critical_batch_ranked_first():
    result = InventoryPrioritisationAgent().prioritise([
        {"batch_id":"LOW","risk_level":"LOW"},
        {"batch_id":"CRIT","risk_level":"CRITICAL"},
    ])
    assert result[0].batch_id == "CRIT" and result[0].priority_rank == 1

def test_approaching_delivery_increases_priority():
    agent = InventoryPrioritisationAgent(delivery_horizon_min=100)
    a = agent.assess_batch({"batch_id":"A","risk_score":20,"delivery_deadline_min":5})
    b = agent.assess_batch({"batch_id":"B","risk_score":20,"delivery_deadline_min":90})
    assert a.priority_score > b.priority_score

def test_short_expiry_increases_priority():
    agent = InventoryPrioritisationAgent(expiry_horizon_min=100)
    a = agent.assess_batch({"batch_id":"A","risk_score":20,"expiry_remaining_min":5})
    b = agent.assess_batch({"batch_id":"B","risk_score":20,"expiry_remaining_min":90})
    assert a.priority_score > b.priority_score

def test_stock_shortfall_has_reason():
    a = InventoryPrioritisationAgent().assess_batch(
        {"batch_id":"A","risk_score":40,"available_quantity":5,"required_quantity":10})
    assert a.availability_score == 50
    assert any("shortfall" in x for x in a.reasons)

def test_overdue_delivery_is_maximally_urgent():
    a = InventoryPrioritisationAgent(delivery_horizon_min=100).assess_batch(
        {"batch_id":"A","risk_score":10,"delivery_deadline_min":-1})
    assert a.delivery_urgency_score == 100

def test_missing_batch_id_rejected():
    with pytest.raises(ValueError, match="non-empty"):
        InventoryPrioritisationAgent().assess_batch({"risk_score":20})

def test_invalid_risk_score_rejected():
    with pytest.raises(ValueError, match="between 0 and 100"):
        InventoryPrioritisationAgent().assess_batch({"batch_id":"A","risk_score":101})

def test_negative_expiry_rejected():
    with pytest.raises(ValueError, match="expiry remaining cannot be negative"):
        InventoryPrioritisationAgent().assess_batch(
            {"batch_id":"A","risk_score":10,"expiry_remaining_min":-2})

def test_convenience_function_returns_ranked_dicts():
    result = prioritise_batches([{"batch_id":"A","risk_level":"HIGH"},
                                 {"batch_id":"B","risk_level":"LOW"}])
    assert result[0]["batch_id"] == "A" and result[0]["priority_rank"] == 1

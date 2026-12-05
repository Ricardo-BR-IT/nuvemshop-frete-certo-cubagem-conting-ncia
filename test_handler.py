import pytest
from handler import execute_action, handle_webhook

@pytest.fixture
def tenant_ctx():
    return {"tenant_id": "tenant_123"}

def test_sync_sku_dimensions_invariants(tenant_ctx):
    """Test 1: Verify sync_sku_dimensions returns expected structure."""
    payload = {
        "sku_id": "SKU-9982-B",
        "actual_weight_kg": 2.5,
        "package_dimensions_cm": {"l": 30, "w": 20, "h": 15},
        "max_freight_margin_threshold": 0.15,
        "fallback_carrier_id": "jadlog_standard",
        "enable_volumetric_override": True
    }
    result = execute_action("sync_sku_dimensions", payload, tenant_ctx)
    assert result["status"] == "synced"
    assert result["sku"] == "SKU-9982-B"
    assert "timestamp" in result

def test_volumetric_weight_calculations(tenant_ctx):
    """Test 2: Verify volumetric weight logic with standard and edge cases."""
    # Standard case: 30x20x15 / 6000 = 1.5
    payload_std = {"package_dimensions_cm": {"l": 30, "w": 20, "h": 15}}
    res_std = execute_action("calculate_volumetric_weight", payload_std, tenant_ctx)
    assert res_std["volumetric_weight_kg"] == 1.5

    # Edge case: Zero dimensions
    payload_zero = {"package_dimensions_cm": {"l": 0, "w": 0, "h": 0}}
    res_zero = execute_action("calculate_volumetric_weight", payload_zero, tenant_ctx)
    assert res_zero["volumetric_weight_kg"] == 0.0

    # Edge case: Large dimensions
    payload_large = {"package_dimensions_cm": {"l": 100, "w": 100, "h": 100}}
    res_large = execute_action("calculate_volumetric_weight", payload_large, tenant_ctx)
    assert res_large["volumetric_weight_kg"] == 166.667

def test_shipping_contingency_rules(tenant_ctx):
    """Test 3: Verify contingency logic for margin thresholds."""
    # Case: Margin 25/100 = 0.25 (> 0.15 threshold)
    payload = {
        "order_total": 100,
        "freight_cost": 25,
        "max_freight_margin_threshold": 0.15,
        "primary_carrier": "correios",
        "fallback_carrier_id": "jadlog"
    }
    result = execute_action("apply_shipping_contingency_rule", payload, tenant_ctx)
    assert result["contingency_applied"] is True
    assert result["fallback_carrier"] == "jadlog"
    assert result["margin_impact"] == 0.25

    # Case: Margin 10/100 = 0.10 (< 0.15 threshold)
    payload_safe = {"order_total": 100, "freight_cost": 10}
    res_safe = execute_action("apply_shipping_contingency_rule", payload_safe, tenant_ctx)
    assert res_safe["contingency_applied"] is False
    assert res_safe["fallback_carrier"] is None

def test_handle_webhook_integration(tenant_ctx):
    """Test 4: Verify handle_webhook processes events correctly."""
    # Order created event
    payload = {"total": 200, "shipping_cost": 50}
    result = handle_webhook("order.created", payload, tenant_ctx)
    assert result["handled"] is True
    assert result["event_type"] == "order.created"
    assert result["data"]["contingency_applied"] is True

    # Payment failed event
    result_fail = handle_webhook("invoice.payment_failed", {}, tenant_ctx)
    assert result_fail["handled"] is True
    assert result_fail["data"]["action"] == "hold_shipping"

    # Unknown event
    result_unknown = handle_webhook("unknown.event", {}, tenant_ctx)
    assert result_unknown["handled"] is False

def test_invalid_action_resilience(tenant_ctx):
    """Test 5: Ensure invalid actions raise ValueError."""
    with pytest.raises(ValueError, match="Unknown action"):
        execute_action("invalid_action", {}, tenant_ctx)
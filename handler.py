import json
import hashlib
import hmac
import re
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime
from typing import Dict, Any, Optional

# Constants for Logistics Logic
VOLUMETRIC_DIVISOR = 6000  # Standard IATA/Correios factor
MARGIN_THRESHOLD = Decimal("0.15")

def validate_cnpj(cnpj: str) -> bool:
    """Validates CNPJ using Modulo-11 algorithm."""
    cnpj = re.sub(r'\D', '', cnpj)
    if len(cnpj) != 14: return False
    def calc_digit(s):
        weights = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2] if len(s) == 12 else [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        sum_val = sum(int(s[i]) * weights[i] for i in range(len(s)))
        res = sum_val % 11
        return 0 if res < 2 else 11 - res
    return cnpj[-2:] == f"{calc_digit(cnpj[:12])}{calc_digit(cnpj[:13])}"

def calculate_volumetric_weight(l: float, w: float, h: float) -> Decimal:
    """Calculates volumetric weight in kg."""
    return (Decimal(str(l)) * Decimal(str(w)) * Decimal(str(h))) / Decimal(str(VOLUMETRIC_DIVISOR))

def execute_action(action: str, payload: dict, tenant_ctx: dict) -> dict:
    """Core domain logic for Frete-Certo operations."""
    if action == "sync_sku_dimensions":
        return {"status": "synced", "sku": payload.get("sku_id"), "timestamp": datetime.utcnow().isoformat()}

    if action == "calculate_volumetric_weight":
        dims = payload.get("package_dimensions_cm", {})
        weight = calculate_volumetric_weight(dims.get('l', 0), dims.get('w', 0), dims.get('h', 0))
        return {"volumetric_weight_kg": float(weight.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP))}

    if action == "apply_shipping_contingency_rule":
        order_val = Decimal(str(payload.get("order_total", 100)))
        freight_cost = Decimal(str(payload.get("freight_cost", 20)))
        threshold = Decimal(str(payload.get("max_freight_margin_threshold", MARGIN_THRESHOLD)))
        
        is_exceeded = (freight_cost / order_val) > threshold
        return {
            "contingency_applied": is_exceeded,
            "original_carrier": payload.get("primary_carrier"),
            "fallback_carrier": payload.get("fallback_carrier_id") if is_exceeded else None,
            "margin_impact": float((freight_cost / order_val).quantize(Decimal("0.0001")))
        }
    
    raise ValueError(f"Unknown action: {action}")

def handle_webhook(event_type: str, payload: dict, tenant_ctx: dict) -> dict:
    """Classifies and processes Nuvemshop webhooks."""
    handled = False
    result = {}
    
    if event_type in ["order.created", "order.updated"]:
        # Logic: Check if freight cost exceeds threshold on order creation
        result = execute_action("apply_shipping_contingency_rule", {
            "order_total": payload.get("total", 0),
            "freight_cost": payload.get("shipping_cost", 0),
            "max_freight_margin_threshold": 0.15
        }, tenant_ctx)
        handled = True
        
    elif event_type == "invoice.payment_failed":
        # Logic: Trigger contingency alert for logistics hold
        result = {"action": "hold_shipping", "reason": "payment_failed"}
        handled = True

    return {
        "handled": handled,
        "event_type": event_type,
        "processed_at": datetime.utcnow().isoformat(),
        "data": result
    }

def verify_nuvemshop_hmac(secret: str, message: str, signature: str) -> bool:
    """Verifies Nuvemshop webhook signature."""
    computed = hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(computed, signature)

# Example usage/test block
if __name__ == "__main__":
    ctx = {"tenant_id": "12345"}
    payload = {
        "sku_id": "SKU-9982-B", 
        "actual_weight_kg": 2.5, 
        "package_dimensions_cm": {"l": 30, "w": 20, "h": 15},
        "order_total": 100.0,
        "freight_cost": 25.0
    }
    print(execute_action("calculate_volumetric_weight", payload, ctx))
    print(execute_action("apply_shipping_contingency_rule", payload, ctx))
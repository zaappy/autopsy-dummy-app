import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.main import handler

def event(path, method="GET", params=None):
    return {
        "rawPath": path,
        "requestContext": {"http": {"method": method}},
        "queryStringParameters": params,
    }

# Health check
r = handler(event("/"), None)
assert r["statusCode"] == 200
print("[PASS] Health check")

# Refund -- happy path
r = handler(event("/api/v2/refunds", "POST", {"transaction_id": "txn-123"}), None)
assert r["statusCode"] == 200
print("[PASS] Refund OK")

# Refund -- null metadata (the guarded bug)
r = handler(event("/api/v2/refunds", "POST", {"transaction_id": "txn_null_1"}), None)
assert r["statusCode"] == 500
print("[PASS] Refund null-check works")

# User lookup
r = handler(event("/api/v1/users/u-001"), None)
assert r["statusCode"] == 200
print("[PASS] User lookup OK")

# Inventory
r = handler(event("/api/v1/inventory/SKU-1001"), None)
assert r["statusCode"] == 200
print("[PASS] Inventory OK")

print("\nAll tests passed!")

import json
import logging
import traceback

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def handler(event, context):
    """AWS Lambda handler — routes API Gateway requests."""
    path = event.get("rawPath", event.get("path", ""))
    method = event.get("requestContext", {}).get("http", {}).get("method", "GET")

    logger.info(f"Request: {method} {path}")

    try:
        # Route: POST /api/v2/refunds
        if "/api/v2/refunds" in path:
            return process_refund(event)

        # Route: GET /api/v1/users
        elif "/api/v1/users" in path:
            return get_user(event)

        # Route: GET /api/v1/inventory
        elif "/api/v1/inventory" in path:
            return check_inventory(event)

        # Health check
        elif path.endswith("autopsy-dummy-api") or path == "/" or path == "":
            return response(200, {"status": "healthy", "service": "autopsy-dummy-api"})

        else:
            return response(404, {"error": f"Not found: {path}"})

    except Exception as e:
        logger.error(f"500 Internal Server Error: {str(e)}")
        logger.error(traceback.format_exc())
        return response(500, {"error": str(e)})


def process_refund(event):
    """
    POST /api/v2/refunds
    BUG INJECTION: Remove the 'if metadata is None' check to cause errors.
    """
    params = event.get("queryStringParameters", {}) or {}
    transaction_id = params.get("transaction_id", "unknown")

    logger.info(f"Processing refund for transaction: {transaction_id}")

    # Simulate fetching metadata (returns None for txn_null_* IDs)
    metadata = get_transaction_metadata(transaction_id)

    # ========== BUG INJECTION POINT ==========
    # DELETE these 3 lines to create Incident #1
    if metadata is None:
        logger.error(f"Metadata is None for transaction {transaction_id}")
        return response(500, {"error": "Transaction metadata not found"})
    # ==========================================

    amount = metadata.get("amount", 0)
    logger.info(f"Refund processed: {transaction_id} amount={amount}")
    return response(200, {"status": "refunded", "transaction_id": transaction_id, "amount": amount})


def get_user(event):
    """
    GET /api/v1/users/{user_id}
    BUG INJECTION: Change timeout to 0.001 to cause timeouts.
    """
    path = event.get("rawPath", event.get("path", ""))
    user_id = path.split("/")[-1] if "/" in path else "unknown"

    logger.info(f"Looking up user: {user_id}")

    # ========== BUG INJECTION POINT ==========
    # Change 5.0 to 0.001 to create Incident #2
    import time
    timeout = 5.0
    # ==========================================

    # Simulate DB call
    if timeout < 0.01:
        logger.error(f"Database timeout after {timeout}s for user {user_id}")
        raise TimeoutError(f"Database query timed out after {timeout}s")

    return response(200, {"user_id": user_id, "name": f"User {user_id}", "status": "active"})


def check_inventory(event):
    """
    GET /api/v1/inventory/{sku}
    BUG INJECTION: Set discount to 0 to cause ZeroDivisionError.
    """
    path = event.get("rawPath", event.get("path", ""))
    sku = path.split("/")[-1] if "/" in path else "UNKNOWN"

    logger.info(f"Checking inventory for SKU: {sku}")

    stock = 100  # units available

    # ========== BUG INJECTION POINT ==========
    # Change 10 to 0 to create Incident #3
    discount_percent = 10
    # ==========================================

    price_per_unit = 29.99
    discounted_price = price_per_unit * (1 - discount_percent / 100)

    # This line will crash if discount_percent is set to divide by zero scenarios
    units_per_dollar = 1 / discounted_price if discounted_price > 0 else 0

    if discount_percent == 0:
        # Force a division that will cause issues in price calc
        ratio = stock / discount_percent  # ZeroDivisionError!

    logger.info(f"Inventory check: {sku} stock={stock} price={discounted_price}")
    return response(200, {"sku": sku, "in_stock": stock, "price": round(discounted_price, 2)})


# ── Helper functions ──

def get_transaction_metadata(transaction_id):
    """Simulate DB lookup. Returns None for IDs containing 'null'."""
    if "null" in transaction_id:
        return None
    return {"amount": 49.99, "currency": "USD", "status": "completed"}


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body),
    }
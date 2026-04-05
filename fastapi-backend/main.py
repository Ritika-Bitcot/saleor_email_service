from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
import hashlib
import hmac
import json
from typing import Dict, Any
import logging
import os
from dotenv import load_dotenv
from email_service import email_service

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Saleor Webhook Handler", version="1.0.0")

WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "your-webhook-secret-key")


def verify_webhook_signature(payload: bytes, signature: str) -> bool:
    if not signature:
        return False
    if signature.startswith('sha256='):
        signature = signature[7:]
    expected_signature = hmac.new(
        WEBHOOK_SECRET.encode('utf-8'),
        payload,
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(signature, expected_signature)


def extract_order_data(payload: Any) -> Dict[str, Any]:
    """
    Normalize Saleor webhook payload to a flat order dict.

    Saleor can send the payload in three formats:
      - List (legacy):        [{...order fields...}]
      - Subscription format:  {"order": {...}}
      - Direct dict:          {...order fields...}
    """
    if isinstance(payload, list):
        return payload[0] if payload else {}
    if isinstance(payload, dict):
        return payload.get('order', payload)
    return {}


def get_customer_email(order_data: Dict[str, Any]) -> str:
    """Return customer email handling both camelCase and snake_case field names."""
    return order_data.get('userEmail') or order_data.get('user_email', '')


@app.post("/saleor-webhook/")
async def handle_saleor_webhook(request: Request):
    try:
        body = await request.body()

        # Verify webhook signature (disabled for local testing)
        # signature = request.headers.get("X-Saleor-Signature")
        # if not verify_webhook_signature(body, signature):
        #     raise HTTPException(status_code=401, detail="Invalid signature")

        payload = json.loads(body.decode('utf-8'))

        # Event type comes from the Saleor-Event header
        event_type = request.headers.get("Saleor-Event", "").lower()
        logger.info(f"Received webhook event: {event_type}")

        # Extract order data from whatever format Saleor sent
        order_data = extract_order_data(payload)
        logger.info(f"Order data: {order_data}")

        handlers = {
            'order_created':   handle_order_created,
            'order_confirmed': handle_order_confirmed,
            'order_cancelled': handle_order_cancelled,
            'order_fulfilled': handle_order_fulfilled,
            'order_updated':   handle_order_updated,
        }

        handler = handlers.get(event_type)
        if handler:
            await handler(order_data)
        else:
            logger.info(f"Unhandled event type: {event_type}")
            return JSONResponse(content={"status": "ignored", "message": f"Event type {event_type} is not handled"})

        return JSONResponse(content={"status": "success", "message": "Webhook received"})

    except json.JSONDecodeError:
        logger.error("Invalid JSON in webhook payload")
        raise HTTPException(status_code=400, detail="Invalid JSON")
    except Exception as e:
        logger.error(f"Error processing webhook: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


async def handle_order_created(order_data: Dict[str, Any]):
    try:
        customer_email = get_customer_email(order_data)
        logger.info(f"Order created - ID: {order_data.get('id')}, Email: {customer_email}")
        await email_service.send_order_confirmation_email(
            customer_email=customer_email,
            order_data=order_data
        )
        await email_service.send_admin_notification_email(order_data=order_data, event="ORDER_CREATED")
    except Exception as e:
        logger.error(f"Error handling order_created: {str(e)}", exc_info=True)


async def handle_order_confirmed(order_data: Dict[str, Any]):
    try:
        logger.info(f"Order confirmed - ID: {order_data.get('id')}")
        await email_service.send_order_status_email(
            order_data=order_data,
            subject_prefix="Order Confirmed",
            status_message="Your order has been confirmed and is being processed."
        )
        await email_service.send_admin_notification_email(order_data=order_data, event="ORDER_CONFIRMED")
    except Exception as e:
        logger.error(f"Error handling order_confirmed: {str(e)}", exc_info=True)


async def handle_order_cancelled(order_data: Dict[str, Any]):
    try:
        logger.info(f"Order cancelled - ID: {order_data.get('id')}")
        await email_service.send_order_status_email(
            order_data=order_data,
            subject_prefix="Order Cancelled",
            status_message="Your order has been cancelled. If you have questions, please contact support."
        )
        await email_service.send_admin_notification_email(order_data=order_data, event="ORDER_CANCELLED")
    except Exception as e:
        logger.error(f"Error handling order_cancelled: {str(e)}", exc_info=True)


async def handle_order_fulfilled(order_data: Dict[str, Any]):
    try:
        logger.info(f"Order fulfilled - ID: {order_data.get('id')}")
        await email_service.send_order_status_email(
            order_data=order_data,
            subject_prefix="Order Shipped",
            status_message="Great news! Your order has been fulfilled and is on its way."
        )
        await email_service.send_admin_notification_email(order_data=order_data, event="ORDER_FULFILLED")
    except Exception as e:
        logger.error(f"Error handling order_fulfilled: {str(e)}", exc_info=True)


async def handle_order_updated(order_data: Dict[str, Any]):
    try:
        logger.info(f"Order updated - ID: {order_data.get('id')}, Status: {order_data.get('status')}")
        await email_service.send_order_status_email(
            order_data=order_data,
            subject_prefix="Order Updated",
            status_message="Your order has been updated. See the latest details below."
        )
        await email_service.send_admin_notification_email(order_data=order_data, event="ORDER_UPDATED")
    except Exception as e:
        logger.error(f"Error handling order_updated: {str(e)}", exc_info=True)


@app.get("/")
async def root():
    return {"message": "Saleor Webhook Handler is running"}


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)

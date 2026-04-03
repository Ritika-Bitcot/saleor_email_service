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

# Saleor webhook secret (you should set this in your environment variables)
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "your-webhook-secret-key")

def verify_webhook_signature(payload: bytes, signature: str) -> bool:
    """
    Verify the webhook signature from Saleor
    """
    if not signature:
        return False
    
    # Remove the 'sha256=' prefix if present
    if signature.startswith('sha256='):
        signature = signature[7:]
    
    # Calculate expected signature
    expected_signature = hmac.new(
        WEBHOOK_SECRET.encode('utf-8'),
        payload,
        hashlib.sha256
    ).hexdigest()
    
    # Use hmac.compare_digest for secure comparison
    return hmac.compare_digest(signature, expected_signature)

@app.post("/saleor-webhook/")
async def handle_saleor_webhook(request: Request):
    """
    Handle incoming webhook events from Saleor
    """
    try:
        # Get the signature from headers
        signature = request.headers.get("X-Saleor-Signature")
        
        # Get the raw body
        body = await request.body()
        
        # Verify webhook signature (temporarily disabled for testing)
        # if not verify_webhook_signature(body, signature):
        #     logger.warning("Invalid webhook signature")
        #     raise HTTPException(status_code=401, detail="Invalid signature")
        
        # Parse the webhook payload
        payload = json.loads(body.decode('utf-8'))
        
        # Log the webhook event
        logger.info(f"Received webhook event: {payload.get('type', 'unknown')}")
        
        # Handle ORDER_CREATED event
        event_type = payload.get('type')
        
        if event_type == 'ORDER_CREATED':
            await handle_order_created(payload)
        else:
            logger.info(f"Unhandled event type: {event_type}")
            return JSONResponse(content={"status": "ignored", "message": f"Event type {event_type} is not handled"})
        
        return JSONResponse(content={"status": "success", "message": "Webhook received"})
        
    except json.JSONDecodeError:
        logger.error("Invalid JSON in webhook payload")
        raise HTTPException(status_code=400, detail="Invalid JSON")
    except Exception as e:
        logger.error(f"Error processing webhook: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

async def handle_order_created(payload: Dict[str, Any]):
    """
    Handle ORDER_CREATED event
    """
    try:
        order_data = payload.get('payload', {})
        order_id = order_data.get('id')
        customer_email = order_data.get('userEmail')
        total_amount = order_data.get('total', {}).get('gross', {}).get('amount')
        currency = order_data.get('total', {}).get('gross', {}).get('currency')
        
        logger.info(f"Order created - ID: {order_id}, Email: {customer_email}, Amount: {total_amount} {currency}")
        
        # Send email to customer with complete order data
        await send_order_confirmation_email(order_data)
        
    except Exception as e:
        logger.error(f"Error handling order created event: {str(e)}")

async def send_order_confirmation_email(order_data: Dict[str, Any]):
    """
    Send order confirmation email to customer using the email service
    """
    try:
        customer_email = order_data.get('userEmail')
        
        if not customer_email:
            logger.warning("No customer email found in order data")
            return False
        
        # Send email using the email service
        success = await email_service.send_order_confirmation_email(
            customer_email=customer_email,
            order_data=order_data
        )
        
        if success:
            logger.info(f"Order confirmation email sent successfully to {customer_email}")
        else:
            logger.error(f"Failed to send order confirmation email to {customer_email}")
        
        return success
        
    except Exception as e:
        logger.error(f"Error sending email: {str(e)}")
        return False

@app.get("/")
async def root():
    """
    Health check endpoint
    """
    return {"message": "Saleor Webhook Handler is running"}

@app.get("/health")
async def health_check():
    """
    Health check endpoint
    """
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)

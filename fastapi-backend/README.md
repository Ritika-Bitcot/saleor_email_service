# Saleor Webhook Email Service

This FastAPI application receives webhook events from Saleor and sends custom order confirmation emails to customers.

## Setup Instructions

### 1. Install Dependencies

```bash
cd fastapi-backend
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Update the `.env` file with your configuration:

```env
# Webhook Configuration
WEBHOOK_SECRET=your-actual-webhook-secret-from-saleor

# Email Configuration (Gmail Example)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SMTP_FROM_EMAIL=noreply@yourstore.com

# FastAPI Configuration
DEBUG=True
HOST=0.0.0.0
PORT=8000
```

### 3. Gmail Setup (if using Gmail)

1. Enable 2-factor authentication on your Gmail account
2. Generate an App Password:
   - Go to Google Account settings
   - Security → 2-Step Verification → App passwords
   - Generate a new app password for "Mail"
   - Use this app password in your `.env` file

### 4. Update Saleor Webhook Secret

1. Go to your Saleor Dashboard
2. Navigate to your app ("My Order Emailer")
3. Update the webhook secret to match the `WEBHOOK_SECRET` in your `.env` file

### 5. Run the Application

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## API Endpoints

- `POST /saleor-webhook/` - Receives webhook events from Saleor
- `GET /` - Root endpoint (health check)
- `GET /health` - Health check endpoint

## Webhook Events Handled

- `ORDER_CREATED` - Sends order confirmation email (only event currently handled)

## Email Template

The application uses an HTML email template that includes:
- Order details (ID, date, customer info)
- Product list with quantities and prices
- Total amount
- Shipping address

## Testing

1. Start the FastAPI application
2. Create a test order in Saleor
3. Check the application logs for webhook events
4. Verify that the customer receives the order confirmation email

## Security

- Webhook signatures are verified using HMAC-SHA256
- Environment variables are used for sensitive configuration
- Error logging for debugging and monitoring

## Troubleshooting

### Common Issues

1. **Invalid webhook signature**: Ensure the `WEBHOOK_SECRET` matches Saleor's webhook secret
2. **Email not sending**: Check SMTP credentials and network connectivity
3. **Port already in use**: Change the PORT in `.env` or stop other services on port 8000

### Logs

Check the application logs for detailed error information:
```bash
tail -f /var/log/app.log  # or check console output
```

## Development

To extend functionality:

1. Add new webhook event handlers in `main.py`
2. Customize the email template in `email_service.py`
3. Add additional email services (SendGrid, AWS SES, etc.)
4. Implement order status change notifications

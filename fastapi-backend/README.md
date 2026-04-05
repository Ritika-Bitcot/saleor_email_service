# Saleor Webhook Email Service

A FastAPI application that receives webhook events from Saleor and sends transactional emails to customers and admin on order lifecycle events.

---

## Supported Features

### Webhook Events

| Event | Customer Email | Admin Email |
|-------|---------------|-------------|
| `order_created` | Full order confirmation (items, total, shipping address) | Yes |
| `order_confirmed` | "Your order is being processed" | Yes |
| `order_updated` | "Your order has been updated" | Yes |
| `order_cancelled` | "Your order has been cancelled" | Yes |
| `order_fulfilled` | "Your order has been shipped" | Yes |

### Email Features

- **Customer emails** — HTML-formatted with order details, line items, totals, and shipping address
- **Admin notifications** — Compact summary with order number, customer email, total, and event type
- SMTP delivery (Gmail or any SMTP provider)
- Jinja2 HTML templates

### Integration

- Connects to Saleor via asynchronous webhooks
- Event type detection via `Saleor-Event` HTTP header
- HMAC-SHA256 webhook signature verification (can be enabled in `main.py`)
- Docker-compatible — supports `host.docker.internal` via `extra_hosts: host-gateway` in `docker-compose.yml`

---

## Setup

### 1. Install Dependencies

```bash
cd fastapi-backend
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Edit `.env`:

```env
# Webhook Configuration
WEBHOOK_SECRET=your-webhook-secret-from-saleor

# Email Configuration
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SMTP_FROM_EMAIL=noreply@yourstore.com

# Admin notification recipient
ADMIN_EMAIL=admin@yourstore.com

# FastAPI Configuration
HOST=0.0.0.0
PORT=8001
```

### 3. Gmail App Password Setup

1. Enable 2-factor authentication on your Gmail account
2. Go to Google Account → Security → 2-Step Verification → App passwords
3. Generate a new app password for "Mail"
4. Use this password as `SMTP_PASSWORD` in `.env`

### 4. Configure Saleor Webhook

Run this mutation in the Saleor GraphQL playground to subscribe to all order events:

```graphql
mutation {
  webhookUpdate(
    id: "<your-webhook-id>"
    input: {
      targetUrl: "http://host.docker.internal:8001/saleor-webhook/"
      asyncEvents: [
        ORDER_CREATED
        ORDER_CONFIRMED
        ORDER_CANCELLED
        ORDER_FULFILLED
        ORDER_UPDATED
      ]
    }
  ) {
    webhook {
      id
      name
      targetUrl
      asyncEvents {
        eventType
      }
    }
    errors {
      field
      message
    }
  }
}
```

> **Local Docker setup:** `host.docker.internal` requires `extra_hosts: ["host.docker.internal:host-gateway"]` on the `worker` service in `docker-compose.yml`, and `HTTP_IP_FILTER_ENABLED=False` in `common.env`.

### 5. Run the Application

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8001
```

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/saleor-webhook/` | Receives all Saleor webhook events |
| `GET` | `/` | Root health check |
| `GET` | `/health` | Health check |

---

## Project Structure

```
fastapi-backend/
├── main.py            # Webhook endpoint and event handlers
├── email_service.py   # SMTP email sending + HTML templates
├── .env               # Environment configuration
├── requirements.txt   # Python dependencies
└── README.md
```

---

## Troubleshooting

| Issue | Cause | Fix |
|-------|-------|-----|
| `Failed to resolve domain` | `host.docker.internal` not supported on Linux | Add `extra_hosts: host-gateway` to worker in `docker-compose.yml` |
| `Forbidden IP address: 172.17.0.1` | Saleor SSRF filter blocking private IPs | Set `HTTP_IP_FILTER_ENABLED=False` in `common.env` |
| `Unhandled event type` | Webhook not subscribed to the event | Update webhook `asyncEvents` via GraphQL mutation |
| Email not sending | Wrong SMTP credentials | Check `SMTP_USERNAME`, `SMTP_PASSWORD`, and Gmail App Password |
| No customer email logged | `userEmail` missing in payload | Ensure order has a customer email; check webhook subscription query |

### View Logs

```bash
# FastAPI logs
uvicorn main:app --reload --host 0.0.0.0 --port 8001

# Docker worker logs
docker compose logs -f worker
```

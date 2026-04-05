import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from typing import Optional
import logging
from jinja2 import Template

logger = logging.getLogger(__name__)

class EmailService:
    def __init__(self):
        self.smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
        self.smtp_port = int(os.getenv("SMTP_PORT", "587"))
        self.smtp_username = os.getenv("SMTP_USERNAME", "")
        self.smtp_password = os.getenv("SMTP_PASSWORD", "")
        self.from_email = os.getenv("SMTP_FROM_EMAIL", "noreply@yourstore.com")
    
    async def send_order_confirmation_email(
        self, 
        customer_email: str, 
        order_data: dict
    ) -> bool:
        """
        Send order confirmation email to customer
        """
        try:
            # Create message
            message = MIMEMultipart("alternative")
            order_number = order_data.get('number') or order_data.get('id', 'N/A')
            message["Subject"] = f"Order Confirmation - Order #{order_number}"
            message["From"] = self.from_email
            message["To"] = customer_email
            
            # HTML email template
            html_template = """
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="utf-8">
                <title>Order Confirmation</title>
                <style>
                    body { font-family: Arial, sans-serif; line-height: 1.6; color: #333; }
                    .container { max-width: 600px; margin: 0 auto; padding: 20px; }
                    .header { background-color: #f8f9fa; padding: 20px; text-align: center; }
                    .order-details { background-color: #fff; padding: 20px; border: 1px solid #ddd; margin: 20px 0; }
                    .product-item { border-bottom: 1px solid #eee; padding: 10px 0; }
                    .total { font-weight: bold; font-size: 18px; margin-top: 20px; }
                    .footer { text-align: center; padding: 20px; color: #666; font-size: 12px; }
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="header">
                        <h1>Order Confirmation</h1>
                        <p>Thank you for your order!</p>
                    </div>
                    
                    <div class="order-details">
                        <h2>Order Details</h2>
                        <p><strong>Order ID:</strong> {{ order_id }}</p>
                        <p><strong>Order Date:</strong> {{ created }}</p>
                        <p><strong>Customer:</strong> {{ customer_name }}</p>
                        <p><strong>Email:</strong> {{ customer_email }}</p>
                        
                        <h3>Items Ordered</h3>
                        {% for line in lines %}
                        <div class="product-item">
                            <p><strong>{{ line.productName }}</strong></p>
                            <p>Quantity: {{ line.quantity }} | Price: {{ line.unitPrice.gross.amount }} {{ line.unitPrice.gross.currency }}</p>
                        </div>
                        {% endfor %}
                        
                        <div class="total">
                            <p>Total: {{ total.gross.amount if total and total.gross else 'N/A' }} {{ total.gross.currency if total and total.gross else '' }}</p>
                        </div>
                        
                        <h3>Shipping Address</h3>
                        <p>
                            {{ shipping_address.firstName }} {{ shipping_address.lastName }}<br>
                            {{ shipping_address.streetAddress1 }}<br>
                            {% if shipping_address.streetAddress2 %}
                            {{ shipping_address.streetAddress2 }}<br>
                            {% endif %}
                            {{ shipping_address.city }}, {{ shipping_address.countryArea }} {{ shipping_address.postalCode }}<br>
                            {{ shipping_address.country.name if shipping_address.country and shipping_address.country.name else shipping_address.country if shipping_address.country else 'N/A' }}
                        </p>
                    </div>
                    
                    <div class="footer">
                        <p>This is an automated message. Please do not reply to this email.</p>
                        <p>&copy; 2024 Your Store. All rights reserved.</p>
                    </div>
                </div>
            </body>
            </html>
            """
            
            # Render template with order data
            template = Template(html_template)
            
            # Saleor may send camelCase (subscription) or snake_case (legacy) field names
            shipping_addr = order_data.get('shippingAddress') or order_data.get('shipping_address', {})
            template_data = {
                'order_id': order_data.get('id', 'N/A'),
                'created': order_data.get('created', 'N/A'),
                'customer_name': f"{shipping_addr.get('firstName', shipping_addr.get('first_name', ''))} {shipping_addr.get('lastName', shipping_addr.get('last_name', ''))}".strip() or 'N/A',
                'customer_email': order_data.get('userEmail') or order_data.get('user_email', 'N/A'),
                'lines': order_data.get('lines', []),
                'total': order_data.get('total', {}),
                'shipping_address': shipping_addr,
            }
            
            html_content = template.render(**template_data)
            
            # Attach HTML content
            message.attach(MIMEText(html_content, "html"))
            
            # Send email
            await self._send_email(message)
            
            logger.info(f"Order confirmation email sent to {customer_email}")
            return True
            
        except Exception as e:
            logger.error(f"Error sending order confirmation email: {str(e)}")
            return False
    
    async def send_order_status_email(self, order_data: dict, subject_prefix: str, status_message: str) -> bool:
        """
        Send a simple order status update email to the customer
        """
        try:
            customer_email = order_data.get('userEmail') or order_data.get('user_email')
            if not customer_email:
                logger.warning("No customer email found, skipping status email")
                return False

            order_number = order_data.get('number', order_data.get('id', 'N/A'))
            message = MIMEMultipart("alternative")
            message["Subject"] = f"{subject_prefix} - Order #{order_number}"
            message["From"] = self.from_email
            message["To"] = customer_email

            html = f"""
            <!DOCTYPE html>
            <html>
            <body style="font-family: Arial, sans-serif; color: #333;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                    <h2>{subject_prefix}</h2>
                    <p>{status_message}</p>
                    <p><strong>Order Number:</strong> #{order_number}</p>
                    <p><strong>Status:</strong> {order_data.get('status', 'N/A')}</p>
                    <hr>
                    <p style="color: #666; font-size: 12px;">This is an automated message. Please do not reply.</p>
                </div>
            </body>
            </html>
            """

            message.attach(MIMEText(html, "html"))
            await self._send_email(message)
            logger.info(f"Status email ({subject_prefix}) sent to {customer_email}")
            return True

        except Exception as e:
            logger.error(f"Error sending order status email: {str(e)}")
            return False

    async def send_admin_notification_email(self, order_data: dict, event: str = "ORDER_CREATED") -> bool:
        """
        Send new order notification email to admin
        """
        try:
            admin_email = os.getenv("ADMIN_EMAIL")
            if not admin_email:
                logger.warning("ADMIN_EMAIL not configured, skipping admin notification")
                return False

            order_id = order_data.get('id', 'N/A')
            order_number = order_data.get('number', 'N/A')
            customer_email = order_data.get('userEmail') or order_data.get('user_email', 'N/A')
            total = order_data.get('total', {}).get('gross', {})
            total_amount = total.get('amount', 'N/A')
            currency = total.get('currency', '')

            message = MIMEMultipart("alternative")
            message["Subject"] = f"[{event}] Order #{order_number}"
            message["From"] = self.from_email
            message["To"] = admin_email

            html = f"""
            <!DOCTYPE html>
            <html>
            <body style="font-family: Arial, sans-serif; color: #333;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                    <h2>New Order Received</h2>
                    <p><strong>Order ID:</strong> {order_id}</p>
                    <p><strong>Order Number:</strong> {order_number}</p>
                    <p><strong>Customer Email:</strong> {customer_email}</p>
                    <p><strong>Total:</strong> {total_amount} {currency}</p>
                    <p><strong>Status:</strong> {order_data.get('status', 'N/A')}</p>
                </div>
            </body>
            </html>
            """

            message.attach(MIMEText(html, "html"))
            await self._send_email(message)
            logger.info(f"Admin notification email sent to {admin_email}")
            return True

        except Exception as e:
            logger.error(f"Error sending admin notification email: {str(e)}")
            return False

    async def _send_email(self, message: MIMEMultipart):
        """
        Send email using SMTP
        """
        try:
            # Create SMTP session
            server = smtplib.SMTP(self.smtp_host, self.smtp_port)
            server.starttls()  # Secure the connection
            server.login(self.smtp_username, self.smtp_password)
            
            # Send email
            text = message.as_string()
            server.sendmail(self.from_email, message["To"], text)
            server.quit()
            
        except Exception as e:
            logger.error(f"SMTP Error: {str(e)}")
            raise

# Create email service instance
email_service = EmailService()

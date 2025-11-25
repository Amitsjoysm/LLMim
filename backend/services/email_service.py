"""
Email Service for sending notifications
Supports multiple providers: SMTP, SendGrid, AWS SES
"""
import os
import logging
from typing import Optional, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)

class EmailService:
    """Email service with multiple provider support"""
    
    def __init__(self):
        self.provider = os.environ.get('EMAIL_PROVIDER', 'console')  # console, smtp, sendgrid, ses
        self.from_email = os.environ.get('EMAIL_FROM', 'noreply@aicommerce.com')
        self.enabled = os.environ.get('EMAIL_ENABLED', 'false').lower() == 'true'
        
        # Provider-specific configuration
        if self.provider == 'smtp':
            self.smtp_host = os.environ.get('SMTP_HOST')
            self.smtp_port = int(os.environ.get('SMTP_PORT', '587'))
            self.smtp_user = os.environ.get('SMTP_USER')
            self.smtp_password = os.environ.get('SMTP_PASSWORD')
        elif self.provider == 'sendgrid':
            self.sendgrid_api_key = os.environ.get('SENDGRID_API_KEY')
        elif self.provider == 'ses':
            self.aws_region = os.environ.get('AWS_REGION', 'us-east-1')
    
    async def send_email(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        text_content: Optional[str] = None
    ) -> bool:
        """Send email using configured provider"""
        if not self.enabled:
            logger.info(f"Email disabled. Would send to {to_email}: {subject}")
            return True
        
        try:
            if self.provider == 'console':
                self._send_console(to_email, subject, html_content)
            elif self.provider == 'smtp':
                await self._send_smtp(to_email, subject, html_content, text_content)
            elif self.provider == 'sendgrid':
                await self._send_sendgrid(to_email, subject, html_content, text_content)
            elif self.provider == 'ses':
                await self._send_ses(to_email, subject, html_content, text_content)
            else:
                logger.warning(f"Unknown email provider: {self.provider}")
                return False
            
            return True
        except Exception as e:
            logger.error(f"Email send failed: {str(e)}")
            return False
    
    def _send_console(self, to_email: str, subject: str, html_content: str):
        """Log email to console (for development)"""
        logger.info("=" * 80)
        logger.info(f"EMAIL TO: {to_email}")
        logger.info(f"SUBJECT: {subject}")
        logger.info("-" * 80)
        logger.info(html_content)
        logger.info("=" * 80)
    
    async def _send_smtp(self, to_email: str, subject: str, html_content: str, text_content: Optional[str]):
        """Send email via SMTP"""
        import smtplib
        from email.mime.text import MIMEText
        from email.mime.multipart import MIMEMultipart
        
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = self.from_email
        msg['To'] = to_email
        
        if text_content:
            msg.attach(MIMEText(text_content, 'plain'))
        msg.attach(MIMEText(html_content, 'html'))
        
        with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
            server.starttls()
            server.login(self.smtp_user, self.smtp_password)
            server.send_message(msg)
        
        logger.info(f"Email sent via SMTP to {to_email}")
    
    async def _send_sendgrid(self, to_email: str, subject: str, html_content: str, text_content: Optional[str]):
        """Send email via SendGrid"""
        try:
            from sendgrid import SendGridAPIClient
            from sendgrid.helpers.mail import Mail
            
            message = Mail(
                from_email=self.from_email,
                to_emails=to_email,
                subject=subject,
                html_content=html_content
            )
            
            if text_content:
                message.plain_text_content = text_content
            
            sg = SendGridAPIClient(self.sendgrid_api_key)
            response = sg.send(message)
            
            logger.info(f"Email sent via SendGrid to {to_email}, status: {response.status_code}")
        except ImportError:
            logger.error("SendGrid library not installed. Run: pip install sendgrid")
            raise
    
    async def _send_ses(self, to_email: str, subject: str, html_content: str, text_content: Optional[str]):
        """Send email via AWS SES"""
        try:
            import boto3
            
            client = boto3.client('ses', region_name=self.aws_region)
            
            body_dict = {'Html': {'Data': html_content, 'Charset': 'UTF-8'}}
            if text_content:
                body_dict['Text'] = {'Data': text_content, 'Charset': 'UTF-8'}
            
            response = client.send_email(
                Source=self.from_email,
                Destination={'ToAddresses': [to_email]},
                Message={
                    'Subject': {'Data': subject, 'Charset': 'UTF-8'},
                    'Body': body_dict
                }
            )
            
            logger.info(f"Email sent via SES to {to_email}, MessageId: {response['MessageId']}")
        except ImportError:
            logger.error("Boto3 library not installed. Run: pip install boto3")
            raise
    
    # ========== Email Templates ==========
    
    async def send_welcome_email(self, user_email: str, user_name: str) -> bool:
        """Send welcome email to new user"""
        subject = "Welcome to AI Commerce Platform! 🚀"
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }}
                .content {{ background: #f9fafb; padding: 30px; border-radius: 0 0 10px 10px; }}
                .button {{ display: inline-block; background: #667eea; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; margin: 20px 0; }}
                .footer {{ text-align: center; margin-top: 30px; color: #6b7280; font-size: 14px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Welcome to AI Commerce!</h1>
                </div>
                <div class="content">
                    <p>Hi {user_name},</p>
                    <p>Thanks for joining AI Commerce Platform! We're excited to help you optimize your products and create stunning micro-stores with the power of AI.</p>
                    
                    <h3>🚀 What you can do now:</h3>
                    <ul>
                        <li>Create products from URLs, images, PDFs, or just ideas</li>
                        <li>Generate AI-optimized product descriptions</li>
                        <li>Build beautiful micro-store pages</li>
                        <li>Get ChatGPT commerce feeds</li>
                        <li>Access powerful APIs for automation</li>
                    </ul>
                    
                    <a href="{os.environ.get('FRONTEND_URL', 'http://localhost:3000')}/dashboard" class="button">
                        Go to Dashboard
                    </a>
                    
                    <p>Need help? Reply to this email or check our documentation.</p>
                    
                    <p>Best regards,<br>The AI Commerce Team</p>
                </div>
                <div class="footer">
                    <p>© {datetime.now().year} AI Commerce Platform. All rights reserved.</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        return await self.send_email(user_email, subject, html_content)
    
    async def send_order_confirmation(
        self,
        customer_email: str,
        order_id: str,
        product_name: str,
        amount: float,
        currency: str
    ) -> bool:
        """Send order confirmation email"""
        subject = f"Order Confirmation #{order_id[:8]}"
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: #10b981; color: white; padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }}
                .content {{ background: #f9fafb; padding: 30px; border-radius: 0 0 10px 10px; }}
                .order-details {{ background: white; padding: 20px; border-radius: 5px; margin: 20px 0; }}
                .footer {{ text-align: center; margin-top: 30px; color: #6b7280; font-size: 14px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>✅ Order Confirmed!</h1>
                </div>
                <div class="content">
                    <p>Thank you for your purchase!</p>
                    
                    <div class="order-details">
                        <h3>Order Details</h3>
                        <p><strong>Order ID:</strong> {order_id}</p>
                        <p><strong>Product:</strong> {product_name}</p>
                        <p><strong>Amount:</strong> {currency} {amount}</p>
                    </div>
                    
                    <p>You will receive another email when your order ships.</p>
                    
                    <p>Questions? Contact us anytime.</p>
                </div>
                <div class="footer">
                    <p>© {datetime.now().year} AI Commerce Platform</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        return await self.send_email(customer_email, subject, html_content)
    
    async def send_subscription_confirmation(
        self,
        user_email: str,
        plan_name: str,
        amount: float,
        currency: str
    ) -> bool:
        """Send subscription confirmation email"""
        subject = f"Subscription Confirmed - {plan_name} Plan"
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: #8b5cf6; color: white; padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }}
                .content {{ background: #f9fafb; padding: 30px; border-radius: 0 0 10px 10px; }}
                .plan-box {{ background: white; padding: 20px; border-radius: 5px; margin: 20px 0; border: 2px solid #8b5cf6; }}
                .footer {{ text-align: center; margin-top: 30px; color: #6b7280; font-size: 14px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>🎉 Welcome to {plan_name}!</h1>
                </div>
                <div class="content">
                    <p>Your subscription is now active!</p>
                    
                    <div class="plan-box">
                        <h3>{plan_name} Plan</h3>
                        <p><strong>Price:</strong> {currency} {amount}/month</p>
                    </div>
                    
                    <p>You now have access to all premium features. Start creating amazing products!</p>
                    
                    <p>Your subscription will automatically renew each month.</p>
                </div>
                <div class="footer">
                    <p>© {datetime.now().year} AI Commerce Platform</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        return await self.send_email(user_email, subject, html_content)
    
    async def send_credits_granted(
        self,
        user_email: str,
        credits_amount: int
    ) -> bool:
        """Send credits granted notification"""
        subject = f"🎁 You've received {credits_amount} AI credits!"
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: #f59e0b; color: white; padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }}
                .content {{ background: #f9fafb; padding: 30px; border-radius: 0 0 10px 10px; }}
                .credits-box {{ background: white; padding: 30px; border-radius: 5px; margin: 20px 0; text-align: center; border: 3px solid #f59e0b; }}
                .button {{ display: inline-block; background: #f59e0b; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; margin: 20px 0; }}
                .footer {{ text-align: center; margin-top: 30px; color: #6b7280; font-size: 14px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Bonus Credits Added!</h1>
                </div>
                <div class="content">
                    <div class="credits-box">
                        <h2 style="color: #f59e0b; font-size: 48px; margin: 0;">{credits_amount}</h2>
                        <p style="font-size: 20px; margin: 10px 0;">AI Credits</p>
                    </div>
                    
                    <p>Great news! Your account has been credited with {credits_amount} bonus AI credits.</p>
                    
                    <p>Use these credits to:</p>
                    <ul>
                        <li>Generate AI product descriptions</li>
                        <li>Optimize SEO metadata</li>
                        <li>Create ChatGPT commerce feeds</li>
                        <li>Analyze product images</li>
                    </ul>
                    
                    <a href="{os.environ.get('FRONTEND_URL', 'http://localhost:3000')}/dashboard" class="button">
                        Start Creating
                    </a>
                </div>
                <div class="footer">
                    <p>© {datetime.now().year} AI Commerce Platform</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        return await self.send_email(user_email, subject, html_content)


# Global instance
email_service = EmailService()

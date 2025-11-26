import aiosmtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.config import settings

logger = logging.getLogger(__name__)

class EmailService:
    def __init__(self):
        self.sender_email = settings.gmail_address
        self.sender_password = settings.gmail_app_password
        self.sender_name = settings.system_email_name
        self.configured = bool(self.sender_email and self.sender_password)
        
        # Change SMTP server to Brevo
        self.smtp_server = "smtp-relay.brevo.com"
        self.smtp_port = 587

    async def send_email(
        self,
        recipient_email: str,
        subject: str,
        html_content: str
    ) -> bool:
        """Send HTML email via Brevo SMTP"""
        if not self.configured:
            logger.error("Email service not configured")
            return False
        
        max_retries = 3
        retry_delay = 2  # seconds
        
        for attempt in range(max_retries):
            try:
                # Create message
                msg = MIMEMultipart("alternative")
                msg["Subject"] = subject
                msg["From"] = f"{self.sender_name} <{self.sender_email}>"
                msg["To"] = recipient_email
                
                # Attach HTML
                part = MIMEText(html_content, "html")
                msg.attach(part)
                
                # Send via Brevo SMTP with longer timeout
                print(f"📧 Attempt {attempt + 1}/{max_retries} to send email to {recipient_email}...")
                async with aiosmtplib.SMTP(
                    hostname=self.smtp_server,
                    port=self.smtp_port,
                    timeout=30  # INCREASED TIMEOUT FROM DEFAULT
                ) as smtp:
                    await smtp.starttls()  # ← Important for Brevo
                    await smtp.login(self.sender_email, self.sender_password) # type: ignore
                    await smtp.sendmail(self.sender_email, recipient_email, msg.as_string()) # type: ignore
                
                logger.info(f"✅ Email sent to {recipient_email}")
                print(f"✅ Email successfully sent to {recipient_email}")
                return True
                
            except Exception as e:
                logger.error(f"❌ Email failed to {recipient_email} (attempt {attempt + 1}): {str(e)}")
                print(f"❌ Email error (attempt {attempt + 1}): {str(e)}")
                
                # Retry if not last attempt and is timeout-related
                if attempt < max_retries - 1:
                    import asyncio
                    print(f"⏳ Retrying in {retry_delay} seconds...")
                    await asyncio.sleep(retry_delay)
                else:
                    logger.error(f"❌ Email failed permanently to {recipient_email}: {str(e)}")
                    return False
        
        return False
    
    async def send_welcome_email(self, user_email: str, user_name: str, passcode: str) -> bool:
        """Send welcome email with passcode"""
        html_content = f"""
        <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px; background-color: #f9f9f9;">
                    <div style="background-color: #003366; color: white; padding: 20px; text-align: center; border-radius: 5px 5px 0 0;">
                        <h2>Welcome to Faculty of Computing!</h2>
                    </div>
                    
                    <div style="padding: 30px; background-color: white; border-radius: 0 0 5px 5px;">
                        <p>Hi <strong>{user_name}</strong>,</p>
                        
                        <p>Thank you for registering with the Faculty of Computing Student Management System.</p>
                        
                        <p>Your account has been created successfully. Your registration is now <strong>pending review</strong> by our administrators.</p>
                        
                        <div style="background-color: #f0f0f0; padding: 20px; border-left: 4px solid #dc2626; margin: 20px 0;">
                            <p><strong>📋 Your Login Passcode:</strong></p>
                            <code style="display: block; background-color: #fff; padding: 15px; border-radius: 5px; font-size: 18px; letter-spacing: 2px; text-align: center; font-weight: bold; color: #003366;">
                                {passcode}
                            </code>
                        </div>
                        
                        <div style="background-color: #fff3cd; padding: 15px; border-radius: 5px; margin: 20px 0;">
                            <p><strong>⚠️ Important:</strong></p>
                            <ul>
                                <li>Save this passcode in a safe place</li>
                                <li>Do NOT share this passcode with anyone</li>
                                <li>You will need this to log in once approved</li>
                                <li>If you lose it, you cannot retrieve it</li>
                            </ul>
                        </div>
                        
                        <p><strong>What Happens Next:</strong></p>
                        <ol>
                            <li>Your profile will be reviewed by an administrator</li>
                            <li>You'll receive an email once your account is approved</li>
                            <li>Upon approval, you can access WhatsApp group links for your department</li>
                        </ol>
                        
                        <p>If you have any questions, please contact us at <strong>edwinidopise@gmail.com</strong></p>
                        
                        <p>Best regards,<br><strong>Faculty of Computing Administration</strong></p>
                    </div>
                </div>
            </body>
        </html>
        """
        
        return await self.send_email(
            user_email,
            "Welcome to Faculty of Computing - Your Login Passcode",
            html_content
        )
    
    async def send_approval_email(self, user_email: str, user_name: str) -> bool:
        """Send approval notification email"""
        html_content = f"""
        <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px; background-color: #f9f9f9;">
                    <div style="background-color: #28a745; color: white; padding: 20px; text-align: center; border-radius: 5px 5px 0 0;">
                        <h2>✓ Account Approved!</h2>
                    </div>
                    
                    <div style="padding: 30px; background-color: white; border-radius: 0 0 5px 5px;">
                        <p>Hi <strong>{user_name}</strong>,</p>
                        
                        <p>Great news! Your registration has been <strong>approved</strong> by our administrators.</p>
                        
                        <div style="background-color: #d4edda; padding: 15px; border-radius: 5px; margin: 20px 0; border-left: 4px solid #28a745;">
                            <p><strong>✓ Your account is now active!</strong></p>
                        </div>
                        
                        <p><strong>You can now:</strong></p>
                        <ul>
                            <li>Log in to your student dashboard</li>
                            <li>Access WhatsApp group links for your department and series</li>
                            <li>Join your departmental and course groups</li>
                        </ul>
                        
                        <p><strong>To get started:</strong></p>
                        <ol>
                            <li>Visit the student portal</li>
                            <li>Log in with your email, registration number, and passcode</li>
                            <li>Navigate to your dashboard to view WhatsApp group links</li>
                        </ol>
                        
                        <p>If you have any issues accessing your account, please contact us at <strong>edwinidopise@gmail.com</strong></p>
                        
                        <p>Welcome to the Faculty of Computing community!<br><strong>Faculty of Computing Administration</strong></p>
                    </div>
                </div>
            </body>
        </html>
        """
        
        return await self.send_email(
            user_email,
            "✓ Your Account Has Been Approved!",
            html_content
        )
    
    async def send_rejection_email(self, user_email: str, user_name: str, reason: str) -> bool:
        """Send rejection notification email"""
        html_content = f"""
        <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px; background-color: #f9f9f9;">
                    <div style="background-color: #dc2626; color: white; padding: 20px; text-align: center; border-radius: 5px 5px 0 0;">
                        <h2>Application Status Update</h2>
                    </div>
                    
                    <div style="padding: 30px; background-color: white; border-radius: 0 0 5px 5px;">
                        <p>Hi <strong>{user_name}</strong>,</p>
                        
                        <p>Thank you for applying to the Faculty of Computing Student Management System.</p>
                        
                        <p>After careful review, we regret to inform you that your application has been <strong>declined</strong>.</p>
                        
                        <div style="background-color: #f8d7da; padding: 15px; border-radius: 5px; margin: 20px 0; border-left: 4px solid #dc2626;">
                            <p><strong>Reason for Rejection:</strong></p>
                            <p>{reason if reason else "Your application did not meet the required criteria."}</p>
                        </div>
                        
                        <p><strong>What You Can Do:</strong></p>
                        <ul>
                            <li>Review the reason provided above</li>
                            <li>Correct any issues and reapply</li>
                            <li>Contact us if you believe this is an error</li>
                        </ul>
                        
                        <p>If you have any questions or would like to appeal this decision, please contact us at <strong>edwinidopise@gmail.com</strong></p>
                        
                        <p>Best regards,<br><strong>Faculty of Computing Administration</strong></p>
                    </div>
                </div>
            </body>
        </html>
        """
        
        return await self.send_email(
            user_email,
            "Application Status: Declined",
            html_content
        )
    
    async def send_passcode_regeneration_email(self, user_email: str, user_name: str, new_passcode: str) -> bool:
        """Send new passcode after regeneration"""
        html_content = f"""
        <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px; background-color: #f9f9f9;">
                    <div style="background-color: #003366; color: white; padding: 20px; text-align: center; border-radius: 5px 5px 0 0;">
                        <h2>New Passcode Generated</h2>
                    </div>
                    
                    <div style="padding: 30px; background-color: white; border-radius: 0 0 5px 5px;">
                        <p>Hi <strong>{user_name}</strong>,</p>
                        
                        <p>Your passcode has been regenerated. Your old passcode will no longer work.</p>
                        
                        <div style="background-color: #f0f0f0; padding: 20px; border-left: 4px solid #dc2626; margin: 20px 0;">
                            <p><strong>📋 Your New Login Passcode:</strong></p>
                            <code style="display: block; background-color: #fff; padding: 15px; border-radius: 5px; font-size: 18px; letter-spacing: 2px; text-align: center; font-weight: bold; color: #003366;">
                                {new_passcode}
                            </code>
                        </div>
                        
                        <div style="background-color: #fff3cd; padding: 15px; border-radius: 5px; margin: 20px 0;">
                            <p><strong>⚠️ Important:</strong></p>
                            <ul>
                                <li>Use this new passcode to log in from now on</li>
                                <li>Your old passcode is no longer valid</li>
                                <li>Keep this passcode secure and do not share it</li>
                            </ul>
                        </div>
                        
                        <p>If you did not request a passcode regeneration, please contact us immediately at <strong>edwinidopise@gmail.com</strong></p>
                        
                        <p>Best regards,<br><strong>Faculty of Computing Administration</strong></p>
                    </div>
                </div>
            </body>
        </html>
        """
        
        return await self.send_email(
            user_email,
            "Your New Login Passcode",
            html_content
        )

# Global instance
email_service = EmailService()
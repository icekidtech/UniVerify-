import httpx
import logging
from app.config import settings

logger = logging.getLogger(__name__)

class BrevoEmailService:
    def __init__(self):
        self.api_key = settings.brevo_api_key # type: ignore
        self.sender_email = settings.brevo_sender_email # type: ignore
        self.sender_name = settings.brevo_sender_name # type: ignore
        self.api_url = "https://api.brevo.com/v3/smtp/email"
        self.configured = bool(self.api_key and self.sender_email) # type: ignore
        
        if not self.configured:
            logger.warning(" Brevo API not configured - emails will not be sent")
    
    async def send_email(self, recipient_email: str, subject: str, html_content: str) -> bool:
        """Send email via Brevo API"""
        if not self.configured:
            logger.error("Brevo API not configured")
            return False
        
        payload = { # type: ignore
            "sender": {
                "name": self.sender_name, # type: ignore
                "email": self.sender_email # type: ignore
            },
            "to": [
                {
                    "email": recipient_email
                }
            ],
            "subject": subject,
            "htmlContent": html_content
        }
        
        headers = { # type: ignore
            "accept": "application/json",
            "api-key": self.api_key, # type: ignore
            "content-type": "application/json"
        }
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    self.api_url,
                    json=payload, # type: ignore
                    headers=headers # type: ignore
                )
                
                if response.status_code in [200, 201]:
                    logger.info(f"Email sent to {recipient_email}")
                    print(f"Email successfully sent to {recipient_email}")
                    return True
                else:
                    logger.error(f"Brevo API error: {response.status_code} - {response.text}")
                    print(f"Brevo API error: {response.status_code} - {response.text}")
                    return False
        
        except Exception as e:
            logger.error(f"Email failed to {recipient_email}: {str(e)}")
            print(f"Email error: {str(e)}")
            return False
    
    # ═════════════════════════════════════════════════════════════
    # Student Emails
    # ═════════════════════════════════════════════════════════════
    
    async def send_welcome_email(self, user_email: str, user_name: str, passcode: str) -> bool:
        """Send welcome email with passcode"""
        html_content = f"""
        <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px; background-color: #f9f9f9;">
                    <div style="background-color: #2563eb; color: white; padding: 20px; text-align: center; border-radius: 5px 5px 0 0;">
                        <h2>Welcome to Faculty of Computing!</h2>
                    </div>
                    
                    <div style="padding: 30px; background-color: white; border-radius: 0 0 5px 5px;">
                        <p>Hi <strong>{user_name}</strong>,</p>
                        
                        <p>Thank you for registering with the Faculty of Computing Management System.</p>
                        
                        <p><strong>Your Login Passcode:</strong></p>
                        <div style="background-color: #f0f0f0; padding: 15px; border-radius: 5px; text-align: center; margin: 20px 0;">
                            <p style="font-size: 24px; letter-spacing: 2px; margin: 0;"><code>{passcode}</code></p>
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
                        
                        <p>You can now:</p>
                        <ul>
                            <li>Log in to your account using your passcode</li>
                            <li>Access WhatsApp group links for your department</li>
                            <li>View election information and participate in voting</li>
                            <li>Apply for leadership positions</li>
                        </ul>
                        
                        <p><strong>Next Steps:</strong></p>
                        <ol>
                            <li>Visit our portal and log in</li>
                            <li>Update your profile if needed</li>
                            <li>Join the WhatsApp groups for your department</li>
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
                    <div style="background-color: #dc3545; color: white; padding: 20px; text-align: center; border-radius: 5px 5px 0 0;">
                        <h2>Application Status: Declined</h2>
                    </div>
                    
                    <div style="padding: 30px; background-color: white; border-radius: 0 0 5px 5px;">
                        <p>Hi <strong>{user_name}</strong>,</p>
                        
                        <p>Thank you for applying to join the Faculty of Computing Management System.</p>
                        
                        <p>Unfortunately, your application has been <strong>declined</strong>.</p>
                        
                        <p><strong>Reason:</strong></p>
                        <div style="background-color: #f0f0f0; padding: 15px; border-radius: 5px; margin: 20px 0;">
                            <p>{reason}</p>
                        </div>
                        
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
                    <div style="background-color: #ffc107; color: #333; padding: 20px; text-align: center; border-radius: 5px 5px 0 0;">
                        <h2>🔄 Your Passcode Has Been Regenerated</h2>
                    </div>
                    
                    <div style="padding: 30px; background-color: white; border-radius: 0 0 5px 5px;">
                        <p>Hi <strong>{user_name}</strong>,</p>
                        
                        <p>You requested a new login passcode. Here's your new passcode:</p>
                        
                        <div style="background-color: #f0f0f0; padding: 15px; border-radius: 5px; text-align: center; margin: 20px 0;">
                            <p style="font-size: 24px; letter-spacing: 2px; margin: 0;"><code>{new_passcode}</code></p>
                        </div>
                        
                        <div style="background-color: #ffe6e6; padding: 15px; border-radius: 5px; margin: 20px 0;">
                            <p><strong>⚠️ Security Notice:</strong></p>
                            <ul>
                                <li>This is your NEW passcode - your old one is no longer valid</li>
                                <li>Keep this passcode private and secure</li>
                                <li>Do not share it with anyone</li>
                                <li>If you didn't request this, please contact us immediately</li>
                            </ul>
                        </div>
                        
                        <p>If you have any questions, contact us at <strong>edwinidopise@gmail.com</strong></p>
                        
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
    
    # ═════════════════════════════════════════════════════════════
    # Admin Emails
    # ═════════════════════════════════════════════════════════════
    
    async def send_admin_created_email(
        self,
        admin_email: str,
        admin_name: str,
        admin_role: str,
        admin_password: str,
        admin_passcode: str,
        department: str = None # type: ignore
    ) -> bool:
        """Send new admin account credentials via email"""
        html_content = f"""
        <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px; background-color: #f9f9f9;">
                    <div style="background-color: #2563eb; color: white; padding: 20px; text-align: center; border-radius: 5px 5px 0 0;">
                        <h2>🔐 Admin Account Created</h2>
                    </div>
                    
                    <div style="padding: 30px; background-color: white; border-radius: 0 0 5px 5px;">
                        <p>Hi <strong>{admin_name}</strong>,</p>
                        
                        <p>Congratulations! An admin account has been created for you.</p>
                        
                        <p><strong>Your Admin Credentials:</strong></p>
                        <div style="background-color: #f0f0f0; padding: 15px; border-radius: 5px; margin: 20px 0;">
                            <p><strong>Email:</strong> {admin_email}</p>
                            <p><strong>Password:</strong> {admin_password}</p>
                            <p><strong>Passcode:</strong> {admin_passcode}</p>
                            <p><strong>Role:</strong> {admin_role.title()}</p>
                            {f'<p><strong>Department:</strong> {department}</p>' if department else ''}
                        </div>
                        
                        <p><strong>How to Log In:</strong></p>
                        <ol>
                            <li>Visit the admin portal at <strong>https://yourapp.com/admin/login</strong></li>
                            <li>Enter your email and password</li>
                            <li>You will be logged into the admin dashboard</li>
                        </ol>
                        
                        <p><strong>Your Responsibilities:</strong></p>
                        <ul>
                            <li>Review and approve/reject pending student applications</li>
                            <li>Manage user accounts and access</li>
                            <li>Monitor system activities and audit logs</li>
                            <li>Report any issues or suspicious activities</li>
                        </ul>
                        
                        <div style="background-color: #fff3cd; padding: 15px; border-radius: 5px; margin: 20px 0;">
                            <p><strong>⚠️ Security Notice:</strong></p>
                            <ul>
                                <li>Keep your credentials secure and confidential</li>
                                <li>Do not share your password with anyone</li>
                                <li>Change your password on first login</li>
                                <li>Enable two-factor authentication if available</li>
                            </ul>
                        </div>
                        
                        <p>If you have any questions, contact us at <strong>edwinidopise@gmail.com</strong></p>
                        
                        <p>Best regards,<br><strong>Faculty of Computing Administration</strong></p>
                    </div>
                </div>
            </body>
        </html>
        """
        
        return await self.send_email(
            admin_email,
            "🔐 Your Admin Account Credentials",
            html_content
        )

# Global instance
brevo_email_service = BrevoEmailService()
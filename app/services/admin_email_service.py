import aiosmtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.config import settings

logger = logging.getLogger(__name__)

class AdminEmailService:
    def __init__(self):
        self.sender_email = settings.gmail_address
        self.sender_password = settings.gmail_app_password
        self.sender_name = settings.system_email_name
        self.configured = bool(self.sender_email and self.sender_password)
    
    async def send_email(
        self,
        recipient_email: str,
        subject: str,
        html_content: str
    ) -> bool:
        """Send HTML email via Gmail SMTP"""
        if not self.configured:
            logger.error("Email service not configured")
            return False
        
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = f"{self.sender_name} <{self.sender_email}>"
            msg["To"] = recipient_email
            
            part = MIMEText(html_content, "html")
            msg.attach(part)
            
            async with aiosmtplib.SMTP(hostname="smtp.gmail.com", port=587) as smtp:
                await smtp.login(self.sender_email, self.sender_password) # type: ignore
                await smtp.sendmail(self.sender_email, recipient_email, msg.as_string()) # type: ignore
            
            logger.info(f"✅ Admin email sent to {recipient_email}: {subject}")
            return True
        
        except Exception as e:
            logger.error(f"❌ Admin email failed to {recipient_email}: {str(e)}")
            return False
    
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
        role_display = "Super Admin" if admin_role == "super_admin" else "Regular Admin"
        
        html_content = f"""
        <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px; background-color: #f9f9f9;">
                    <div style="background-color: #003366; color: white; padding: 20px; text-align: center; border-radius: 5px 5px 0 0;">
                        <h2>Admin Account Created</h2>
                    </div>
                    
                    <div style="padding: 30px; background-color: white; border-radius: 0 0 5px 5px;">
                        <p>Hi <strong>{admin_name}</strong>,</p>
                        
                        <p>Congratulations! Your admin account has been successfully created in the Faculty of Computing Student Management System.</p>
                        
                        <div style="background-color: #e3f2fd; padding: 20px; border-radius: 5px; margin: 20px 0; border-left: 4px solid #003366;">
                            <p><strong>Your Admin Account Details:</strong></p>
                            <table style="width: 100%; border-collapse: collapse;">
                                <tr>
                                    <td style="padding: 10px; border-bottom: 1px solid #ddd;"><strong>Email:</strong></td>
                                    <td style="padding: 10px; border-bottom: 1px solid #ddd;"><code style="background: #f0f0f0; padding: 5px; border-radius: 3px;">{admin_email}</code></td>
                                </tr>
                                <tr>
                                    <td style="padding: 10px; border-bottom: 1px solid #ddd;"><strong>Role:</strong></td>
                                    <td style="padding: 10px; border-bottom: 1px solid #ddd;"><strong>{role_display}</strong></td>
                                </tr>
                                {f'<tr><td style="padding: 10px; border-bottom: 1px solid #ddd;"><strong>Department:</strong></td><td style="padding: 10px; border-bottom: 1px solid #ddd;">{department}</td></tr>' if department else ''}
                                <tr>
                                    <td style="padding: 10px; border-bottom: 1px solid #ddd;"><strong>Passcode:</strong></td>
                                    <td style="padding: 10px; border-bottom: 1px solid #ddd;"><code style="background: #fff3cd; padding: 8px; border-radius: 3px; font-size: 16px; font-weight: bold; letter-spacing: 1px;">{admin_passcode}</code></td>
                                </tr>
                                <tr>
                                    <td style="padding: 10px;"><strong>Password:</strong></td>
                                    <td style="padding: 10px;"><code style="background: #fff3cd; padding: 8px; border-radius: 3px; font-size: 14px;">{admin_password}</code></td>
                                </tr>
                            </table>
                        </div>
                        
                        <div style="background-color: #fff3cd; padding: 15px; border-radius: 5px; margin: 20px 0; border-left: 4px solid #ffc107;">
                            <p><strong>⚠️ Important Security Notes:</strong></p>
                            <ul style="margin: 10px 0; padding-left: 20px;">
                                <li>Keep your password and passcode secure and confidential</li>
                                <li>Do not share your login credentials with anyone</li>
                                <li>Change your password after your first login</li>
                                <li>If you suspect unauthorized access, contact support immediately</li>
                            </ul>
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
                        
                        <p>If you have any questions or encounter any issues, please contact the system administrator at <strong>support@faculty.edu</strong></p>
                        
                        <p>Welcome to the Faculty of Computing Administration Team!<br><strong>Faculty of Computing Administration</strong></p>
                    </div>
                </div>
            </body>
        </html>
        """
        
        return await self.send_email(
            admin_email,
            f"Admin Account Created - {role_display}",
            html_content
        )

# Global instance
admin_email_service = AdminEmailService()
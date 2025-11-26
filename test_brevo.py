import asyncio
import aiosmtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os

async def test_brevo():
    sender_email = os.getenv("GMAIL_ADDRESS")
    sender_password = os.getenv("GMAIL_APP_PASSWORD")
    
    print(f"Testing Brevo SMTP...")
    print(f"Email: {sender_email}")
    print(f"Password: {'*' * len(sender_password) if sender_password else 'NOT SET'}")
    
    msg = MIMEMultipart("alternative")
    msg["Subject"] = "Test Email"
    msg["From"] = f"Test <{sender_email}>"
    msg["To"] = sender_email # type: ignore
    
    part = MIMEText("<h1>Test Email</h1><p>If you see this, it works!</p>", "html")
    msg.attach(part)
    
    try:
        print("Connecting to smtp-relay.brevo.com:587...")
        async with aiosmtplib.SMTP(
            hostname="smtp-relay.brevo.com",
            port=587,
            timeout=60
        ) as smtp:
            print("✓ Connected")
            await smtp.starttls()
            print("✓ STARTTLS successful")
            await smtp.login(sender_email, sender_password) # type: ignore
            print("✓ Login successful")
            await smtp.sendmail(sender_email, sender_email, msg.as_string()) # type: ignore
            print("✓ Email sent successfully!")
            return True
    except Exception as e:
        print(f"✗ Error: {type(e).__name__}: {str(e)}")
        return False

# Run test
if __name__ == "__main__":
    result = asyncio.run(test_brevo())
    exit(0 if result else 1)
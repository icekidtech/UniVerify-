# UniVerify Quick Start Guide

**For New Developers & Maintainers**

---

## 1. Initial Setup

### Clone Repository
```bash
git clone https://github.com/icekidtech/UniVerify.git
cd UniVerify
```

### Create Virtual Environment
```bash
python -m venv venv

# Activate venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows
```

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Configure Environment

Create `.env` file in project root:
```env
# Core
SECRET_KEY=secret-key
JWT_SECRET_KEY=jwt-secret-key

# Admin
SUPER_ADMIN_EMAIL=admin-email
SUPER_ADMIN_PASSWORD=admin-password
SUPER_ADMIN_NAME=admin-username

# Database
DATABASE_URL=postgresql://user:password@host:port/dbname

# Supabase
SUPABASE_URL=https://rqlgwfwoxasylatkurwi.supabase.co
SUPABASE_ANON_KEY=<your_anon_key>
SUPABASE_SERVICE_ROLE_KEY=<your_service_key>

# Cloudinary
CLOUDINARY_CLOUD_NAME=dwijdot84u
CLOUDINARY_API_KEY=<your_api_key>
CLOUDINARY_API_SECRET=<your_api_secret>

# Gmail
GMAIL_ADDRESS=your-email@gmail.com
GMAIL_APP_PASSWORD=<your_app_password>
SYSTEM_EMAIL_NAME=Faculty of Computing
```

---

## 2. Running Locally

### Start Development Server
```bash
python run.py
```

Server runs on `http://127.0.0.1:8000`

### Access Points

| Page | URL | Role |
|------|-----|------|
| Student Registration | http://localhost:8000/register | Public |
| Student Dashboard | http://localhost:8000/dashboard | Student |
| Student Settings | http://localhost:8000/settings | Student |
| Admin Login | http://localhost:8000/admin/login | Public |
| Admin Dashboard | http://localhost:8000/admin/dashboard | Admin |
| Admin Requests | http://localhost:8000/admin/requests | Admin |
| Admin Users | http://localhost:8000/admin/users | Admin |
| Admin Groups | http://localhost:8000/admin/manage-groups | Admin |

---

## 3. Key Files & Directories

### Project Structure
```
UniVerify/
├── app/
│   ├── main.py              # FastAPI application & routes
│   ├── config.py            # Environment configuration
│   ├── models/
│   │   └── models.py        # SQLModel database models
│   ├── services/
│   │   ├── email_service.py           # Student email notifications
│   │   ├── admin_email_service.py     # Admin email notifications
│   │   └── cloudinary_storage.py      # Photo upload service
│   └── utils/
│       └── utils.py         # Helper functions
├── templates/
│   ├── student_base.html    # Student base layout
│   ├── dashboard.html       # Student dashboard
│   ├── register.html        # Registration form
│   ├── settings.html        # Student settings
│   ├── admin/
│   │   ├── base_admin.html           # Admin base layout
│   │   ├── dashboard.html            # Admin dashboard
│   │   ├── manage_admins.html        # Admin management
│   │   ├── users_request.html        # Pending requests
│   │   └── user_detail.html          # User detail view
│   └── components/
│       └── community_rules.html      # Community guidelines component
├── static/
│   ├── css/
│   │   ├── global.css               # Global styles
│   │   ├── admin_dashboard.css      # Admin dashboard styles
│   │   ├── student_dashboard.css    # Student styles
│   │   ├── community_rules.css      # Guidelines styles
│   │   └── ...
│   ├── js/
│   │   ├── admin-base.js            # Admin JS
│   │   ├── student-base.js          # Student JS
│   │   └── ...
│   └── images/
│       └── FOCOSA_LOGO-removebg-preview.png
├── requirements.txt         # Python dependencies
├── run.py                   # Development entry point
└── PROJECT_COMPLETION_SUMMARY.md  # Full documentation
```

---

## 4. Common Tasks

### Add a New Email Template

1. Add method to `app/services/email_service.py` or `admin_email_service.py`:
```python
async def send_custom_email(self, email: str, name: str, custom_data: str) -> bool:
    html_content = f"""
    <html>
        <body>
            <p>Hi {name},</p>
            <p>{custom_data}</p>
        </body>
    </html>
    """
    return await self.send_email(email, "Subject Line", html_content)
```

2. Call from endpoint:
```python
await email_service.send_custom_email(user.email, user.name, data)
```

### Add a New Admin Role

1. Update `Admin` model in `models.py`:
```python
role: str  # Change to Enum if needed
# Role options: "super_admin", "admin", "department_head", etc.
```

2. Add permission checks in endpoints:
```python
if current_admin.role not in ["super_admin", "department_head"]:
    raise HTTPException(status_code=403)
```

### Add a New Database Table

1. Define model in `app/models/models.py`:
```python
class NewModel(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    # ... other fields
```

2. Create migration and update database
3. Add corresponding routes in `app/main.py`

### Deploy to Production

1. Test locally thoroughly
2. Commit changes:
```bash
git add .
git commit -m "Feature: Description of changes"
```

3. Push to main branch:
```bash
git push origin main
```

4. Render automatically deploys on push
5. Monitor deployment in Render dashboard

---

## 5. Troubleshooting

### Email Not Sending
- Check Gmail app password in `.env`
- Verify 2FA is enabled on Gmail account
- Check logs for auth errors
- Ensure recipient email is correct

### Photos Not Uploading
- Verify Cloudinary credentials in `.env`
- Check file size (max 2MB)
- Verify file format (PNG, JPEG)
- Check Cloudinary account quota

### Dashboard Stats Empty
- Verify database connection
- Check if students exist in database
- Review template syntax in `dashboard.html`
- Check browser console for errors

### Mobile Navigation Issues
- Clear browser cache (Ctrl+Shift+Delete)
- Check CSS media queries
- Test in different browsers
- Verify viewport meta tag present

### Database Connection Errors
- Verify DATABASE_URL in `.env`
- Check network connectivity
- Ensure Supabase database is active
- Test connection string locally

---

## 6. Important URLs & Credentials

### Live Site
- **URL**: https://univerify.onrender.com
- **Admin Portal**: https://univerify.onrender.com/admin/login

### Services
- **Cloudinary**: https://cloudinary.com/console
- **Supabase**: https://app.supabase.com/projects
- **Gmail**: https://myaccount.google.com/apppasswords

### Test Accounts

**Super Admin**:
- Email: admin@024series.com
- Password: (See `.env` SUPER_ADMIN_PASSWORD)

**Test Student**:
- Email: Any valid Gmail
- Reg Number: 24/CO/CY/347000
- Password: (Passcode from registration)

---

## 7. Development Workflow

### Before Starting Work
1. Pull latest changes: `git pull`
2. Create feature branch: `git checkout -b feature/your-feature`
3. Activate venv: `source venv/bin/activate`

### During Development
1. Make incremental commits
2. Test features locally
3. Check console for errors
4. Test on mobile if UI changes
5. Write clear commit messages

### Before Push
1. Run full test: `python run.py`
2. Clear browser cache
3. Test in incognito/private mode
4. Review all changes: `git diff`
5. Commit: `git commit -m "..."`
6. Push: `git push origin feature-name`

### Create Pull Request
1. Go to GitHub repository
2. Create PR from your branch to main
3. Add description and screenshots
4. Request review from maintainers
5. Address feedback if needed
6. Merge after approval

---

## 8. Code Standards

### Naming Conventions
- **Functions**: `snake_case` (e.g., `send_email`)
- **Classes**: `PascalCase` (e.g., `EmailService`)
- **Constants**: `UPPER_SNAKE_CASE` (e.g., `MAX_FILE_SIZE`)
- **Variables**: `snake_case` (e.g., `user_email`)

### File Organization
- Keep files under 500 lines when possible
- Group related functions together
- Add docstrings to complex functions
- Use type hints for function parameters

### Error Handling
```python
try:
    # Code
except SpecificException as e:
    logger.error(f"Description: {str(e)}")
    return {"error": "User-friendly message"}
```

### Logging
```python
logger.info(f"✅ Operation successful: {details}")
logger.warning(f"⚠️ Warning: {details}")
logger.error(f"❌ Error: {details}")
```

---

## 9. Documentation

When making significant changes:
1. Update this guide if setup changes
2. Update `PROJECT_COMPLETION_SUMMARY.md` for feature additions
3. Add code comments for complex logic
4. Document new environment variables

---

## 10. Support

**Issues?** Check:
1. Render logs: https://dashboard.render.com
2. Terminal output for stack traces
3. Browser DevTools console
4. This guide's Troubleshooting section

**Contact Project Maintainer**: Icekid (edwinidopise@gmail.com.com)

---

**Last Updated**: November 24, 2025

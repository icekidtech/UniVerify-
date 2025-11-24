# UniVerify

**UniVerify** is a comprehensive student management system for the Faculty of Computing. It enables students to register, receive verification, and join departmental WhatsApp groups with secure admin oversight and automated email notifications.

## Overview

UniVerify is built as a secure, scalable web portal for verifying and onboarding students into the '024 Series WhatsApp Community. It ensures only verified students join departmental and general groups, replacing insecure forms with a custom Python-based system featuring persistent image storage, automated notifications, and complete audit logging.

**Current Status**: ✅ Production Ready (Beta Phase)  
**Live Site**: https://univerify.onrender.com

## Core Features

### Student Portal
- **Registration & Verification**: Email validation, photo upload to Cloudinary, automatic series assignment
- **Duplicate Detection**: Fuzzy name matching to prevent duplicate registrations
- **Secure Authentication**: Email + Registration Number + Passcode (3-factor)
- **Dashboard**: Status tracking, WhatsApp group access, community guidelines
- **Settings Management**: Profile updates, passcode regeneration, account management
- **Photo Management**: Upload, view, and manage registration photos

### Admin Dashboard
- **Registration Management**: Review pending applications, approve/reject with reasons
- **User Management**: View all users, manage status, delete accounts
- **Admin Controls**: Create admins from students, manage admin accounts
- **WhatsApp Groups**: Create and assign group links to series/departments
- **Statistics**: Real-time dashboard with student counts and approval metrics
- **Audit Logging**: Complete tracking of all admin actions
- **Department Filtering**: Regular admins see only their department data

### Email Notifications
- **Welcome Emails**: Automatic passcode delivery to new registrants
- **Approval/Rejection**: Notify students of application decisions
- **Passcode Management**: Email new passcodes when regenerated
- **Admin Notifications**: Account creation, deactivation, reactivation, deletion emails
- **HTML Formatting**: Professional, branded email templates

## Tech Stack

- **Backend**: FastAPI 0.109.0 + Uvicorn + Gunicorn
- **Frontend**: Jinja2 Templates + Bootstrap + Custom CSS + HTMX
- **Database**: PostgreSQL (Supabase) + SQLModel ORM
- **Authentication**: JWT tokens with Bcrypt hashing
- **Image Storage**: Cloudinary (25GB free/month, auto-optimization)
- **Email Service**: Gmail SMTP with aiosmtplib (async)
- **Deployment**: Render (Free Tier)
- **File Storage**: Cloud-based (Cloudinary)

## Setup & Getting Started

### Quick Start

1. **Clone Repository**:
   ```bash
   git clone https://github.com/icekidtech/UniVerify.git
   cd UniVerify
   ```

2. **Create Virtual Environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   venv\Scripts\activate     # Windows
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure Environment** (`.env` file):
   ```env
   SECRET_KEY=your-secret-key
   JWT_SECRET_KEY=your-jwt-key
   DATABASE_URL=postgresql://user:password@host/db
   CLOUDINARY_CLOUD_NAME=your-cloud-name
   CLOUDINARY_API_KEY=your-api-key
   CLOUDINARY_API_SECRET=your-api-secret
   GMAIL_ADDRESS=your-email@gmail.com
   GMAIL_APP_PASSWORD=your-app-password
   ```

5. **Run Development Server**:
   ```bash
   python run.py
   ```

6. **Access Application**:
   - Student: http://localhost:8000/register
   - Admin: http://localhost:8000/admin/login

### For Complete Setup & Development Guide
See **[DEVELOPER_QUICK_START.md](DEVELOPER_QUICK_START.md)** for:
- Detailed environment configuration
- All access points and URLs
- Common development tasks
- Troubleshooting guide
- Development workflow & Git process
- Code standards and best practices

### For Comprehensive Project Documentation
See **[PROJECT_COMPLETION_SUMMARY.md](PROJECT_COMPLETION_SUMMARY.md)** for:
- Complete feature implementations
- Database schema and structure
- Email notification workflows
- Security architecture
- Mobile responsiveness details
- Deployment configuration
- Known issues & solutions
- Future enhancement roadmap

## Key Endpoints

### Student Routes
- `POST /register` - Student registration
- `POST /login` - Student login
- `GET /dashboard` - Student dashboard
- `GET /settings` - Student settings
- `POST /settings/regenerate-passcode` - Generate new passcode

### Admin Routes
- `GET /admin/login` - Admin login page
- `POST /admin/login` - Admin authentication
- `GET /admin/dashboard` - Admin dashboard with stats
- `GET /admin/requests` - Pending approval requests
- `GET /admin/users` - All registered users
- `POST /admin/requests/{student_id}/approve` - Approve student
- `POST /admin/requests/{student_id}/reject` - Reject student
- `GET /admin/manage-admins` - Admin management
- `POST /admin/create-from-student` - Create admin from student
- `POST /admin/manage-groups` - WhatsApp group management

## Features Implemented

### Phase 1: Core System ✅
- Student registration with photo upload
- Admin approval/rejection workflow
- Email notifications for all events
- WhatsApp group link management
- Mobile-responsive design

### Phase 2: Admin Features ✅
- Multi-role admin system (super admin, regular admin)
- Admin creation from students
- Admin deactivation/reactivation
- Admin deletion with appeal options
- Audit logging for all actions
- Department-based access control

### Phase 3: Community & UX ✅
- Community guidelines (Do's & Don'ts)
- Mobile navigation optimization
- User detail pages
- Settings management
- Passcode regeneration

## Architecture Highlights

### Security
- JWT-based authentication with token expiry
- Bcrypt password hashing
- Input validation on all endpoints
- Role-based access control (RBAC)
- Environment variable management for secrets
- HTTPS enforcement in production

### Scalability
- Async email delivery (non-blocking)
- Connection pooling for database
- Cloud image storage (Cloudinary CDN)
- Stateless API design
- Easy horizontal scaling on Render

### Database
- PostgreSQL with Supabase
- SQLModel for type-safe ORM
- Comprehensive audit logging
- Transaction support
- Connection pooling

## Deployment

### Production Environment
- **Platform**: Render (Free Tier)
- **URL**: https://univerify.onrender.com
- **Database**: Supabase PostgreSQL
- **Image Storage**: Cloudinary
- **Email Service**: Gmail SMTP

### Deployment Steps
```bash
# Commit changes
git add .
git commit -m "Feature: description"

# Push to main branch
git push origin main

# Render automatically deploys
# Monitor at: https://dashboard.render.com
```

## Testing

### Tested Scenarios ✅
- Student registration with photo upload
- Admin approval/rejection workflow
- Email delivery for all notification types
- Mobile responsiveness (desktop, tablet, mobile)
- Community guidelines display
- Admin account creation and management
- Passcode regeneration
- WhatsApp group access

### Test Credentials
- **Admin Email**: admin@024series.com
- **Test Registration Number**: 24/CO/CY/347000
- **Test Department**: Cyber Security

## Troubleshooting

For common issues and solutions, refer to:
- **DEVELOPER_QUICK_START.md** → Troubleshooting section
- **PROJECT_COMPLETION_SUMMARY.md** → Known Issues & Solutions

### Quick Fixes
| Issue | Solution |
|-------|----------|
| Emails not sending | Check Gmail app password & 2FA |
| Photos not uploading | Verify Cloudinary credentials |
| Dashboard empty | Check database connection |
| Mobile nav broken | Clear cache & test in incognito |
| DB connection failed | Verify DATABASE_URL in .env |

## File Structure

```
UniVerify/
├── app/main.py                          # FastAPI application
├── app/config.py                        # Environment configuration
├── app/models/models.py                 # Database models
├── app/services/
│   ├── email_service.py                # Student email notifications
│   ├── admin_email_service.py          # Admin email notifications
│   └── cloudinary_storage.py           # Photo upload service
├── templates/                           # Jinja2 templates
├── static/css/                          # Stylesheets
├── static/js/                           # JavaScript files
├── requirements.txt                     # Python dependencies
├── run.py                               # Development server entry point
├── PROJECT_COMPLETION_SUMMARY.md       # Full documentation
└── DEVELOPER_QUICK_START.md            # Developer guide
```

## Contributing

### Development Workflow
1. Create feature branch: `git checkout -b feature/your-feature`
2. Make changes and test locally
3. Commit with clear messages: `git commit -m "Feature: description"`
4. Push to branch: `git push origin feature/your-feature`
5. Create Pull Request on GitHub
6. Request review and address feedback

### Code Standards
- Use `snake_case` for functions/variables
- Use `PascalCase` for classes
- Add docstrings to complex functions
- Include type hints in function signatures
- Write meaningful commit messages

For detailed guidelines, see **DEVELOPER_QUICK_START.md** → Code Standards section.

## Support & Contact

**Project Manager**: Icekid (Super Admin)  
**Email**: edwinidopise@gmail.com  
**GitHub**: https://github.com/icekidtech/UniVerify

For technical issues:
1. Check the troubleshooting guides
2. Review Render deployment logs
3. Contact the development team

## Documentation

- **[PROJECT_COMPLETION_SUMMARY.md](PROJECT_COMPLETION_SUMMARY.md)** - Comprehensive project documentation with all features, technical details, and architecture
- **[DEVELOPER_QUICK_START.md](DEVELOPER_QUICK_START.md)** - Quick reference guide for developers with setup, common tasks, and workflows

## License

Prepared by Idopise Udoh, Director of Software, '024 Series.

## Acknowledgments

- Faculty of Computing
- '024 Series Community
- All contributors and testers

---

**Version**: 1.0.2  
**Last Updated**: November 24, 2025  
**Status**: ✅ Production Ready (Beta Phase)

**#024 | #UniVerify | #FacultyOfComputing**
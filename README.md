# Department-of-Geology-University-of-Jos

A website created as a digital window to the Department of Geology, University of Jos, featuring both a static frontend and a CMS backend for content management.

## Repository Structure

```
Department-of-Geology-University-of-Jos/
├── README.md                          # This file
├── backend/                           # FastAPI CMS Backend
│   ├── app.py                         # FastAPI application with SQLite, auth, CRUD
│   ├── database.db                    # SQLite database (auto-created on first run)
│   ├── .gitignore                     # Environment, cache, and DB exclusions
│   ├── static/                        # Static assets directory
│   └── templates/                     # Jinja2 HTML templates
│       ├── login.html                 # Admin login page
│       └── dashboard.html             # Admin dashboard UI
├── Unijos Geology Department Website/ # Static website frontend
│   ├── index.html                     # Main website (HTML5, CSS3, responsive)
│   ├── style.css                      # Styles with responsive grid/layout
│   ├── script.js                      # Year auto-update script
│   └── photos/                        # Department images
│       ├── hero.jpg                   # Hero background image (367KB)
│       ├── logo.png                   # Department logo (63KB)
│       └── hod-placeholder.webp      # HOD placeholder image
└── .git/                              # Git version control
```

## Backend CMS (FastAPI)

The backend provides a complete Content Management System for administrators to manage website content.

### Features

- **Admin Authentication** - Session-based login with bcrypt-hashed passwords
- **Announcements CRUD** - Create, edit, delete department announcements
- **Gallery Management** - Upload, edit, delete gallery images
- **Site Settings** - Update key-value pairs (descriptions, contact info, etc.)
- **Published Content Filtering** - Public endpoints only return `is_published=True` items
- **Secure Sessions** - Signed cookies with SHA-256 HMAC verification

### Installation

```bash
# 1. Install dependencies
pip install fastapi uvicorn sqlalchemy passlib[bcrypt]

# 2. Start the server
cd backend
python3 app.py

# 3. Visit http://localhost:8000/admin/login
#    Default credentials: admin / admin123
```

### API Endpoints

| Endpoint | Auth | Description |
|---|---|---|
| `POST /admin/login` | None | Authenticate, set cookie, redirect to dashboard |
| `GET /admin/login` | None | Serve login HTML page |
| `GET /admin/logout` | None | Clear cookie, redirect to login |
| `GET /admin/dashboard` | Required | HTML dashboard UI |
| `GET /api/announcements` | Optional | Published announcements only |
| `POST /api/announcements` | Required | Create announcement |
| `PUT /api/announcements/{id}` | Required | Update announcement |
| `DELETE /api/announcements/{id}` | Required | Delete announcement |
| `GET /api/gallery` | Optional | Published gallery images only |
| `POST /api/gallery` | Required | Add gallery image |
| `PUT /api/gallery/{id}` | Required | Update gallery image |
| `DELETE /api/gallery/{id}` | Required | Delete gallery image |
| `GET /api/settings/{key}` | Optional | Get site setting |
| `POST /api/settings/{key}` | Required | Update/create site setting |

### Configuration

Environment variables (`.env` or system):

- `ADMIN_SECRET_KEY` - Secret for signing session cookies (default: `unijos-cms-secret-key-change-in-production`)
- `DATABASE_URL` - SQLite path (default: `sqlite://///home/kingm/Desktop/Coding/Caleb/Department-of-Geology-University-of-Jos/backend/database.db`)

### Testing

All API endpoints verified via curl:

```bash
# Login
curl -c cookies.txt -X POST http://localhost:8000/admin/login \
  -F "username=admin" -F "password=admin123"

# Create announcement (authenticated)
curl -b cookies.txt -X POST http://localhost:8000/api/announcements \
  -F "title=New Research" -F "content=..."

# List published announcements (public)
curl http://localhost:8000/api/announcements

# Logout
curl -b cookies.txt http://localhost:8000/admin/logout
```

## Frontend Website

The static website at `Unijos Geology Department Website/` is a responsive HTML5/CSS3 site built with:

- Hero section with department logo and motto
- About/HOD welcome section
- Academic programmes (B.Sc., PGD, M.Sc. specializations)
- Research areas
- Facility descriptions
- Photo gallery
- Contact form
- Footer with developer credit

The site uses CSS grid/clamp() for responsive design, working from 1920px down to 480px mobile width.

## Developer

Designed and Developed by **Caleb Olomu**.
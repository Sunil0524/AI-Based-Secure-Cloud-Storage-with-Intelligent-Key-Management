# AI-Based Secure Cloud Storage with Intelligent Key Management

> **SWE3004 – Software Design and Development Project**
> 22MIS0326 – Nikam Sunil Rambhau | VIT, Fall Semester 2026-2027
> Guide: Dr. Karthikeyan D

---

## 📋 Project Overview

A prototype secure cloud-storage system that combines **AES-256-GCM encryption**, **Isolation Forest anomaly detection**, and **automated key rotation** to provide proactive security for stored files.

When suspicious user behaviour is detected (unusual access patterns, abnormal key usage, etc.), the system automatically:
1. Generates a security alert
2. Revokes suspicious access (suspends the user)
3. Rotates all affected encryption keys
4. Re-encrypts files with new keys

Authorized users can continue accessing their data seamlessly after the security response.

---

## ✨ Features

### Core Security
- **AES-256-GCM Encryption** – All files encrypted before storage with authenticated encryption
- **Intelligent Key Management** – Key lifecycle: generation → storage → rotation → revocation
- **Automated Key Rotation** – Keys automatically rotated when threats are detected
- **Master Key Protection** – Encryption keys stored in DB are themselves encrypted with a master key

### AI-Based Monitoring
- **Activity Monitoring** – Every user action (login, upload, download, key access) is logged
- **Feature Extraction** – Access frequency, key usage, failed logins, unique IPs, request rate, time-of-day
- **Isolation Forest Model** – Unsupervised anomaly detection trained on user behaviour data
- **Real-time Scoring** – Each action scored for anomaly likelihood

### Automated Response
- **Threat Classification** – Anomaly scores mapped to severity levels (Critical/High/Medium/Low)
- **Access Revocation** – Suspicious users automatically suspended
- **Key Rotation** – Compromised keys rotated with automatic file re-encryption
- **Security Alerts** – Full alert lifecycle with acknowledge/resolve actions

### User Management
- **JWT Authentication** – Secure, stateless token-based auth
- **Role-Based Access** – User and Admin roles
- **Admin Panel** – User management, system statistics, alert management

### UI/UX
- **Modern Dark Theme** – Cybersecurity-themed interface
- **Responsive Design** – Works on desktop and mobile
- **Real-time Dashboard** – Stats, anomaly gauge, recent activity
- **File Management** – Drag-and-drop upload with encryption status

---

## 🛠️ Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Backend | Python 3.12 + Flask 3.1 | REST API server |
| Database | SQLite (via SQLAlchemy ORM) | Data persistence |
| ML | scikit-learn (Isolation Forest) | Anomaly detection |
| Encryption | PyCryptodome (AES-256-GCM) | File & key encryption |
| Auth | PyJWT | JSON Web Token authentication |
| Frontend | Vanilla HTML/CSS/JS (SPA) | User interface |
| Font | Inter (Google Fonts) | Typography |

---

## 📁 Project Structure

```
Capstone/
├── backend/
│   ├── app.py                    # Flask application entry point
│   ├── config.py                 # Configuration from environment variables
│   ├── models.py                 # SQLAlchemy database models
│   ├── seed.py                   # Demo data seeder for ML training
│   ├── requirements.txt          # Python dependencies
│   ├── .env.example              # Environment variable template
│   │
│   ├── routes/
│   │   ├── auth.py               # Register, login, logout, profile
│   │   ├── files.py              # Upload, list, download, delete
│   │   ├── keys.py               # Key listing, rotation, history
│   │   ├── monitoring.py         # Activity logs, anomaly analysis, dashboard
│   │   ├── alerts.py             # Security alert management
│   │   └── admin.py              # User management, system stats
│   │
│   ├── services/
│   │   ├── encryption_service.py # AES-256-GCM encrypt/decrypt
│   │   ├── key_management_service.py # Key lifecycle operations
│   │   ├── activity_monitor.py   # Activity logging
│   │   ├── anomaly_detector.py   # Isolation Forest ML engine
│   │   └── security_manager.py   # Automated threat response
│   │
│   ├── utils/
│   │   ├── jwt_helper.py         # JWT token operations
│   │   └── decorators.py         # Auth decorators
│   │
│   ├── static/
│   │   ├── index.html            # SPA entry point
│   │   ├── css/style.css         # Complete design system
│   │   └── js/
│   │       ├── api.js            # API client layer
│   │       ├── app.js            # SPA router, auth pages, dashboard
│   │       └── pages.js          # Files, keys, monitoring, alerts, admin
│   │
│   └── uploads/                  # Encrypted file storage (auto-created)
│
├── README.md
└── IMPLEMENTATION_NOTES.md
```

---

## 🚀 Installation & Setup

### Prerequisites
- **Python 3.10+** (tested with 3.12)

### Steps

1. **Clone or open the project folder**
   ```bash
   cd Capstone
   ```

2. **Install Python dependencies**
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

3. **Configure environment variables**
   ```powershell
   Copy-Item .env.example .env
   ```
   Replace the placeholder secrets in `.env` with unique, randomly generated values.
   Never commit `.env`; it is excluded by `.gitignore`.

4. **Seed the database with demo data** (optional but recommended)
   ```bash
   python seed.py
   ```
   This creates:
   - 5 demo users + 1 admin user
   - Sample encrypted files
   - 400 activity logs (350 normal + 50 suspicious)
   - Trained Isolation Forest model

5. **Run the application**
   ```bash
   python app.py
   ```

6. **Open in browser**
   ```
   http://localhost:5000
   ```

---

## 👤 Default Accounts

| Role | Email | Password |
|------|-------|----------|
| **Admin** | admin@cloudstorage.com | admin123 |
| User | alice@example.com | password123 |
| User | bob@example.com | password123 |
| User | charlie@example.com | password123 |

*(Demo users created by `python seed.py`)*

---

## 🔌 API Endpoints

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register` | Register new user |
| POST | `/api/auth/login` | Login (returns JWT) |
| GET | `/api/auth/me` | Current user profile |
| POST | `/api/auth/logout` | Logout (blacklist token) |

### Files
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/files/upload` | Upload & encrypt file |
| GET | `/api/files` | List user's files |
| GET | `/api/files/:id/download` | Decrypt & download |
| DELETE | `/api/files/:id` | Delete file |

### Encryption Keys
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/keys` | List encryption keys |
| POST | `/api/keys/:id/rotate` | Rotate a key |
| GET | `/api/keys/:id/history` | Key version history |

### Monitoring
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/monitoring/activity` | Activity logs |
| GET | `/api/monitoring/anomalies` | Anomaly summary |
| POST | `/api/monitoring/analyze` | Train ML model (admin) |
| GET | `/api/monitoring/dashboard` | Dashboard stats |

### Alerts
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/alerts` | List security alerts |
| PATCH | `/api/alerts/:id` | Acknowledge/resolve |

### Admin
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/admin/users` | List all users |
| PATCH | `/api/admin/users/:id/status` | Change user status |
| GET | `/api/admin/stats` | System statistics |

---

## 🧪 Testing

### Quick Verification
1. Start the server: `python app.py`
2. Open `http://localhost:5000`
3. Login as admin (admin@cloudstorage.com / admin123)
4. Check the Dashboard for stats and anomaly detection status
5. Upload a file → verify it appears encrypted
6. Download the file → verify it decrypts correctly
7. Go to Monitoring → Click "Train Model" to train the Isolation Forest
8. Go to Keys → Try rotating a key
9. Go to Alerts → Review security alerts
10. Go to Admin → Manage users

### Testing Anomaly Detection
1. Login as admin and navigate to Monitoring
2. Click "Train / Retrain Model" to train on seeded data
3. The model will identify the 50 suspicious entries as anomalies
4. Check the Alerts page for auto-generated security alerts

---

## 📝 Important Notes

- **Database**: SQLite file at `backend/cloud_storage.db` (auto-created)
- **Encrypted files**: Stored in `backend/uploads/` directory
- **File format**: `nonce (16B) || tag (16B) || ciphertext`
- **Keys in DB**: Encrypted with master key (AES-256-GCM)
- **JWT expiry**: 1 hour (configurable in config.py)
- **Max file size**: 50 MB (configurable via .env)

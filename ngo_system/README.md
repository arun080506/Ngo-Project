# 🌿 Hope Foundation — NGO Financial Management System

A complete, production-ready Django web application for managing NGO donations, fund allocations, project budgeting, and audit compliance with full RBAC.

---

## 🚀 Quick Setup

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run Migrations
```bash
python manage.py makemigrations accounts
python manage.py makemigrations donations
python manage.py makemigrations
python manage.py migrate
```

### 3. Seed Demo Data
```bash
python manage.py seed_demo_data
```

### 4. Start Server
```bash
python manage.py runserver
```

### 5. Open Browser
- **Home / Transparency Dashboard:** http://localhost:8000/
- **Donor Portal Login:** http://localhost:8000/accounts/login/donor/
- **NGO Staff Login:** http://localhost:8000/accounts/login/ngo/
- **Django Admin:** http://localhost:8000/admin/

---

## 🔐 Demo Login Credentials

| Role | Username | Password | Access |
|------|----------|----------|--------|
| **Admin** | `admin` | `admin123` | Full system access |
| **Finance Manager** | `finance` | `finance123` | Approve allocations & expenses |
| **Project Manager** | `projectmgr` | `project123` | Manage project expenses |
| **Auditor** | `auditor` | `auditor123` | Read-only access to all data |
| **Donor** | `donor1` | `donor123` | Donor portal, donate, view history |

---

## 🏗 System Architecture

```
ngo_system/
├── accounts/              # Custom user model + RBAC
│   ├── models.py          # CustomUser with roles
│   ├── views.py           # Login/Register views
│   └── forms.py           # Auth forms
├── donations/             # Core financial module
│   ├── models.py          # All financial models
│   │   ├── Donor          # Donor profile
│   │   ├── Donation       # Donation ledger + hash chain
│   │   ├── Project        # Project management
│   │   ├── FundAllocation # Fund allocation tracking
│   │   ├── Expense        # Project expenses
│   │   ├── AuditLog       # Complete audit trail
│   │   └── AvailableBalance # Real-time balance
│   ├── views.py           # All views (donor + NGO portals)
│   └── management/
│       └── commands/
│           └── seed_demo_data.py
├── reports/               # Financial reports & CSV export
├── templates/             # HTML templates (Bootstrap 5)
│   ├── base.html          # Main layout with sidebar
│   ├── accounts/          # Login/register pages
│   ├── donations/         # Financial management pages
│   └── reports/           # Report pages
└── static/                # CSS/JS assets
```

---

## ✨ Key Features

### 💰 Donation Ledger
- Add online/offline donations
- Unique transaction ID (NGO-YYYYMMDD-XXXXXXXX)
- Blockchain-style SHA-256 hash chain for tamper detection
- Multiple payment methods (Online, UPI, Bank Transfer, Cheque, Cash)
- Categories: General / Project-Specific / Emergency
- Auto-generated receipts with receipt numbers
- Real-time total fund calculation

### 📊 Fund Allocation Tracking
- Allocate funds to specific projects
- Prevent allocation beyond available balance
- Two-level approval for large allocations (>₹1,00,000)
- Approval/rejection with comments
- Track allocation date and approving authority

### 🏗 Project-Based Budgeting
- Estimated vs Allocated vs Spent tracking
- Remaining budget = Allocated - Approved Expenses
- Budget alerts at 80% (Warning) and 100% (Danger)
- Prevent expenses beyond allocated budget
- Real-time progress bars

### 🔐 Role-Based Access Control (RBAC)
| Role | Donations | Allocations | Expenses | Reports | Audit |
|------|-----------|-------------|----------|---------|-------|
| Admin | Full | Full | Full | Full | Full |
| Finance Manager | View | Approve | Approve | Full | Full |
| Project Manager | View | Request | Submit | Limited | No |
| Auditor | View | View | View | Full | Full |
| Donor | Own only | - | - | - | - |

### 📋 Audit Trail
- Every action logged: creation, approval, rejection, edits
- Records: user, timestamp, IP address, previous/new values
- Exportable to CSV for compliance

### 📈 Reports & Exports
- Donations report with date filtering
- Project fund utilization report
- Monthly financial summary with charts
- Audit activity report
- CSV export for all reports

### 🌐 Public Transparency Dashboard
- Live fund statistics (received, allocated, spent, available)
- Active projects with utilization percentages
- No login required — fully public

---

## 🔒 Security Features

1. **Blockchain-Style Hashing** — Each donation has a SHA-256 hash linking to the previous record
2. **Two-Level Approvals** — Large allocations (>₹1L) require dual authorization
3. **IP Logging** — All financial actions log the requester's IP
4. **Role-Based Views** — Users only see what their role permits
5. **CSRF Protection** — All forms are CSRF-protected
6. **Budget Guards** — System prevents over-allocation and over-spending

---

## 📦 Tech Stack

- **Backend:** Django 4.2
- **Database:** SQLite (development) / PostgreSQL (production)
- **Frontend:** Bootstrap 5.3 + Font Awesome 6
- **Charts:** Chart.js 4
- **Export:** Python CSV module (built-in)
- **Auth:** Django Custom User Model + RBAC

---

## 🔧 Production Setup

For production, update `settings.py`:
```python
DEBUG = False
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'ngo_db',
        'USER': 'ngo_user',
        'PASSWORD': 'your_password',
        'HOST': 'localhost',
    }
}
SECRET_KEY = 'your-production-secret-key'
ALLOWED_HOSTS = ['yourdomain.com']
```

# Finance Management API

A high-performance, asynchronous REST API built with **FastAPI**, **MongoDB**, and **Beanie** for managing financial records, enforcing role-based access control (RBAC), and serving aggregated dashboard analytics.

```
┌──────────────────────────────────────────────────────────────────┐
│                        Finance Management API                     │
├──────────────────────────────────────────────────────────────────┤
│                                                                    │
│  Client Request                                                    │
│       │                                                            │
│       ▼                                                            │
│  ┌─────────────────────────────────────────────────────────┐      │
│  │  Middleware Stack                                        │      │
│  │  ┌─────────┐ ┌──────────┐ ┌──────┐ ┌──────┐           │      │
│  │  │Request  │→│Security  │→│ CSRF │→│ CORS │            │      │
│  │  │  ID     │ │ Headers  │ │      │ │      │            │      │
│  │  └─────────┘ └──────────┘ └──────┘ └──────┘           │      │
│  └─────────────────────────────────────────────────────────┘      │
│       │                                                            │
│       ▼                                                            │
│  ┌─────────────────────────────────────────────────────────┐      │
│  │  Rate Limiter (slowapi)                                  │      │
│  └─────────────────────────────────────────────────────────┘      │
│       │                                                            │
│       ▼                                                            │
│  ┌─────────────────────────────────────────────────────────┐      │
│  │  Routers (Thin Controllers)                              │      │
│  │  /auth  │  /users  │  /records  │  /dashboard  │ /health│      │
│  └─────────────────────────────────────────────────────────┘      │
│       │                                                            │
│       ▼                                                            │
│  ┌─────────────────────────────────────────────────────────┐      │
│  │  Dependencies (Auth + Pagination)                        │      │
│  │  get_current_user → role_required → get_pagination       │      │
│  └─────────────────────────────────────────────────────────┘      │
│       │                                                            │
│       ▼                                                            │
│  ┌─────────────────────────────────────────────────────────┐      │
│  │  Services (Business Logic)                               │      │
│  │  auth │ user │ record │ dashboard │ audit                │      │
│  └─────────────────────────────────────────────────────────┘      │
│       │                                                            │
│       ▼                                                            │
│  ┌─────────────────────────────────────────────────────────┐      │
│  │  Models (Beanie Documents)                               │      │
│  │  User │ FinancialRecord │ AuditLog │ BlacklistedToken    │      │
│  └─────────────────────────────────────────────────────────┘      │
│       │                                                            │
│       ▼                                                            │
│  ┌─────────────────────────────────────────────────────────┐      │
│  │  MongoDB (with indexing & aggregation pipelines)         │      │
│  └─────────────────────────────────────────────────────────┘      │
│                                                                    │
└──────────────────────────────────────────────────────────────────┘
```

---

## Table of Contents

1. [Tech Stack](#tech-stack)
2. [Features](#features)
3. [Setup](#setup)
4. [API Endpoints](#api-endpoints)
5. [Authentication & Security](#authentication--security)
6. [Database Design](#database-design)
7. [Testing](#testing)
8. [Assumptions & Tradeoffs](#assumptions--tradeoffs)
9. [Future Enhancements](#future-enhancements)

---

## Tech Stack

| Technology | Role | Why |
|---|---|---|
| **FastAPI** | Web Framework | Async, auto-documentation (Swagger/ReDoc), Pydantic-native validation, dependency injection system |
| **MongoDB** | Database | Flexible document schema, powerful aggregation pipelines for dashboard analytics, excellent indexing |
| **Beanie** | ODM | Async-first MongoDB ODM with Pydantic v2 integration, built-in index support, transaction support |
| **Argon2** | Password Hashing | Winner of the Password Hashing Competition — more secure than bcrypt, resistant to GPU/ASIC attacks |
| **python-jose** | JWT | Industry-standard JWT creation and verification |
| **slowapi** | Rate Limiting | Protects authentication routes from brute-force attacks |
| **loguru** | Logging | Structured, beautiful logging with context support |
| **pytest + httpx** | Testing | Async integration and unit testing |

---

## Features

### Core Features
- ✅ **User & Role Management** — CRUD with 3 roles (Admin, Analyst, Viewer)
- ✅ **Financial Records CRUD** — Create, read, update, soft-delete with filtering
- ✅ **Dashboard Analytics** — MongoDB aggregation pipelines for real-time insights
- ✅ **Role-Based Access Control** — Per-endpoint enforcement via dependency injection
- ✅ **Input Validation** — Pydantic schemas with custom validators
- ✅ **Structured Error Handling** — Consistent JSON error format with request tracing

### Security Features
- 🔐 **JWT Access + Refresh Tokens** — Short-lived access (15min) + long-lived refresh (7 days)
- 🔐 **HttpOnly Cookie Refresh Tokens** — Prevents XSS from stealing tokens
- 🔐 **CSRF Protection** — Double-submit cookie pattern for state-changing requests
- 🔐 **Account Lockout** — 5 failed attempts = 15 minute lockout
- 🔐 **Password Strength Policy** — Uppercase, lowercase, digit, special character required
- 🔐 **Argon2id Hashing** — Memory-hard password hashing (3 iterations, 64MB, 4 threads)
- 🔐 **Security Headers** — OWASP-recommended headers on every response
- 🔐 **Token Blacklisting** — Refresh tokens are revoked on logout
- 🔐 **NoSQL Injection Protection** — Input sanitization against MongoDB operators
- 🔐 **XSS Prevention** — HTML tag stripping and pattern detection
- 🔐 **Rate Limiting** — Brute-force protection on auth endpoints

### Quality Features
- 📊 **Audit Logging** — Every mutation logged with user, IP, and request ID
- 📊 **Request ID Tracing** — UUID on every request for debugging
- 📊 **Paginated Responses** — All list endpoints return paginated results
- 📊 **Search Support** — Case-insensitive search across record fields
- 📊 **Soft Delete** — Records are never permanently removed (finance compliance)
- 📊 **API Versioning** — `/api/v1/` prefix for forward compatibility
- 📊 **Health Check** — Database connectivity verification
- 📊 **Auto-Documentation** — Swagger UI at `/docs`, ReDoc at `/redoc`

---

## Setup

### Prerequisites

- **Python 3.10+**
- **MongoDB** (local install, Docker, or [MongoDB Atlas](https://www.mongodb.com/cloud/atlas) free tier)

### Installation

```bash
# 1. Clone the repository
git clone <repository-url>
cd finance-management

# 2. Create virtual environment
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env with your MongoDB URL and a secure JWT secret

# 5. Seed the database (creates sample users and records)
python -m app.seed

# 6. Start the server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Default Credentials (after seeding)

| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `Admin@123456` |
| Analyst | `analyst` | `Analyst@123456` |
| Viewer | `viewer` | `Viewer@123456` |

### API Documentation

Once running, visit:
- **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

---

## API Endpoints

### Authentication (`/api/v1/auth`)

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `POST` | `/auth/register` | Public | Register a new user |
| `POST` | `/auth/login` | Public | Login, get access token + refresh cookie |
| `POST` | `/auth/refresh` | Cookie | Get new access token from refresh cookie |
| `POST` | `/auth/logout` | Bearer | Blacklist refresh token, clear cookies |
| `GET` | `/auth/me` | Bearer | Get current user profile |

### User Management (`/api/v1/users`)

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `GET` | `/users` | Admin | List all users (paginated) |
| `POST` | `/users` | Admin | Create user with role |
| `GET` | `/users/{id}` | Admin | Get user details |
| `PATCH` | `/users/{id}` | Admin | Update role/status |
| `DELETE` | `/users/{id}` | Admin | Deactivate user |

### Financial Records (`/api/v1/records`)

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `POST` | `/records` | Admin | Create record |
| `GET` | `/records` | Admin, Analyst | List records (filtered, searched, paginated) |
| `GET` | `/records/{id}` | Admin, Analyst | Get single record |
| `PATCH` | `/records/{id}` | Admin | Update record |
| `DELETE` | `/records/{id}` | Admin | Soft-delete record |

**Query Parameters for `GET /records`:**
- `page` / `page_size` — Pagination
- `type` — Filter: `income` or `expense`
- `category` — Filter by category
- `date_from` / `date_to` — Date range
- `search` — Text search in category and notes
- `sort_by` — `date`, `amount`, `category`, or `created_at`
- `sort_order` — `asc` or `desc`

### Dashboard Analytics (`/api/v1/dashboard`)

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `GET` | `/dashboard/summary` | All Auth'd | Total income, expenses, net balance |
| `GET` | `/dashboard/categories` | Analyst, Admin | Category-wise breakdown |
| `GET` | `/dashboard/trends/monthly` | Analyst, Admin | Monthly income vs expense trends |
| `GET` | `/dashboard/trends/weekly` | Analyst, Admin | Weekly trends |
| `GET` | `/dashboard/recent` | All Auth'd | Recent N transactions |
| `GET` | `/dashboard/overview` | Analyst, Admin | Combined dashboard data |

### System

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `GET` | `/health` | Public | App + DB health status |

---

## Authentication & Security

### Token Flow

```
┌──────────┐       ┌──────────────┐       ┌──────────────┐
│  Client   │──────▶│ POST /login  │──────▶│  Validate    │
│           │       │              │       │  credentials │
└──────────┘       └──────────────┘       └──────────────┘
                                                   │
                          ┌────────────────────────┘
                          ▼
                  ┌──────────────────┐
                  │ Issue Tokens     │
                  │                  │
                  │ Access Token     │──── Response body (15 min)
                  │ Refresh Token    │──── HttpOnly cookie (7 days)
                  │ CSRF Token       │──── Readable cookie
                  └──────────────────┘
```

### Security Layers

1. **Transport**: HTTPS (in production)
2. **Authentication**: JWT with short-lived access tokens
3. **Session Persistence**: Refresh tokens in HttpOnly/Secure/SameSite cookies
4. **CSRF Protection**: Double-submit cookie on state-changing endpoints
5. **Rate Limiting**: 5 requests/minute on auth endpoints
6. **Account Lockout**: 5 failed logins = 15 minute lockout
7. **Password Policy**: Min 8 chars, mixed case, digit, special character
8. **Input Sanitization**: HTML stripping, XSS detection, NoSQL injection prevention
9. **Audit Trail**: Every mutation logged with user identity and IP address

---

## Database Design

### Collections

| Collection | Purpose | Key Indexes |
|---|---|---|
| `users` | User accounts | `username` (unique), `email` (unique), `role` |
| `financial_records` | Transactions | `creator_id`, `category`, `date`, `type`, `is_deleted + date` (compound) |
| `audit_logs` | Mutation history | `user_id`, `timestamp`, `action` |
| `token_blacklist` | Revoked tokens | `token_jti` (unique), `expires_at` (TTL auto-cleanup) |

### Indexing Strategy

- **Unique indexes** on `username` and `email` for fast lookups and constraint enforcement.
- **Compound index** on `(is_deleted, date)` for the most common query pattern: "active records sorted by date."
- **TTL index** on `token_blacklist.expires_at` for automatic cleanup of expired entries.
- **Single-field indexes** on all filterable fields for query performance.

---

## Testing

```bash
# Run all tests
pytest tests/ -v --asyncio-mode=auto

# Run with coverage
pytest tests/ -v --asyncio-mode=auto --cov=app --cov-report=term-missing

# Run specific test file
pytest tests/test_auth.py -v --asyncio-mode=auto

# Run specific test
pytest tests/test_rbac.py::test_viewer_cannot_create_records -v --asyncio-mode=auto
```

### Test Coverage

| Area | Tests | What's Covered |
|---|---|---|
| `test_auth.py` | 11 | Registration, login, password validation, tokens, logout |
| `test_users.py` | 6 | Admin CRUD, role enforcement, self-protection |
| `test_records.py` | 10 | CRUD, validation, filtering, pagination, search, soft-delete |
| `test_dashboard.py` | 7 | Aggregation accuracy, data shapes, role access |
| `test_rbac.py` | 12 | Viewer/Analyst/Admin permissions, unauthenticated rejection |
| `test_validation.py` | 8 | Bad input, wrong types, boundaries, error format, health |

---

## Assumptions & Tradeoffs

### Design Decisions

1. **MongoDB over PostgreSQL**: Chosen for schema flexibility and native aggregation pipeline support. The aggregation framework handles all dashboard analytics server-side, avoiding data transfer overhead. For a production finance system, the ACID transaction support in MongoDB 4.0+ is sufficient.

2. **Soft Delete over Hard Delete**: Financial records are never permanently removed. This is standard practice in financial systems for audit compliance and data recovery.

3. **HttpOnly Cookies for Refresh Tokens**: More secure than localStorage (immune to XSS). Requires CSRF protection, which is implemented via double-submit cookie pattern.

4. **Argon2 over bcrypt**: Argon2id is the winner of the Password Hashing Competition and is recommended by OWASP. It's memory-hard, making it resistant to GPU/ASIC attacks.

5. **Thin Controllers, Fat Services**: Business logic lives in the service layer, not in route handlers. This improves testability and separation of concerns.

6. **Audit Everything**: Every mutation is logged with who, what, when, and from where. This is non-negotiable for a finance application.

### Assumptions

- MongoDB is available at `localhost:27017` for local development.
- The API runs behind a reverse proxy (e.g., Nginx) that handles HTTPS termination in production.
- Email uniqueness is enforced but email verification is not implemented (would add in production).
- All monetary amounts are in a single currency (no currency conversion logic).
- Rate limiting is per-IP; in a production system behind a load balancer, this would use `X-Forwarded-For`.

---

## Future Enhancements

Given more time, the following improvements could be made:

- **Email Verification**: Send verification email on registration.
- **Multi-Factor Authentication (MFA)**: TOTP-based 2FA for admin accounts.
- **File Export**: Export records as CSV/PDF.
- **Webhooks**: Notify external systems on certain events.
- **Caching**: Redis-based caching for dashboard aggregations.
- **Database Migrations**: Schema versioning for production deployments.
- **CI/CD Pipeline**: Automated testing and deployment.
- **Docker Compose**: One-command setup with MongoDB included.
- **OpenAPI Client Generation**: Auto-generate SDK from the API spec.
- **Internationalization**: Multi-currency support with exchange rate APIs.

---

## Project Structure

```
finance-management/
├── app/
│   ├── __init__.py
│   ├── main.py                  # App factory, middleware, routers
│   ├── config.py                # Pydantic Settings (env config)
│   ├── database.py              # MongoDB + Beanie init
│   ├── seed.py                  # Database seeder
│   ├── models/                  # Beanie Document models
│   │   ├── user.py
│   │   ├── record.py
│   │   ├── audit_log.py
│   │   └── token_blacklist.py
│   ├── schemas/                 # Pydantic request/response schemas
│   │   ├── auth.py
│   │   ├── user.py
│   │   ├── record.py
│   │   ├── dashboard.py
│   │   └── common.py
│   ├── routers/                 # Route handlers (thin controllers)
│   │   ├── auth.py
│   │   ├── users.py
│   │   ├── records.py
│   │   ├── dashboard.py
│   │   └── health.py
│   ├── services/                # Business logic (fat services)
│   │   ├── auth_service.py
│   │   ├── user_service.py
│   │   ├── record_service.py
│   │   ├── dashboard_service.py
│   │   └── audit_service.py
│   ├── dependencies/            # FastAPI Depends() injectors
│   │   ├── auth.py
│   │   └── pagination.py
│   ├── middleware/              # Custom middleware
│   │   ├── security_headers.py
│   │   ├── request_id.py
│   │   └── csrf.py
│   ├── utils/                   # Shared utilities
│   │   ├── security.py
│   │   ├── sanitization.py
│   │   └── validators.py
│   └── exceptions/              # Global error handling
│       └── handlers.py
├── tests/
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_users.py
│   ├── test_records.py
│   ├── test_dashboard.py
│   ├── test_rbac.py
│   └── test_validation.py
├── .env.example
├── .gitignore
├── requirements.txt
├── Makefile
└── README.md
```

---

## License

This project was built as an internship assessment submission. It is not licensed for commercial use.

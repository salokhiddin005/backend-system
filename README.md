# Backend System — Custom Auth & Authorization

**Live demo:** https://backend-system-d3lg.onrender.com

A Django REST Framework backend with a fully custom authentication (JWT) and
authorization (Role-Based Access Control) system built from scratch.

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Database Schema](#database-schema)
3. [Access Control Design](#access-control-design)
4. [API Endpoints](#api-endpoints)
5. [Quick Start](#quick-start)
6. [Test Credentials](#test-credentials)

---

## Architecture Overview

```
backend_system/
├── config/              # Django settings, root URLs, WSGI
├── core/
│   ├── authentication.py  # JWTAuthenticationMiddleware + DRF bridge
│   └── permissions.py     # check_permission(), @require_auth, @require_permission, @admin_required
├── apps/
│   ├── users/           # Registration, login, logout, profile, soft-delete
│   ├── access_control/  # Roles, BusinessElements, AccessRoleRules (admin API)
│   └── business/        # Mock e-commerce views (products, stores, orders)
└── requirements.txt
```

### Authentication flow

```
Client                        Server
  │                              │
  │  POST /api/auth/login/       │
  │ ─────────────────────────►  │  validate email + bcrypt password
  │                              │  generate JWT  (PyJWT, HS256)
  │  { token: "eyJ..." }        │
  │ ◄─────────────────────────  │
  │                              │
  │  GET /api/products/          │
  │  Authorization: Bearer eyJ…  │
  │ ─────────────────────────►  │  JWTAuthenticationMiddleware decodes token
  │                              │  checks TokenBlacklist
  │                              │  sets request.user
  │                              │  MiddlewareAuthentication bridges to DRF
  │                              │  @require_permission checks AccessRoleRule
  │  200 { products: [...] }    │
  │ ◄─────────────────────────  │
```

**Logout** adds the token to `token_blacklist`. All future requests with that
token return 401 even before the JWT expires.

---

## Database Schema

### `users`
| Column        | Type         | Notes                          |
|---------------|--------------|--------------------------------|
| id            | BIGINT PK    | Auto-increment                 |
| first_name    | VARCHAR(100) |                                |
| last_name     | VARCHAR(100) |                                |
| patronymic    | VARCHAR(100) | Optional                       |
| email         | VARCHAR UNIQUE | Indexed, lowercased on write |
| password_hash | VARCHAR(255) | bcrypt hash                    |
| is_active     | BOOLEAN      | False = soft-deleted           |
| created_at    | TIMESTAMPTZ  |                                |
| updated_at    | TIMESTAMPTZ  |                                |

### `roles`
| Column      | Type         | Notes                             |
|-------------|--------------|-----------------------------------|
| id          | BIGINT PK    |                                   |
| name        | VARCHAR UNIQUE | admin / manager / user / guest  |
| description | TEXT         |                                   |
| created_at  | TIMESTAMPTZ  |                                   |

### `user_roles`  *(many-to-many: users ↔ roles)*
| Column      | Type      | Notes                  |
|-------------|-----------|------------------------|
| id          | BIGINT PK |                        |
| user_id     | FK → users |                       |
| role_id     | FK → roles |                       |
| assigned_at | TIMESTAMPTZ |                      |

Unique constraint on `(user_id, role_id)`.

### `business_elements`
| Column      | Type         | Notes                                      |
|-------------|--------------|--------------------------------------------|
| id          | BIGINT PK    |                                            |
| name        | VARCHAR UNIQUE | users / products / stores / orders / access_rules |
| description | TEXT         |                                            |

### `access_roles_rules`
| Column              | Type      | Notes                                                   |
|---------------------|-----------|---------------------------------------------------------|
| id                  | BIGINT PK |                                                         |
| role_id             | FK → roles |                                                        |
| element_id          | FK → business_elements |                                         |
| read_permission     | BOOLEAN   | Can read own objects                                    |
| read_all_permission | BOOLEAN   | Can read **all** objects (regardless of owner)          |
| create_permission   | BOOLEAN   | Can create new objects                                  |
| update_permission   | BOOLEAN   | Can update own objects                                  |
| update_all_permission | BOOLEAN | Can update **any** object                               |
| delete_permission   | BOOLEAN   | Can delete own objects                                  |
| delete_all_permission | BOOLEAN | Can delete **any** object                               |

Unique constraint on `(role_id, element_id)`.

### `token_blacklist`
| Column         | Type        | Notes                          |
|----------------|-------------|--------------------------------|
| id             | BIGINT PK   |                                |
| token          | TEXT UNIQUE | Full JWT string                |
| blacklisted_at | TIMESTAMPTZ |                                |
| expires_at     | TIMESTAMPTZ | For future cleanup jobs        |

---

## Access Control Design

### Role matrix (seeded defaults)

| Role    | Resource     | read | read_all | create | update | update_all | delete | delete_all |
|---------|-------------|------|----------|--------|--------|------------|--------|------------|
| admin   | *all*       | ✓   | ✓       | ✓     | ✓     | ✓         | ✓     | ✓         |
| manager | users       | ✓   | ✓       | ✗     | ✗     | ✗         | ✗     | ✗         |
| manager | products    | ✓   | ✓       | ✓     | ✓     | ✓         | ✓     | ✗         |
| manager | stores      | ✓   | ✓       | ✓     | ✓     | ✓         | ✓     | ✗         |
| manager | orders      | ✓   | ✓       | ✗     | ✓     | ✓         | ✗     | ✗         |
| user    | products    | ✓   | ✗       | ✓     | ✓     | ✗         | ✓     | ✗         |
| user    | stores      | ✓   | ✗       | ✓     | ✓     | ✗         | ✓     | ✗         |
| user    | orders      | ✓   | ✗       | ✓     | ✓     | ✗         | ✓     | ✗         |
| guest   | products    | ✓   | ✓       | ✗     | ✗     | ✗         | ✗     | ✗         |
| guest   | stores      | ✓   | ✓       | ✗     | ✗     | ✗         | ✗     | ✗         |
| guest   | *else*      | ✗   | ✗       | ✗     | ✗     | ✗         | ✗     | ✗         |

### How permission checks work

1. `JWTAuthenticationMiddleware` decodes the `Authorization: Bearer` header,
   validates the JWT signature and expiry, checks the `token_blacklist`, and
   sets `request.user` on the Django request.
2. `MiddlewareAuthentication` (DRF `BaseAuthentication` subclass) reads
   `request._request.user` so DRF's `request.user` matches.
3. View decorators (`@require_auth`, `@require_permission`, `@admin_required`)
   from `core/permissions.py` enforce rules before the view body runs.
4. `check_permission(user, element_name, permission_type)` queries
   `access_roles_rules` joined through `user_roles` — a single SQL query.

### HTTP error codes

| Situation                              | Code |
|----------------------------------------|------|
| No token / invalid / expired token     | 401  |
| Valid token but wrong role/permission  | 403  |
| Resource not found                     | 404  |

---

## API Endpoints

### Authentication  `POST /api/auth/`

| Method | Path         | Auth | Description                       |
|--------|--------------|------|-----------------------------------|
| POST   | register/    | —    | Create account, returns JWT       |
| POST   | login/       | —    | Returns JWT                       |
| POST   | logout/      | JWT  | Blacklists current token          |
| GET    | profile/     | JWT  | Get own profile                   |
| PATCH  | profile/     | JWT  | Update name / password            |
| DELETE | delete/      | JWT  | Soft-delete account + logout      |

### Access Control  `GET/POST/PUT/DELETE /api/access/`  *(admin only)*

| Method        | Path                | Description                     |
|---------------|---------------------|---------------------------------|
| GET / POST    | roles/              | List / create roles             |
| GET/PUT/DELETE| roles/{id}/         | Retrieve / update / delete role |
| GET / POST    | elements/           | List / create business elements |
| GET/PUT/DELETE| elements/{id}/      | Retrieve / update / delete      |
| GET / POST    | rules/              | List / create access rules      |
| GET/PUT/DELETE| rules/{id}/         | Retrieve / update / delete      |
| GET / POST    | user-roles/         | List / assign user → role       |
| GET / DELETE  | user-roles/{id}/    | Retrieve / revoke assignment    |

### Business Objects  `GET /api/`

| Method | Path            | Required permission          |
|--------|-----------------|------------------------------|
| GET    | products/       | products · read              |
| GET    | products/{id}/  | products · read              |
| GET    | stores/         | stores · read                |
| GET    | stores/{id}/    | stores · read                |
| GET    | orders/         | orders · read                |
| GET    | orders/{id}/    | orders · read                |

---

## Quick Start

### Option A — Docker (recommended)

```bash
cp .env.example .env
docker-compose up --build -d
docker-compose exec web python manage.py migrate
docker-compose exec web python manage.py seed_data
```

### Option B — Local

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env              # edit DB credentials as needed

python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

---

## Test Credentials

| Role    | Email                | Password      |
|---------|----------------------|---------------|
| admin   | admin@example.com    | Admin1234!    |
| manager | manager@example.com  | Manager1234!  |
| user    | user@example.com     | User1234!     |
| guest   | guest@example.com    | Guest1234!    |

**Example login:**
```bash
curl -X POST http://localhost:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@example.com", "password": "Admin1234!"}'
```

**Using the token:**
```bash
TOKEN="<paste token here>"

curl http://localhost:8000/api/products/ \
  -H "Authorization: Bearer $TOKEN"
```

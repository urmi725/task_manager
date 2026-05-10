# Smart Task Management System

A full-stack Python web application built with Flask, PostgreSQL, WebSockets, Pandas & NumPy.

---

## Features

| Feature | Details |
|---|---|
| **Authentication** | Register, Login, Logout with hashed passwords (bcrypt) |
| **REST APIs** | Full CRUD – Add, Update, Delete, Get All Tasks |
| **PostgreSQL** | Users + Tasks tables with proper schema and indexes |
| **Analytics** | Pandas & NumPy – totals, completion %, priority breakdown |
| **WebSockets** | Real-time toast notifications on task create/update/delete |
| **Frontend** | Clean responsive HTML/CSS dashboard |

---

## Project Structure

```
task_manager/
├── app/
│   ├── __init__.py          # Flask app factory, extensions
│   ├── models.py            # SQLAlchemy models (User, Task)
│   ├── routes/
│   │   ├── auth.py          # Register, Login, Logout
│   │   ├── tasks.py         # CRUD APIs + WebSocket broadcasts
│   │   └── analytics.py     # Pandas/NumPy analytics
│   ├── templates/
│   │   ├── base.html        # Layout + WebSocket client
│   │   ├── login.html
│   │   ├── register.html
│   │   ├── dashboard.html
│   │   └── analytics.html
│   └── static/css/
│       └── style.css
├── run.py                   # Entry point
├── schema.sql               # Database schema
├── requirements.txt
└── README.md
```

---

## Setup Steps

### 1. Install PostgreSQL
Download from [postgresql.org](https://www.postgresql.org/download/) and install.

### 2. Create the database

Open pgAdmin or psql and run:
```sql
CREATE DATABASE task_manager;
```

Or run the schema file:
```bash
psql -U postgres -f schema.sql
```

### 3. Configure database connection

In `app/__init__.py`, update this line with your PostgreSQL credentials:
```python
app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://YOUR_USER:YOUR_PASSWORD@localhost:5432/task_manager'
```

Default assumes username `postgres` and password `postgres`.

### 4. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 5. Run the application

```bash
python run.py
```

Open your browser at: **http://localhost:5000**

---

## REST API Reference

All API endpoints require login (session-based auth).

### Get all tasks
```
GET /api/tasks
GET /api/tasks?status=pending
GET /api/tasks?priority=high
```

### Add a task
```
POST /api/tasks
Content-Type: application/json

{
  "title": "Fix bug #123",
  "description": "Optional description",
  "priority": "high",
  "status": "pending"
}
```

### Update a task
```
PUT /api/tasks/<task_id>
Content-Type: application/json

{
  "status": "completed",
  "priority": "low"
}
```

### Delete a task
```
DELETE /api/tasks/<task_id>
```

### Analytics
```
GET /api/analytics
```
Returns: total, completed, pending, in_progress, completion_percentage, priority_breakdown, status_breakdown.

---

## WebSocket Events

The app uses Socket.IO for real-time updates.

**Event name:** `task_update`

**Payload:**
```json
{
  "event": "created | updated | deleted",
  "task": { ...task fields... }
}
```

Every connected browser tab receives a toast notification instantly when any task changes.

---

## Database Schema

```sql
users  (id, username, email, password, created_at)
tasks  (id, title, description, priority, status, created_at, updated_at, user_id → users.id)
```

Priority values: `low`, `medium`, `high`
Status values: `pending`, `in_progress`, `completed`

---

## Assumptions

1. PostgreSQL is running locally on port 5432.
2. Default credentials are `postgres/postgres` — update `__init__.py` if different.
3. Tables are auto-created on first run via SQLAlchemy (`db.create_all()`).
4. Session-based auth is used (Flask-Login); JWT was not required by the spec.

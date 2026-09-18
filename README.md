# DevBoard Issue Tracker - User & Core Microservice

A backend service built with **Django**, **Django REST Framework (DRF)**, and **PostgreSQL**, responsible for managing core domain entities, user profiles, and issue tracking for the DevBoard ecosystem.

---

## Requirements & Setup

Follow these steps to set up and run the service locally.

### 1. Prerequisites

- Python 3.12+
- PostgreSQL database running locally or via Docker

### 2. Create and Activate Virtual Environment

```bash
# Create virtual environment
python -m venv .venv

# Activate on Linux / macOS
source .venv/bin/activate

# Activate on Windows (PowerShell)
.venv\Scripts\Activate.ps1

# Activate on Windows (CMD)
.venv\Scripts\activate.bat
```

### 3. Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

## Environment Configuration

### 1. Copy the environment file

```bash
cp .env.example .env
```

### 2. Update `.env`

Configure the required environment variables inside `.env`:

```env
DATABASE_URL=postgresql://username:password@host:port/db_name
```

## Database Setup & Migrations

Run database migrations to initialize tables in `devboard_issue_tracker_db`:

```bash
# Generate migrations (if models changed)
python manage.py makemigrations models

# Apply migrations to database
python manage.py migrate
```

## Running the Server

Start the Django local development server on default port `8000`:

```bash
uvicorn devboard_issue_tracker.asgi:application --reload --port 8000
```

The service will be live at `http://127.0.0.1:8000`.

Interactive API docs (Swagger UI) will be available at `http://127.0.0.1:8000/api/docs`.

---

### Seed data

Populate the local environment using the automated API-driven seed script:

```bash
python -m shared.seed.seed_data
```
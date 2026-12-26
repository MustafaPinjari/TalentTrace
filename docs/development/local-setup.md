# Local Development Setup (No Docker)

TalentTrace runs natively on your development machine using separate runtimes, dedicated Python virtual environments, and locally installed PostgreSQL 16.

## 1. Prerequisites

- **Git** (`>= 2.40`)
- **Node.js & npm** (`>= 20`, tested on Node 24)
- **Flutter SDK** (`>= 3.24`, tested on Flutter 3.47 / Dart 3.13)
- **Python** (`>= 3.12`, tested on Python 3.14)
- **PostgreSQL** (`>= 15`, configured for local PostgreSQL 16 installation)
- *(Optional / Future)* **Redis** (local) and **RabbitMQ** (local, only needed when async event workers start)

## 2. Database Setup (PostgreSQL 16)

Ensure your local PostgreSQL service is running (`localhost:5432`), then connect as your PostgreSQL superuser (`postgres`) and create the application role and database:

```sql
CREATE ROLE talenttrace WITH LOGIN PASSWORD 'your-local-password';
CREATE DATABASE talenttrace_dev OWNER talenttrace;
GRANT ALL PRIVILEGES ON DATABASE talenttrace_dev TO talenttrace;
-- Required on PostgreSQL 15+ so the application user can create tables in public schema:
\c talenttrace_dev
GRANT ALL ON SCHEMA public TO talenttrace;
```

## 3. Core API (`services/core-api`)

```bash
cd services/core-api
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # Update POSTGRES_PASSWORD & DJANGO_SECRET_KEY
python manage.py check
python manage.py migrate
python manage.py runserver 8000
```

> **Explicit Test-Only SQLite Mode:** When running automated tests without a provisioned PostgreSQL test database, pass `--settings=config.settings_test`:
> `python manage.py test accounts tenants --settings=config.settings_test -v 2`

## 4. Agent API (`services/agent-api`)

```bash
cd services/agent-api
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # Add your local LLM_API_KEY when ready
uvicorn app.main:app --reload --port 8001
```

## 5. Web App (`apps/web`)

```bash
cd apps/web
npm install
cp .env.example .env.local
npm run dev
```

## 6. Mobile App (`apps/mobile`)

```bash
cd apps/mobile
flutter pub get
flutter analyze
flutter run
```

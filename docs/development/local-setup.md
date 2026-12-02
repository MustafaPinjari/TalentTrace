# Local Development Setup (No Docker)

TalentTrace runs natively on your development machine using separate runtimes, dedicated Python virtual environments, and locally installed PostgreSQL.

## 1. Prerequisites

- **Git** (`>= 2.40`)
- **Node.js & npm** (`>= 20`, tested on Node 24)
- **Flutter SDK** (`>= 3.24`, tested on Flutter 3.47 / Dart 3.13)
- **Python** (`>= 3.12`, tested on Python 3.14)
- **PostgreSQL** (`>= 15`, tested on PostgreSQL 16 local installation)
- *(Optional / Future)* **Redis** (local) and **RabbitMQ** (local, only needed when async event workers start)

## 2. Database Setup (PostgreSQL)

Ensure your local PostgreSQL service is running (`localhost:5432`), then create the database user and schema:

```sql
CREATE USER talenttrace WITH PASSWORD 'your-local-password';
CREATE DATABASE talenttrace_dev OWNER talenttrace;
GRANT ALL PRIVILEGES ON DATABASE talenttrace_dev TO talenttrace;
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

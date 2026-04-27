# Community Environmental Resilience Platform

Academic full-stack project for proactive environmental monitoring in the Ifrane region.

## Features

- Dashboard with rainfall, snowfall, trends, recent data, and active alerts
- Data comparison between a selected month/year and historical averages
- Dynamic resource management with user-defined resources
- Resource history tracking by year or month
- Increase/decrease trend calculation for each resource
- Alerts system with automatic alert generation and resolve action
- Basic login with password hashing and bearer token authentication
- SQLite database seeded with mock 2016-2026 Ifrane rainfall/snowfall data

## Technology Stack

- Backend: Python, FastAPI, REST API
- Frontend: HTML, CSS, JavaScript
- Database: SQLite
- Data processing: Pandas

## Project Structure

```text
community-environmental-resilience-platform/
  backend/
    controllers/
    services/
    main.py
    database.py
    auth.py
    security.py
    schemas.py
    models.py
    requirements.txt
    services/resource_service.py
  frontend/
    index.html
    styles.css
    app.js
  .vscode/
    launch.json
    tasks.json
```

## Run in VSCode

Open the `community-environmental-resilience-platform` folder in VSCode.

I already prepared a local `.venv` in this workspace. If you open this same folder in VSCode, select:

```text
.venv\Scripts\python.exe
```

If you need to recreate the virtual environment later, run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install -r backend\requirements.txt
```

Run the app:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Open:

```text
http://127.0.0.1:8000
```

Demo login:

```text
Email: admin@ifrane.ma
Password: admin123
```

## Main API Endpoints

```text
POST  /auth/login
GET   /dashboard
POST  /data
GET   /data
GET   /compare
POST  /resources
GET   /resources
GET   /resources/{name}
PUT   /resources/{id}
DELETE /resources/{id}
GET   /resource-risks
GET   /alerts
PATCH /alerts/{alert_id}/resolve
```

## Architecture

The project uses layered architecture:

- Presentation Layer: frontend pages in `frontend/`
- Application Layer: FastAPI backend in `backend/`
- Data Layer: SQLite database

Inside the backend, it follows a simple MVC style:

- Controllers: API routes
- Services: analysis, resource monitoring, alert logic
- Models/Schemas: data structures and request validation
- Database: table creation, seed data, and connections

## Alert Rules

Examples:

- Rainfall 30% below historical average: medium water risk
- Rainfall 50% below historical average: high water risk
- Low rainfall and snowfall: animal feed risk
- Dry conditions: forest wood stress risk
- Snowfall above 60 cm: high road accessibility risk

The system is intentionally rule-based because this is a school project, not a full machine learning system.

## Dynamic Resource Management

The resource system is fully dynamic. Users can add any resource name, such as:

- Water Reserve
- Forest Wood
- Food Stock
- Livestock
- Animal Feed

Each resource entry is stored historically:

```text
name
value
unit
year
month optional
timestamp
```

The system does not overwrite older resource values. When a new year or month is added, it becomes a new history entry.

Trend calculation:

```text
change_percent = ((current_value - previous_value) / previous_value) * 100
```

The dashboard shows the latest resource value and whether it increased, decreased, stayed stable, or is new.

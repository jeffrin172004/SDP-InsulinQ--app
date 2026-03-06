# Remote Diabetes Monitoring System (RDMS)
### Final Year Engineering Project

---

## Project Structure

```
rdms/
├── diabetes_backend/          # Django REST API + Doctor Web Portal
│   ├── diabetes_backend/      # Django project settings & URLs
│   ├── monitoring/            # Core app: models, views, API, simulation
│   │   ├── models.py
│   │   ├── views.py
│   │   ├── serializers.py
│   │   ├── permissions.py
│   │   ├── simulation.py
│   │   ├── urls.py
│   │   ├── admin.py
│   │   ├── tests.py
│   │   └── management/commands/simulate_cgm.py
│   ├── doctor_portal/         # Web dashboard for doctors
│   │   ├── views.py
│   │   ├── urls.py
│   │   └── templates/doctor_portal/
│   │       ├── base.html
│   │       ├── login.html
│   │       ├── dashboard.html
│   │       └── patient_detail.html
│   ├── manage.py
│   ├── requirements.txt
│   └── .env.example
│
├── diabetes_app/              # Flutter patient mobile app
│   ├── lib/
│   │   ├── main.dart
│   │   ├── models/
│   │   ├── services/
│   │   ├── providers/
│   │   └── screens/
│   └── pubspec.yaml
│
└── esp32_insulin_logger/      # ESP32 firmware (PlatformIO)
    ├── src/main.cpp
    └── platformio.ini
```

---

## Quick Start

### 1. Backend (Django)

```bash
cd diabetes_backend

# Create virtual environment
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your DB credentials

# For SQLite (development) — uncomment SQLite line in settings.py

# Run migrations
python manage.py makemigrations monitoring
python manage.py migrate

# Create a doctor superuser
python manage.py createsuperuser

# Seed test patient + 48h of CGM data
python manage.py shell -c "
from monitoring.models import User
from monitoring.simulation import backfill_cgm
p = User.objects.create_user('patient@test.com', 'Test Patient', 'password123', 'patient')
backfill_cgm(p, hours=48)
print('Done!')
"

# Start server
python manage.py runserver

# In a second terminal: run CGM simulation
python manage.py simulate_cgm --continuous
```

Backend runs at: http://localhost:8000  
API base: http://localhost:8000/api/  
Doctor portal: http://localhost:8000/portal/dashboard/  
Admin panel: http://localhost:8000/admin/

---

### 2. Flutter App

```bash
cd diabetes_app

# Install Flutter dependencies
flutter pub get

# Update API URL in lib/services/api_service.dart
# For Android emulator: http://10.0.2.2:8000/api
# For physical device on same WiFi: http://192.168.x.x:8000/api

# Run app
flutter run
```

---

### 3. ESP32

1. Install [PlatformIO](https://platformio.org/) (VS Code extension or CLI)
2. Open `esp32_insulin_logger/` in VS Code
3. Edit `src/main.cpp` — fill in WiFi credentials, backend URL, device API key
4. Register device in Django admin (Monitoring > Device Keys)
5. Build & upload: `pio run --target upload`
6. Monitor: `pio device monitor`

---

## API Endpoints

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | /api/auth/register/ | None | Register patient or doctor |
| POST | /api/auth/login/ | None | Get JWT tokens |
| POST | /api/auth/refresh/ | None | Refresh access token |
| GET | /api/patient/profile/ | JWT Patient | Get/update profile |
| GET | /api/patient/cgm/?period=24h | JWT Patient | CGM readings |
| GET | /api/patient/cgm/latest/ | JWT Patient | Latest glucose |
| GET/POST | /api/patient/insulin/ | JWT Patient | Insulin logs |
| GET | /api/patient/alerts/ | JWT Patient | Active alerts |
| GET | /api/patient/notes/ | JWT Patient | Doctor notes |
| POST | /api/insulin/log/ | Device API Key | ESP32 injection log |
| GET | /api/doctor/patients/ | JWT Doctor | Patient list |
| GET | /api/doctor/patient/<id>/ | JWT Doctor | Patient detail + analytics |
| POST | /api/doctor/note/ | JWT Doctor | Add note for patient |

---

## Running Tests

```bash
cd diabetes_backend
python manage.py test monitoring
```

---

## Deploy to Render

1. Push to GitHub
2. New Web Service → connect repo
3. Build command: `pip install -r requirements.txt && python manage.py migrate`
4. Start command: `gunicorn diabetes_backend.wsgi:application`
5. Add environment variables: `SECRET_KEY`, `DEBUG=False`, `DB_*` credentials
6. Add PostgreSQL database from Render dashboard

from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

urlpatterns = [
    # ── Auth ────────────────────────────────────────────
    path('auth/register/', views.RegisterView.as_view(), name='register'),
    path('auth/login/', views.LoginView.as_view(), name='login'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # ── Patient ──────────────────────────────────────────
    path('patient/profile/', views.PatientProfileView.as_view(), name='patient_profile'),
    path('patient/cgm/', views.CGMReadingView.as_view(), name='cgm_readings'),
    path('patient/cgm/latest/', views.LatestGlucoseView.as_view(), name='cgm_latest'),
    path('patient/insulin/', views.InsulinLogView.as_view(), name='insulin_logs'),
    path('patient/alerts/', views.AlertView.as_view(), name='alerts'),
    path('patient/alerts/<int:alert_id>/resolve/', views.AlertView.as_view(), name='alert_resolve'),
    path('patient/notes/', views.DoctorNotePatientView.as_view(), name='patient_notes'),

    # ── ESP32 Device ─────────────────────────────────────
    path('insulin/log/', views.ESP32InsulinLogView.as_view(), name='esp32_insulin_log'),

    # ── Doctor ───────────────────────────────────────────
    path('doctor/patients/', views.DoctorPatientListView.as_view(), name='doctor_patients'),
    path('doctor/patient/<int:patient_id>/', views.DoctorPatientDetailView.as_view(), name='doctor_patient_detail'),
    path('doctor/note/', views.DoctorNoteCreateView.as_view(), name='doctor_note_create'),
]

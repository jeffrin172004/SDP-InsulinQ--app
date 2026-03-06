from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.portal_login, name='portal_login'),
    path('logout/', views.portal_logout, name='portal_logout'),
    path('dashboard/', views.dashboard, name='portal_dashboard'),
    path('patient/<int:patient_id>/', views.patient_detail, name='patient_detail'),
    path('note/<int:patient_id>/', views.add_note, name='add_note'),
    path('alert/resolve/<int:alert_id>/', views.resolve_alert, name='resolve_alert'),
]

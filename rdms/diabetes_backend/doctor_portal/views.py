import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from datetime import timedelta

from monitoring.models import User, CGMReading, Alert, DoctorNote, InsulinLog, PatientProfile


def portal_login(request):
    if request.user.is_authenticated and request.user.role == 'doctor':
        return redirect('portal_dashboard')
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, email=email, password=password)
        if user and user.role == 'doctor':
            login(request, user)
            return redirect('portal_dashboard')
        messages.error(request, 'Invalid credentials or not a doctor account.')
    return render(request, 'doctor_portal/login.html')


def portal_logout(request):
    logout(request)
    return redirect('portal_login')


@login_required(login_url='/portal/login/')
def dashboard(request):
    if request.user.role != 'doctor':
        return redirect('portal_login')

    patients = User.objects.filter(role='patient').select_related('profile')
    patient_data = []

    for p in patients:
        latest = CGMReading.objects.filter(patient=p).first()
        unresolved = Alert.objects.filter(patient=p, resolved=False).count()
        trend_map = {
            'rising_fast': '↑↑', 'rising': '↑',
            'stable': '→', 'falling': '↓', 'falling_fast': '↓↓',
        }
        risk = 'high' if unresolved > 2 else ('medium' if unresolved > 0 else 'low')
        glucose = latest.glucose_value if latest else None
        glucose_status = 'normal'
        if glucose:
            if glucose < 70:
                glucose_status = 'low'
            elif glucose > 180:
                glucose_status = 'high'

        patient_data.append({
            'id': p.id,
            'name': p.name,
            'email': p.email,
            'latest_glucose': round(glucose, 1) if glucose else None,
            'glucose_status': glucose_status,
            'trend': latest.trend if latest else 'unknown',
            'trend_arrow': trend_map.get(latest.trend, '?') if latest else '?',
            'last_reading_at': latest.timestamp if latest else None,
            'unresolved_alerts': unresolved,
            'risk': risk,
        })

    return render(request, 'doctor_portal/dashboard.html', {
        'patients': patient_data,
        'doctor': request.user,
        'total_patients': len(patient_data),
        'high_risk_count': sum(1 for p in patient_data if p['risk'] == 'high'),
        'in_range_count': sum(1 for p in patient_data if p['glucose_status'] == 'normal'),
        'total_alerts': sum(p['unresolved_alerts'] for p in patient_data),
    })


@login_required(login_url='/portal/login/')
def patient_detail(request, patient_id):
    if request.user.role != 'doctor':
        return redirect('portal_login')

    patient = get_object_or_404(User, id=patient_id, role='patient')
    since_24h = timezone.now() - timedelta(hours=24)
    since_7d = timezone.now() - timedelta(days=7)

    cgm_24h = list(CGMReading.objects.filter(
        patient=patient, timestamp__gte=since_24h
    ).order_by('timestamp'))
    cgm_7d = list(CGMReading.objects.filter(
        patient=patient, timestamp__gte=since_7d
    ).order_by('timestamp'))

    insulin_logs = InsulinLog.objects.filter(patient=patient)[:30]
    alerts = Alert.objects.filter(patient=patient).order_by('-timestamp')[:20]
    notes = DoctorNote.objects.filter(patient=patient).order_by('-timestamp')[:15]

    # Format data for Chart.js
    cgm_24h_json = json.dumps([
        {'time': r.timestamp.strftime('%H:%M'), 'glucose': r.glucose_value}
        for r in cgm_24h
    ])
    cgm_7d_json = json.dumps([
        {'time': r.timestamp.strftime('%m/%d %H:%M'), 'glucose': r.glucose_value}
        for r in cgm_7d
    ])

    # Analytics
    values = [r.glucose_value for r in cgm_7d]
    avg = round(sum(values) / len(values), 1) if values else 0
    in_range_pct = round(
        sum(1 for v in values if 70 <= v <= 180) / len(values) * 100, 1
    ) if values else 0

    try:
        profile = patient.profile
    except PatientProfile.DoesNotExist:
        profile = None

    return render(request, 'doctor_portal/patient_detail.html', {
        'patient': patient,
        'profile': profile,
        'doctor': request.user,
        'cgm_24h_json': cgm_24h_json,
        'cgm_7d_json': cgm_7d_json,
        'insulin_logs': insulin_logs,
        'alerts': alerts,
        'notes': notes,
        'analytics': {
            'avg_glucose': avg,
            'time_in_range': in_range_pct,
            'hypo_events': sum(1 for v in values if v < 70),
            'hyper_events': sum(1 for v in values if v > 180),
            'total_readings': len(values),
        },
    })


@login_required(login_url='/portal/login/')
def add_note(request, patient_id):
    if request.method == 'POST' and request.user.role == 'doctor':
        patient = get_object_or_404(User, id=patient_id, role='patient')
        note_text = request.POST.get('note_text', '').strip()
        if note_text:
            DoctorNote.objects.create(
                patient=patient,
                doctor=request.user,
                note_text=note_text,
            )
            messages.success(request, 'Note saved successfully.')
    return redirect('patient_detail', patient_id=patient_id)


@login_required(login_url='/portal/login/')
def resolve_alert(request, alert_id):
    if request.user.role == 'doctor':
        alert = get_object_or_404(Alert, id=alert_id)
        alert.resolved = True
        alert.resolved_at = timezone.now()
        alert.save()
    return redirect(request.META.get('HTTP_REFERER', '/portal/dashboard/'))

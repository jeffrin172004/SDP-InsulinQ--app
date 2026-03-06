from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from django.utils import timezone
from datetime import timedelta

from .models import User, PatientProfile, CGMReading, InsulinLog, Alert, DoctorNote, DeviceKey
from .serializers import (
    RegisterSerializer, UserSerializer, PatientProfileSerializer,
    CGMReadingSerializer, InsulinLogSerializer, AlertSerializer,
    DoctorNoteSerializer, ESP32InsulinSerializer,
)
from .permissions import IsDoctor, IsPatient


# ---------------------------------------------------------------------------
# AUTH
# ---------------------------------------------------------------------------

class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            if user.role == 'patient':
                PatientProfile.objects.create(user=user)
            refresh = RefreshToken.for_user(user)
            return Response({
                'user': UserSerializer(user).data,
                'access': str(refresh.access_token),
                'refresh': str(refresh),
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get('email', '').strip().lower()
        password = request.data.get('password', '')
        user = authenticate(request, email=email, password=password)
        if user and user.is_active:
            refresh = RefreshToken.for_user(user)
            return Response({
                'user': UserSerializer(user).data,
                'access': str(refresh.access_token),
                'refresh': str(refresh),
            })
        return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)


# ---------------------------------------------------------------------------
# PATIENT
# ---------------------------------------------------------------------------

class PatientProfileView(APIView):
    permission_classes = [IsAuthenticated, IsPatient]

    def get(self, request):
        try:
            profile = PatientProfile.objects.get(user=request.user)
        except PatientProfile.DoesNotExist:
            profile = PatientProfile.objects.create(user=request.user)
        return Response(PatientProfileSerializer(profile).data)

    def patch(self, request):
        profile, _ = PatientProfile.objects.get_or_create(user=request.user)
        serializer = PatientProfileSerializer(profile, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CGMReadingView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        period = request.query_params.get('period', '24h')
        if period == '7d':
            since = timezone.now() - timedelta(days=7)
        else:
            since = timezone.now() - timedelta(hours=24)

        # Doctors can query any patient; patients only see their own
        if request.user.role == 'doctor':
            patient_id = request.query_params.get('patient_id')
            if not patient_id:
                return Response({'error': 'patient_id required for doctor queries'}, status=400)
            readings = CGMReading.objects.filter(
                patient_id=patient_id, timestamp__gte=since
            ).order_by('timestamp')
        else:
            readings = CGMReading.objects.filter(
                patient=request.user, timestamp__gte=since
            ).order_by('timestamp')

        return Response(CGMReadingSerializer(readings, many=True).data)


class LatestGlucoseView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        reading = CGMReading.objects.filter(patient=request.user).first()
        if reading:
            return Response(CGMReadingSerializer(reading).data)
        return Response({'error': 'No readings found'}, status=status.HTTP_404_NOT_FOUND)


class InsulinLogView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        logs = InsulinLog.objects.filter(patient=request.user)[:50]
        return Response(InsulinLogSerializer(logs, many=True).data)

    def post(self, request):
        """Manual insulin entry from the patient app."""
        dose = request.data.get('dose_units')
        if not dose:
            return Response({'error': 'dose_units is required'}, status=400)
        log = InsulinLog.objects.create(
            patient=request.user,
            dose_units=float(dose),
            source='manual',
            notes=request.data.get('notes', ''),
        )
        return Response(InsulinLogSerializer(log).data, status=status.HTTP_201_CREATED)


class AlertView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        alerts = Alert.objects.filter(patient=request.user, resolved=False)
        return Response(AlertSerializer(alerts, many=True).data)

    def patch(self, request, alert_id):
        """Mark an alert as resolved."""
        try:
            alert = Alert.objects.get(id=alert_id, patient=request.user)
        except Alert.DoesNotExist:
            return Response({'error': 'Alert not found'}, status=404)
        alert.resolved = True
        alert.resolved_at = timezone.now()
        alert.save()
        return Response(AlertSerializer(alert).data)


class DoctorNotePatientView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        notes = DoctorNote.objects.filter(patient=request.user).order_by('-timestamp')
        return Response(DoctorNoteSerializer(notes, many=True).data)


# ---------------------------------------------------------------------------
# ESP32 DEVICE
# ---------------------------------------------------------------------------

class ESP32InsulinLogView(APIView):
    """
    Receives insulin injection data from an ESP32 device.
    Authentication: X-Device-API-Key header (no JWT required).
    """
    permission_classes = []
    authentication_classes = []

    def post(self, request):
        api_key = request.headers.get('X-Device-API-Key', '').strip()
        if not api_key:
            return Response({'error': 'X-Device-API-Key header is required'}, status=401)

        try:
            device = DeviceKey.objects.select_related('patient').get(
                api_key=api_key, is_active=True
            )
        except DeviceKey.DoesNotExist:
            return Response({'error': 'Invalid or inactive device key'}, status=403)

        serializer = ESP32InsulinSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)

        data = serializer.validated_data

        # Validate patient ownership
        if device.patient.id != data['patient_id']:
            return Response({'error': 'Patient ID does not match device registration'}, status=403)

        # Update last_seen timestamp
        device.last_seen = timezone.now()
        device.save(update_fields=['last_seen'])

        log = InsulinLog.objects.create(
            patient=device.patient,
            dose_units=data['dose_units'],
            device_id=data['device_id'],
            source='device',
            timestamp=data.get('timestamp', timezone.now()),
        )

        return Response({
            'id': log.id,
            'status': 'logged',
            'patient': device.patient.name,
            'dose_units': log.dose_units,
            'timestamp': log.timestamp,
        }, status=status.HTTP_201_CREATED)


# ---------------------------------------------------------------------------
# DOCTOR API
# ---------------------------------------------------------------------------

class DoctorPatientListView(APIView):
    permission_classes = [IsAuthenticated, IsDoctor]

    def get(self, request):
        patients = User.objects.filter(role='patient').select_related('profile')
        result = []
        for p in patients:
            latest = CGMReading.objects.filter(patient=p).first()
            unresolved = Alert.objects.filter(patient=p, resolved=False).count()
            trend_map = {
                'rising_fast': '↑↑', 'rising': '↑',
                'stable': '→', 'falling': '↓', 'falling_fast': '↓↓',
            }
            risk = 'high' if unresolved > 2 else ('medium' if unresolved > 0 else 'low')
            result.append({
                'id': p.id,
                'name': p.name,
                'email': p.email,
                'latest_glucose': latest.glucose_value if latest else None,
                'latest_trend': latest.trend if latest else None,
                'trend_arrow': trend_map.get(latest.trend, '?') if latest else '?',
                'last_reading_at': latest.timestamp if latest else None,
                'unresolved_alerts': unresolved,
                'risk': risk,
            })
        return Response(result)


class DoctorPatientDetailView(APIView):
    permission_classes = [IsAuthenticated, IsDoctor]

    def get(self, request, patient_id):
        try:
            patient = User.objects.get(id=patient_id, role='patient')
        except User.DoesNotExist:
            return Response({'error': 'Patient not found'}, status=404)

        since_24h = timezone.now() - timedelta(hours=24)
        since_7d = timezone.now() - timedelta(days=7)

        cgm_24h = CGMReading.objects.filter(
            patient=patient, timestamp__gte=since_24h
        ).order_by('timestamp')
        cgm_7d = CGMReading.objects.filter(
            patient=patient, timestamp__gte=since_7d
        ).order_by('timestamp')

        insulin = InsulinLog.objects.filter(patient=patient)[:30]
        alerts = Alert.objects.filter(patient=patient)[:20]
        notes = DoctorNote.objects.filter(patient=patient)[:10]

        # Analytics over 7 days
        values = [r.glucose_value for r in cgm_7d]
        avg = round(sum(values) / len(values), 1) if values else 0
        in_range_pct = round(
            sum(1 for v in values if 70 <= v <= 180) / len(values) * 100, 1
        ) if values else 0

        return Response({
            'patient': UserSerializer(patient).data,
            'cgm_24h': CGMReadingSerializer(cgm_24h, many=True).data,
            'cgm_7d': CGMReadingSerializer(cgm_7d, many=True).data,
            'insulin': InsulinLogSerializer(insulin, many=True).data,
            'alerts': AlertSerializer(alerts, many=True).data,
            'notes': DoctorNoteSerializer(notes, many=True).data,
            'analytics': {
                'avg_glucose': avg,
                'time_in_range_pct': in_range_pct,
                'hypo_events': sum(1 for v in values if v < 70),
                'hyper_events': sum(1 for v in values if v > 180),
                'total_readings_7d': len(values),
            },
        })


class DoctorNoteCreateView(APIView):
    permission_classes = [IsAuthenticated, IsDoctor]

    def post(self, request):
        patient_id = request.data.get('patient_id')
        note_text = request.data.get('note_text', '').strip()
        if not patient_id or not note_text:
            return Response({'error': 'patient_id and note_text are required'}, status=400)
        try:
            patient = User.objects.get(id=patient_id, role='patient')
        except User.DoesNotExist:
            return Response({'error': 'Patient not found'}, status=404)

        note = DoctorNote.objects.create(
            patient=patient,
            doctor=request.user,
            note_text=note_text,
        )
        return Response(DoctorNoteSerializer(note).data, status=status.HTTP_201_CREATED)

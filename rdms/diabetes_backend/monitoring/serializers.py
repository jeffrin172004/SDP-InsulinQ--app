from rest_framework import serializers
from .models import User, PatientProfile, CGMReading, InsulinLog, Alert, DoctorNote


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ['id', 'name', 'email', 'password', 'role']

    def validate_role(self, value):
        if value not in ['patient', 'doctor']:
            raise serializers.ValidationError("Role must be 'patient' or 'doctor'.")
        return value

    def create(self, validated_data):
        return User.objects.create_user(
            email=validated_data['email'],
            name=validated_data['name'],
            password=validated_data['password'],
            role=validated_data.get('role', 'patient'),
        )


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'name', 'email', 'role']


class PatientProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = PatientProfile
        fields = '__all__'


class CGMReadingSerializer(serializers.ModelSerializer):
    class Meta:
        model = CGMReading
        fields = ['id', 'glucose_value', 'trend', 'timestamp', 'source']


class InsulinLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = InsulinLog
        fields = ['id', 'dose_units', 'device_id', 'source', 'timestamp', 'notes']


class AlertSerializer(serializers.ModelSerializer):
    class Meta:
        model = Alert
        fields = ['id', 'alert_type', 'message', 'timestamp', 'resolved', 'resolved_at']


class DoctorNoteSerializer(serializers.ModelSerializer):
    doctor_name = serializers.CharField(source='doctor.name', read_only=True)
    patient_name = serializers.CharField(source='patient.name', read_only=True)

    class Meta:
        model = DoctorNote
        fields = ['id', 'patient', 'patient_name', 'doctor', 'doctor_name',
                  'note_text', 'timestamp', 'updated_at']
        read_only_fields = ['doctor', 'timestamp', 'updated_at']


class ESP32InsulinSerializer(serializers.Serializer):
    device_id = serializers.CharField(max_length=100)
    patient_id = serializers.IntegerField()
    dose_units = serializers.FloatField(min_value=0.1, max_value=100.0)
    timestamp = serializers.DateTimeField(required=False)

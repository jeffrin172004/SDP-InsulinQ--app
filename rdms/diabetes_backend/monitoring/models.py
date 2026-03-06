from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager
from django.utils import timezone
import secrets


class UserManager(BaseUserManager):
    def create_user(self, email, name, password=None, role='patient'):
        if not email:
            raise ValueError('Users must have an email address')
        user = self.model(
            email=self.normalize_email(email),
            name=name,
            role=role,
        )
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, name, password=None):
        user = self.create_user(email, name, password, role='doctor')
        user.is_admin = True
        user.save(using=self._db)
        return user


class User(AbstractBaseUser):
    ROLE_CHOICES = [
        ('patient', 'Patient'),
        ('doctor', 'Doctor'),
    ]
    name = models.CharField(max_length=200)
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='patient')
    is_active = models.BooleanField(default=True)
    is_admin = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['name']

    def __str__(self):
        return f'{self.name} ({self.role})'

    def has_perm(self, perm, obj=None):
        return True

    def has_module_perms(self, app_label):
        return True

    @property
    def is_staff(self):
        return self.is_admin


class PatientProfile(models.Model):
    DIABETES_TYPES = [
        ('T1', 'Type 1'),
        ('T2', 'Type 2'),
        ('G', 'Gestational'),
        ('P', 'Prediabetes'),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    age = models.IntegerField(null=True, blank=True)
    weight = models.FloatField(null=True, blank=True, help_text='Weight in kg')
    diabetes_type = models.CharField(max_length=2, choices=DIABETES_TYPES, default='T2')
    target_glucose_min = models.FloatField(default=70.0, help_text='Lower bound in mg/dL')
    target_glucose_max = models.FloatField(default=180.0, help_text='Upper bound in mg/dL')
    doctor = models.ForeignKey(
        User, null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name='patients',
        limit_choices_to={'role': 'doctor'}
    )

    def __str__(self):
        return f'Profile: {self.user.name}'


class CGMReading(models.Model):
    SOURCE_CHOICES = [
        ('simulated', 'Simulated'),
        ('device', 'Device'),
    ]
    TREND_CHOICES = [
        ('rising_fast', 'Rising Fast (>2 mg/dL/min)'),
        ('rising', 'Rising (1-2 mg/dL/min)'),
        ('stable', 'Stable'),
        ('falling', 'Falling (1-2 mg/dL/min)'),
        ('falling_fast', 'Falling Fast (>2 mg/dL/min)'),
    ]
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='cgm_readings')
    glucose_value = models.FloatField(help_text='Glucose concentration in mg/dL')
    trend = models.CharField(max_length=20, choices=TREND_CHOICES, default='stable')
    timestamp = models.DateTimeField(default=timezone.now)
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default='simulated')

    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['patient', 'timestamp']),
            models.Index(fields=['patient', '-timestamp']),
        ]

    def __str__(self):
        return f'{self.patient.name}: {self.glucose_value} mg/dL @ {self.timestamp}'


class InsulinLog(models.Model):
    SOURCE_CHOICES = [
        ('device', 'ESP32 Device'),
        ('manual', 'Manual Entry'),
    ]
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='insulin_logs')
    dose_units = models.FloatField(help_text='Insulin dose in units')
    device_id = models.CharField(max_length=100, blank=True, default='')
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default='device')
    timestamp = models.DateTimeField(default=timezone.now)
    notes = models.TextField(blank=True, default='')

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f'{self.patient.name}: {self.dose_units}u @ {self.timestamp}'


class Alert(models.Model):
    ALERT_TYPES = [
        ('hypo', 'Hypoglycemia'),
        ('hyper', 'Hyperglycemia'),
        ('missing', 'Missing Data'),
        ('rapid_drop', 'Rapid Drop'),
        ('rapid_rise', 'Rapid Rise'),
    ]
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='alerts')
    alert_type = models.CharField(max_length=20, choices=ALERT_TYPES)
    message = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    resolved = models.BooleanField(default=False)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f'{self.alert_type} for {self.patient.name}'


class DoctorNote(models.Model):
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='patient_notes')
    doctor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='doctor_notes')
    note_text = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f'Note by Dr.{self.doctor.name} for {self.patient.name}'


class DeviceKey(models.Model):
    device_id = models.CharField(max_length=100, unique=True)
    api_key = models.CharField(max_length=64, unique=True, blank=True)
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='devices')
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    last_seen = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.api_key:
            self.api_key = secrets.token_hex(32)
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.device_id} -> {self.patient.name}'

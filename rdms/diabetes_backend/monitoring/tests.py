from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from .models import User, PatientProfile, CGMReading, DeviceKey
from .simulation import simulate_glucose_step, calculate_trend


class AuthTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.register_url = '/api/auth/register/'
        self.login_url = '/api/auth/login/'

    def test_register_patient(self):
        res = self.client.post(self.register_url, {
            'name': 'Alice Patient',
            'email': 'alice@test.com',
            'password': 'testpass123',
            'role': 'patient',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertIn('access', res.data)
        self.assertIn('refresh', res.data)
        self.assertEqual(res.data['user']['role'], 'patient')

    def test_register_creates_patient_profile(self):
        self.client.post(self.register_url, {
            'name': 'Bob Patient', 'email': 'bob@test.com',
            'password': 'testpass123', 'role': 'patient',
        }, format='json')
        user = User.objects.get(email='bob@test.com')
        self.assertTrue(PatientProfile.objects.filter(user=user).exists())

    def test_login_valid(self):
        User.objects.create_user('test@test.com', 'Test User', 'pass1234', 'patient')
        res = self.client.post(self.login_url, {
            'email': 'test@test.com', 'password': 'pass1234'
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn('access', res.data)

    def test_login_invalid(self):
        res = self.client.post(self.login_url, {
            'email': 'nobody@test.com', 'password': 'wrong'
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


class SimulationTests(TestCase):
    def test_glucose_stays_in_range(self):
        glucose = 100.0
        for step in range(288):  # 24 hours
            hour = (step * 5 / 60) % 24
            glucose = simulate_glucose_step(glucose, hour)
            self.assertGreaterEqual(glucose, 40.0)
            self.assertLessEqual(glucose, 400.0)

    def test_trend_rising_fast(self):
        self.assertEqual(calculate_trend(130, 110), 'rising_fast')

    def test_trend_rising(self):
        self.assertEqual(calculate_trend(110, 103), 'rising')

    def test_trend_stable(self):
        self.assertEqual(calculate_trend(100, 98), 'stable')

    def test_trend_falling(self):
        self.assertEqual(calculate_trend(90, 97), 'falling')

    def test_trend_falling_fast(self):
        self.assertEqual(calculate_trend(70, 90), 'falling_fast')

    def test_trend_no_previous(self):
        self.assertEqual(calculate_trend(100, None), 'stable')


class CGMAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.patient = User.objects.create_user('p@test.com', 'Patient', 'pass1234', 'patient')
        PatientProfile.objects.create(user=self.patient)
        res = self.client.post('/api/auth/login/', {
            'email': 'p@test.com', 'password': 'pass1234'
        }, format='json')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {res.data["access"]}')

    def test_cgm_empty(self):
        res = self.client.get('/api/patient/cgm/')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data, [])

    def test_latest_glucose_not_found(self):
        res = self.client.get('/api/patient/cgm/latest/')
        self.assertEqual(res.status_code, 404)

    def test_latest_glucose_found(self):
        CGMReading.objects.create(patient=self.patient, glucose_value=110.5, trend='stable')
        res = self.client.get('/api/patient/cgm/latest/')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['glucose_value'], 110.5)


class ESP32Tests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.patient = User.objects.create_user('esp@test.com', 'ESP Patient', 'pass1234', 'patient')
        self.device = DeviceKey.objects.create(device_id='pump_test', patient=self.patient)

    def test_valid_injection_log(self):
        res = self.client.post(
            '/api/insulin/log/',
            {'device_id': 'pump_test', 'patient_id': self.patient.id, 'dose_units': 4.5},
            format='json',
            HTTP_X_DEVICE_API_KEY=self.device.api_key,
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data['dose_units'], 4.5)

    def test_invalid_api_key(self):
        res = self.client.post(
            '/api/insulin/log/',
            {'device_id': 'pump_test', 'patient_id': self.patient.id, 'dose_units': 4.5},
            format='json',
            HTTP_X_DEVICE_API_KEY='wrong-key',
        )
        self.assertEqual(res.status_code, 403)

    def test_no_api_key(self):
        res = self.client.post(
            '/api/insulin/log/',
            {'device_id': 'pump_test', 'patient_id': self.patient.id, 'dose_units': 4.5},
            format='json',
        )
        self.assertEqual(res.status_code, 401)

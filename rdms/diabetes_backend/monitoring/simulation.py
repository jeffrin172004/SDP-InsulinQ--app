"""
CGM Glucose Simulation Module
==============================
Generates realistic continuous glucose monitoring (CGM) data using a
simplified physiological model:

    glucose_next = current + meal_effect - insulin_effect + noise

Typical fasting glucose: 80-100 mg/dL
Postprandial peak:       140-180 mg/dL
Hypoglycemia threshold:  < 70 mg/dL
Hyperglycemia threshold: > 180 mg/dL
"""

import math
import random
from django.utils import timezone
from datetime import timedelta
from .models import CGMReading, Alert, User


def calculate_trend(current: float, previous: float | None) -> str:
    """
    Determine CGM trend arrow based on rate of change.
    Rate = change per 5-minute interval.
    """
    if previous is None:
        return 'stable'
    delta = current - previous
    if delta > 15:
        return 'rising_fast'
    elif delta > 5:
        return 'rising'
    elif delta < -15:
        return 'falling_fast'
    elif delta < -5:
        return 'falling'
    else:
        return 'stable'


def meal_spike(hour_of_day: float) -> float:
    """
    Simulate glucose rise from meals.
    Breakfast ~07:30, Lunch ~12:30, Dinner ~19:30
    Uses Gaussian curve around each meal time.
    """
    meal_times = [7.5, 12.5, 19.5]
    effect = 0.0
    for meal_hour in meal_times:
        time_diff = abs(hour_of_day - meal_hour)
        # Gaussian peak: max 30 mg/dL, decays over ~2 hours
        effect += 30.0 * math.exp(-(time_diff ** 2) / 0.5)
    return effect


def simulate_glucose_step(current: float, hour_of_day: float) -> float:
    """
    Advance glucose by one 5-minute step.

    Components:
      + meal_effect: Gaussian spike around meal times
      - insulin_effect: Mean-reversion towards 120 mg/dL (basal insulin)
      + noise: Gaussian random walk (sigma=4 mg/dL)
    """
    meal_effect = meal_spike(hour_of_day)
    insulin_effect = (current - 120.0) * 0.05
    noise = random.gauss(0, 4)

    next_val = current + meal_effect - insulin_effect + noise

    # Clamp to physiological bounds
    return max(40.0, min(400.0, next_val))


def check_and_create_alerts(patient: User, glucose: float, timestamp) -> None:
    """Create alert records for out-of-range glucose values."""
    if glucose < 70:
        # Avoid duplicate alerts within 15 minutes
        recent = Alert.objects.filter(
            patient=patient,
            alert_type='hypo',
            timestamp__gte=timestamp - timedelta(minutes=15),
            resolved=False,
        ).exists()
        if not recent:
            Alert.objects.create(
                patient=patient,
                alert_type='hypo',
                message=f'Hypoglycemia detected: {glucose:.1f} mg/dL at {timestamp.strftime("%H:%M UTC")}',
            )
    elif glucose > 180:
        recent = Alert.objects.filter(
            patient=patient,
            alert_type='hyper',
            timestamp__gte=timestamp - timedelta(minutes=15),
            resolved=False,
        ).exists()
        if not recent:
            Alert.objects.create(
                patient=patient,
                alert_type='hyper',
                message=f'Hyperglycemia detected: {glucose:.1f} mg/dL at {timestamp.strftime("%H:%M UTC")}',
            )


def generate_cgm_for_patient(patient: User, count: int = 1) -> list:
    """
    Generate `count` new CGM readings for a patient at 5-minute intervals.
    Readings are stored in the database and alerts are triggered.
    """
    last_reading = CGMReading.objects.filter(patient=patient).first()
    current = last_reading.glucose_value if last_reading else 100.0

    created = []
    for i in range(count):
        ts = timezone.now() - timedelta(minutes=(count - 1 - i) * 5)
        hour = ts.hour + ts.minute / 60.0
        prev_val = current
        current = simulate_glucose_step(current, hour)
        trend = calculate_trend(current, prev_val)

        reading = CGMReading.objects.create(
            patient=patient,
            glucose_value=round(current, 1),
            trend=trend,
            timestamp=ts,
            source='simulated',
        )
        created.append(reading)
        check_and_create_alerts(patient, current, ts)

    return created


def backfill_cgm(patient: User, hours: int = 48) -> list:
    """
    Generate a full backfill of historical CGM data.
    288 readings per 24 hours (one every 5 minutes).
    """
    total = hours * 12  # 12 readings per hour
    return generate_cgm_for_patient(patient, count=total)

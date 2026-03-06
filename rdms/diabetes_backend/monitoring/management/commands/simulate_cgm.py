"""
Management command to simulate CGM glucose readings.

Usage:
    python manage.py simulate_cgm                    # one tick for all patients
    python manage.py simulate_cgm --continuous       # loop every 5 minutes
    python manage.py simulate_cgm --backfill 48      # backfill 48 hours of history
    python manage.py simulate_cgm --patient 3        # target a specific patient ID
"""

import time
from django.core.management.base import BaseCommand
from django.utils import timezone
from monitoring.models import User
from monitoring.simulation import generate_cgm_for_patient, backfill_cgm


class Command(BaseCommand):
    help = 'Simulate CGM glucose data for patient accounts'

    def add_arguments(self, parser):
        parser.add_argument(
            '--backfill', type=int, default=0,
            help='Backfill N hours of historical CGM data for all patients'
        )
        parser.add_argument(
            '--continuous', action='store_true',
            help='Run continuously, generating one reading every 5 minutes'
        )
        parser.add_argument(
            '--patient', type=int, default=None,
            help='Only simulate for a specific patient ID'
        )

    def handle(self, *args, **options):
        if options['patient']:
            try:
                patients = [User.objects.get(id=options['patient'], role='patient')]
            except User.DoesNotExist:
                self.stderr.write(self.style.ERROR(f"No patient with ID {options['patient']}"))
                return
        else:
            patients = list(User.objects.filter(role='patient'))

        if not patients:
            self.stderr.write(self.style.WARNING('No patient accounts found. Create patients first.'))
            return

        if options['backfill'] > 0:
            hours = options['backfill']
            self.stdout.write(f'Backfilling {hours}h of CGM data for {len(patients)} patient(s)...')
            for p in patients:
                readings = backfill_cgm(p, hours=hours)
                self.stdout.write(
                    self.style.SUCCESS(f'  ✓ {p.name}: {len(readings)} readings created')
                )

        elif options['continuous']:
            self.stdout.write(
                self.style.SUCCESS(
                    f'Starting continuous CGM simulation for {len(patients)} patient(s). '
                    'Press Ctrl+C to stop.'
                )
            )
            try:
                while True:
                    for p in patients:
                        readings = generate_cgm_for_patient(p, count=1)
                        g = readings[0].glucose_value
                        t = readings[0].trend
                        self.stdout.write(
                            f'[{timezone.now().strftime("%H:%M:%S")}] '
                            f'{p.name}: {g:.1f} mg/dL ({t})'
                        )
                    time.sleep(300)  # 5 minutes
            except KeyboardInterrupt:
                self.stdout.write(self.style.WARNING('\nSimulation stopped.'))

        else:
            # Single tick
            for p in patients:
                readings = generate_cgm_for_patient(p, count=1)
                g = readings[0].glucose_value
                self.stdout.write(
                    self.style.SUCCESS(f'✓ {p.name}: {g:.1f} mg/dL')
                )

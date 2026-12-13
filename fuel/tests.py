from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from fuel.forms import PumpForm
from fuel.models import Car, FuelTransaction, Pump


class FuelDispensingTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(
            username='pump-staff',
            password='test-password',
            is_staff=True,
        )
        self.car = Car.objects.create(
            license_plate='TEST-100',
            owner_name='Test Owner',
            phone_number='0123456789',
            vehicle_type='car',
        )
        self.pump = Pump.objects.create(
            pump_name='Test Pump',
            location='Test Location',
            license_number='PUMP-100',
            available_stock=40,
        )
        self.client.force_login(self.staff)

    def dispense(self, amount):
        return self.client.post(
            reverse('dashboard'),
            {
                'plate_number': self.car.license_plate,
                'pump_id': self.pump.pk,
                'fuel_amount': amount,
            },
        )

    def test_partial_dispenses_can_use_remaining_daily_quota(self):
        self.dispense('5.0')
        response = self.dispense('5.0')

        self.assertEqual(FuelTransaction.objects.filter(car=self.car).count(), 2)
        self.pump.refresh_from_db()
        self.assertEqual(self.pump.available_stock, 30)
        self.assertEqual(response.context['remaining_fuel'], 5)

    def test_negative_amount_is_rejected_without_changing_stock(self):
        response = self.dispense('-2.0')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(FuelTransaction.objects.filter(car=self.car).count(), 0)
        self.pump.refresh_from_db()
        self.assertEqual(self.pump.available_stock, 40)

    def test_eligibility_check_uses_today_remaining_quota(self):
        self.dispense('5.0')

        response = self.client.get(
            reverse('check-fuel'),
            {'license_plate': self.car.license_plate},
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('10.0 L', response.content.decode())

    def test_pump_form_rejects_negative_stock(self):
        form = PumpForm({
            'pump_name': 'Invalid Pump',
            'location': 'Test Location',
            'license_number': 'PUMP-NEGATIVE',
            'available_stock': '-1',
        })

        self.assertFalse(form.is_valid())

    def test_pump_form_allows_stock_to_be_unknown(self):
        form = PumpForm({
            'pump_name': 'Unknown Stock Pump',
            'location': 'Test Location',
            'license_number': '',
            'available_stock': '',
        })

        self.assertTrue(form.is_valid(), form.errors)
        pump = form.save()
        self.assertIsNone(pump.available_stock)
        self.assertIsNone(pump.license_number)

    def test_pump_list_filters_by_district_or_area(self):
        Pump.objects.create(
            pump_name='Dhaka Pump',
            location='Dhanmondi, Dhaka',
            license_number='PUMP-DHAKA',
            available_stock=120,
        )

        response = self.client.get(
            reverse('pump_list_view'),
            {'area': 'Dhanmondi'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            list(response.context['pumps'].values_list('pump_name', flat=True)),
            ['Dhaka Pump'],
        )

    def test_staff_can_update_pump_stock(self):
        self.pump.available_stock = None
        self.pump.save(update_fields=['available_stock', 'stock_updated_at'])

        response = self.client.post(
            reverse('update_pump_stock', args=[self.pump.pk]),
            {'available_stock': '25.5', 'area': 'Test'},
        )

        self.assertRedirects(
            response,
            f"{reverse('pump_list_view')}?area=Test",
        )
        self.pump.refresh_from_db()
        self.assertEqual(self.pump.available_stock, 25.5)

    def test_unknown_stock_is_not_dispensed(self):
        self.pump.available_stock = None
        self.pump.save(update_fields=['available_stock', 'stock_updated_at'])

        response = self.dispense('5.0')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(FuelTransaction.objects.filter(car=self.car).count(), 0)
        self.assertIn('Stock is not reported', response.context['message'])

    def test_non_staff_cannot_update_pump_stock(self):
        user = User.objects.create_user(
            username='regular-user',
            password='test-password',
        )
        self.client.force_login(user)

        response = self.client.post(
            reverse('update_pump_stock', args=[self.pump.pk]),
            {'available_stock': '25'},
        )

        self.assertRedirects(
            response,
            f"{reverse('sign_in')}?next=/pump/{self.pump.pk}/stock/",
        )
        self.pump.refresh_from_db()
        self.assertEqual(self.pump.available_stock, 40)

    def test_non_staff_cannot_access_fuel_dashboard(self):
        user = User.objects.create_user(
            username='regular-user',
            password='test-password',
        )
        self.client.force_login(user)

        response = self.client.get(reverse('dashboard'))

        self.assertRedirects(response, f"{reverse('sign_in')}?next=%2F")

    def test_fuel_history_is_limited_to_logged_in_users_car(self):
        FuelTransaction.objects.create(
            car=self.car,
            pump=self.pump,
            fuel_amount=2,
            next_eligible_date='2026-12-14T00:00:00Z',
        )
        other_car = Car.objects.create(
            license_plate='TEST-200',
            owner_name='Other Owner',
            phone_number='0123456788',
            vehicle_type='bike',
        )
        FuelTransaction.objects.create(
            car=other_car,
            pump=self.pump,
            fuel_amount=1,
            next_eligible_date='2026-12-14T00:00:00Z',
        )
        owner = User.objects.create_user(
            username='car-owner',
            password='test-password',
        )
        self.car.user = owner
        self.car.save(update_fields=['user'])
        self.client.force_login(owner)

        response = self.client.get(reverse('fuel_history'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['fuel_history']), 1)
        self.assertEqual(response.context['fuel_history'][0].car, self.car)

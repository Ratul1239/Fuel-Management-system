from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from fuel.models import Car, FuelTransaction, Pump


class UserDashboardTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='car-owner',
            password='test-password',
        )
        self.car = Car.objects.create(
            user=self.user,
            license_plate='OWNER-100',
            owner_name='Vehicle Owner',
            phone_number='0123456789',
            vehicle_type='car',
        )
        self.pump = Pump.objects.create(
            pump_name='Test Pump',
            location='Test Location',
            license_number='PUMP-200',
            available_stock=40,
        )

    def test_dashboard_uses_fuel_transactions_for_quota(self):
        FuelTransaction.objects.create(
            car=self.car,
            pump=self.pump,
            fuel_amount=3,
            next_eligible_date='2026-12-14T00:00:00Z',
        )
        self.client.force_login(self.user)

        response = self.client.get(reverse('my-dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_taken_today'], 3)
        self.assertEqual(response.context['remaining_fuel'], 12)

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse('my-dashboard'))

        self.assertRedirects(
            response,
            f"{reverse('sign_in')}?next={reverse('my-dashboard')}",
        )

    def test_staff_sign_in_redirects_to_fuel_dashboard(self):
        User.objects.create_user(
            username='pump-staff',
            password='test-password',
            is_staff=True,
        )

        response = self.client.post(
            reverse('sign_in'),
            {'username': 'pump-staff', 'password': 'test-password'},
        )

        self.assertRedirects(response, reverse('dashboard'))

    def test_language_switch_translates_registration_form(self):
        response = self.client.post(
            reverse('set_language'),
            {'language': 'bn', 'next': reverse('sign_up')},
        )
        self.assertRedirects(response, reverse('sign_up'))

        response = self.client.get(reverse('sign_up'))
        self.assertContains(response, "আপনার গাড়ি নিবন্ধন করুন")
        self.assertContains(response, "মোটরসাইকেল")
        self.assertContains(response, "কমপক্ষে ৮ অক্ষরের পাসওয়ার্ড দিন।")
        self.assertEqual(response.context['LANGUAGE_CODE'], 'bn')

        response = self.client.post(
            reverse('set_language'),
            {'language': 'en', 'next': reverse('sign_up')},
        )
        self.assertRedirects(response, reverse('sign_up'))

        response = self.client.get(reverse('sign_up'))
        self.assertContains(response, "Register your vehicle")
        self.assertEqual(response.context['LANGUAGE_CODE'], 'en')

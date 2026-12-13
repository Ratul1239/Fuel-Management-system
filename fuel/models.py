from django.db import models
from django.contrib.auth.models import User # ইউজারের সাথে কানেক্ট করার জন্য এটি ইমপোর্ট করতে হবে
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


DAILY_FUEL_LIMITS = {
    'bike': 5.0,
    'car': 15.0,
    'truck': 20.0,
    'bus': 20.0,
}

class Car(models.Model):
    VEHICLE_TYPES = [
        ('bike', _('Bike')),
        ('car', _('Car')),
        ('truck', _('Truck')),
        ('bus', _('Bus')),
    ]
    
    # --- নতুন যোগ করা তেলের অপশন ---
    FUEL_CHOICES = [
        ('petrol', _('Petrol')),
        ('octane', _('Octane')),
        ('diesel', _('Diesel')),
        ('cng', _('CNG')),
    ]

    # ইউজারের সাথে গাড়িটি লিংক করে দেওয়া হলো
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True)
    
    license_plate = models.CharField(max_length=50, unique=True)
    owner_name = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=15)
    vehicle_type = models.CharField(max_length=20, choices=VEHICLE_TYPES)
    profile_pic = models.ImageField(upload_to='profile_pics/', null=True, blank=True)
    
    # --- নতুন যোগ করা তেলের ফিল্ড ---
    fuel_type = models.CharField(max_length=20, choices=FUEL_CHOICES, default='octane')

    def __str__(self):
        return f"{self.license_plate} ({self.get_vehicle_type_display()})"

class Pump(models.Model):
    pump_name = models.CharField(max_length=100)
    location = models.CharField(max_length=255)
    license_number = models.CharField(max_length=50, unique=True, blank=True, null=True)
    available_stock = models.FloatField(blank=True, null=True)
    stock_updated_at = models.DateTimeField(auto_now=True)
    source_reference = models.URLField(
        max_length=255,
        blank=True,
        null=True,
        unique=True,
    )

    def __str__(self):
        return self.pump_name

    @property
    def stock_is_known(self):
        return self.available_stock is not None

class FuelTransaction(models.Model):
    car = models.ForeignKey(Car, on_delete=models.CASCADE)
    pump = models.ForeignKey(Pump, on_delete=models.CASCADE)
    fuel_amount = models.FloatField()
    transaction_date = models.DateTimeField(auto_now_add=True)
    next_eligible_date = models.DateTimeField()

    def __str__(self):
        return f"{self.car.license_plate} nilo {self.fuel_amount}L"

class FuelLog(models.Model):
    car = models.ForeignKey(Car, on_delete=models.CASCADE)
    amount_taken = models.FloatField(help_text="কত লিটার তেল নেওয়া হয়েছে")
    # auto_now_add=True দিলে যে দিন তেল নেবে, সেদিনের তারিখ অটোমেটিক সেভ হয়ে যাবে
    date = models.DateField(default=timezone.now) 

    def __str__(self):
        return f"{self.car.license_plate} - {self.amount_taken}L on {self.date}"
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from django.utils.translation import gettext_lazy as _
from fuel.models import Car 

class CustomSignUpForm(UserCreationForm):
    # --- নতুন যোগ করা ফিল্ড ---
    owner_name = forms.CharField(max_length=100, required=True, label=_("Owner name"))
    phone_number = forms.CharField(max_length=15, required=True, label=_("Phone number"))
    license_plate = forms.CharField(max_length=50, required=True, label=_("Vehicle license number"))
    
    # 🌟 নতুন: ছবির জন্য ফিল্ড যোগ করা হলো (required=False দেওয়া হয়েছে যাতে ছবি না দিলেও ফর্ম সাবমিট হয়) 🌟
    profile_pic = forms.ImageField(required=False, label=_("Upload profile picture"))
    
    VEHICLE_CHOICES = [
        ('bike', _("Bike")),
        ('car', _("Car")),
        ('truck', _("Truck")),
        ('bus', _("Bus")),
    ]
    vehicle_type = forms.ChoiceField(choices=VEHICLE_CHOICES, required=True, label=_("Vehicle type"))

    FUEL_CHOICES = [
        ('petrol', _("Petrol")),
        ('octane', _("Octane")),
        ('diesel', _("Diesel")),
        ('cng', _("CNG")),
    ]
    fuel_type = forms.ChoiceField(choices=FUEL_CHOICES, required=True, label=_("Required fuel type"))

    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].help_text = _(
            "Use up to 150 characters. Letters, numbers, and @/./+/-/_ are allowed."
        )
        self.fields['password1'].help_text = _(
            "Use at least 8 characters. Avoid common passwords and personal details."
        )
        self.fields['password2'].help_text = _(
            "Enter the same password again to confirm it."
        )
        
    def clean_license_plate(self):
        l_plate = self.cleaned_data.get('license_plate')
        
        # ডাটাবেজে চেক করছি এই লাইসেন্স নাম্বারের কোনো গাড়ি আগে থেকে আছে কি না
        if Car.objects.filter(license_plate=l_plate).exists():
            raise forms.ValidationError(
                _("A vehicle with this license plate is already registered.")
            )
            
        # ভ্যালিডেশন পাস করলে লাইসেন্স নাম্বারটা রিটার্ন করতে হবে
        return l_plate
from decimal import Decimal

from django import forms
from django.utils.translation import gettext_lazy as _

from fuel.models import Pump

class PumpForm(forms.ModelForm):
    available_stock = forms.FloatField(
        min_value=0,
        required=False,
        label=_("Available stock (liters)"),
    )

    class Meta:
        model = Pump
        fields = ['pump_name', 'location', 'license_number', 'available_stock']
        labels = {
            'pump_name': _("Pump name"),
            'location': _("Location"),
            'license_number': _("License number (if known)"),
        }


class FuelDispenseForm(forms.Form):
    plate_number = forms.CharField(max_length=50, label=_("License plate"))
    pump_id = forms.ModelChoiceField(queryset=Pump.objects.all(), label=_("Pump"))
    fuel_amount = forms.DecimalField(
        min_value=Decimal('0.1'),
        max_digits=7,
        decimal_places=1,
        label=_("Fuel amount (liters)"),
    )


class PumpStockUpdateForm(forms.Form):
    available_stock = forms.DecimalField(
        min_value=Decimal('0'),
        max_digits=10,
        decimal_places=1,
        label=_("Available stock (liters)"),
    )
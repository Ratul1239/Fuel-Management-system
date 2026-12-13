from django.contrib import admin
from fuel.models import Car,Pump,FuelTransaction


# Register your models here.
admin.site.register(Car)
admin.site.register(Pump)
admin.site.register(FuelTransaction)

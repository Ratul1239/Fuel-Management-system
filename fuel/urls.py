from django.urls import path

from fuel.views import (
    add_pump_view,
    check_fuel_eligibility,
    dashboard_view,
    fuel_history,
    pump_list_view,
    update_pump_stock_view,
)

urlpatterns = [
    path('check-fuel/', check_fuel_eligibility, name='check-fuel'),
    path('', dashboard_view, name='dashboard'),
    path('pump_list/', pump_list_view, name='pump_list_view'),
    path(
        'pump/<int:pump_id>/stock/',
        update_pump_stock_view,
        name='update_pump_stock',
    ),
    path('fuel_history/', fuel_history, name='fuel_history'),
    path('add_pump/', add_pump_view, name='add_pump_view'),
]


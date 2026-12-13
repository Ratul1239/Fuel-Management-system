from datetime import timedelta
from urllib.parse import urlencode

from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db import transaction
from django.db.models import Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _

from fuel.forms import FuelDispenseForm, PumpForm, PumpStockUpdateForm
from fuel.models import DAILY_FUEL_LIMITS, Car, FuelTransaction, Pump


def _update_car_quota(context, car, today):
    daily_limit = DAILY_FUEL_LIMITS[car.vehicle_type]
    total_taken_today = FuelTransaction.objects.filter(
        car=car,
        transaction_date__date=today,
    ).aggregate(total=Sum('fuel_amount'))['total'] or 0.0

    context.update({
        'car': car,
        'daily_limit': daily_limit,
        'total_taken_today': total_taken_today,
        'remaining_fuel': max(daily_limit - total_taken_today, 0),
    })


@user_passes_test(lambda user: user.is_staff, login_url='sign_in')
def check_fuel_eligibility(request):
    license_plate = request.GET.get('license_plate', '').strip()
    if not license_plate:
        return HttpResponse(
            _("A license plate is required."),
            status=400,
            content_type='text/plain',
        )

    try:
        car = Car.objects.get(license_plate=license_plate)
    except Car.DoesNotExist:
        return HttpResponse(
            _("No vehicle is registered with this license plate."),
            status=404,
            content_type='text/plain',
        )

    today = timezone.localdate()
    daily_limit = DAILY_FUEL_LIMITS[car.vehicle_type]
    total_taken_today = FuelTransaction.objects.filter(
        car=car,
        transaction_date__date=today,
    ).aggregate(total=Sum('fuel_amount'))['total'] or 0.0
    remaining_fuel = max(daily_limit - total_taken_today, 0)
    if remaining_fuel:
        message = _("Vehicle %(plate)s can receive fuel. Remaining quota: %(amount)s L.") % {
            'plate': car.license_plate,
            'amount': remaining_fuel,
        }
    else:
        message = _("Today's fuel quota is exhausted for %(plate)s.") % {
            'plate': car.license_plate,
        }
    return HttpResponse(message, content_type='text/plain')


@user_passes_test(lambda user: user.is_staff, login_url='sign_in')
def dashboard_view(request):
    today = timezone.localdate()
    today_fuel_sum = FuelTransaction.objects.filter(
        transaction_date__date=today
    ).aggregate(total=Sum('fuel_amount'))['total'] or 0.0
    context = {
        'total_cars': Car.objects.count(),
        'total_pumps': Pump.objects.count(),
        'today_fuel_sum': round(today_fuel_sum, 1),
        'pumps': Pump.objects.all(),
        'search_active': False,
    }

    form = None
    search_query = request.GET.get('search_license', '').strip()
    if request.method == 'POST':
        form = FuelDispenseForm(request.POST)
        search_query = request.POST.get('plate_number', '').strip()
        context['fuel_issue_form'] = form
        context['search_active'] = True
        context['search_query'] = search_query

    if search_query:
        context['search_active'] = True
        context['search_query'] = search_query
        try:
            car = Car.objects.get(license_plate=search_query)
            _update_car_quota(context, car, today)
        except Car.DoesNotExist:
            context['error_message'] = _("No vehicle found with this license plate.")

    if form is not None:
        if not form.is_valid():
            context['message'] = _("Enter a valid fuel amount and select a pump.")
            context['is_eligible'] = False
        else:
            plate_number = form.cleaned_data['plate_number'].strip()
            requested_amount = float(form.cleaned_data['fuel_amount'])
            try:
                with transaction.atomic():
                    car = Car.objects.select_for_update().get(
                        license_plate=plate_number
                    )
                    pump = Pump.objects.select_for_update().get(
                        pk=form.cleaned_data['pump_id'].pk
                    )
                    _update_car_quota(context, car, today)

                    if requested_amount > context['remaining_fuel']:
                        context['message'] = _(
                            "Request denied. Remaining quota is %(amount)s L."
                        ) % {'amount': context['remaining_fuel']}
                        context['is_eligible'] = False
                    elif pump.available_stock is None:
                        context['message'] = _(
                            "Stock is not reported for %(pump)s. Update it before dispensing."
                        ) % {'pump': pump.pump_name}
                        context['is_eligible'] = False
                    elif pump.available_stock < requested_amount:
                        context['message'] = _(
                            "Not enough stock in %(pump)s. Available: %(amount)s L."
                        ) % {
                            'pump': pump.pump_name,
                            'amount': pump.available_stock,
                        }
                        context['is_eligible'] = False
                    else:
                        FuelTransaction.objects.create(
                            car=car,
                            pump=pump,
                            fuel_amount=requested_amount,
                            next_eligible_date=timezone.now() + timedelta(days=1),
                        )
                        pump.available_stock -= requested_amount
                        pump.save(update_fields=[
                            'available_stock',
                            'stock_updated_at',
                        ])
                        context['message'] = _(
                            "%(amount)s L fuel dispensed from %(pump)s."
                        ) % {
                            'amount': requested_amount,
                            'pump': pump.pump_name,
                        }
                        context['is_eligible'] = True
                        _update_car_quota(context, car, today)
                        context['today_fuel_sum'] = round(
                            FuelTransaction.objects.filter(
                                transaction_date__date=today
                            ).aggregate(total=Sum('fuel_amount'))['total'] or 0.0,
                            1,
                        )
            except Car.DoesNotExist:
                context['error_message'] = _("Vehicle not found.")
                context['is_eligible'] = False
            except Pump.DoesNotExist:
                context['error_message'] = _("Invalid pump.")
                context['is_eligible'] = False

        return render(request, 'dashboard.html', context)

    return render(request, 'dashboard.html', context)


def pump_list_view(request):
    area = request.GET.get('area', '').strip()
    pump_list = Pump.objects.all().order_by('pump_name')
    if area:
        pump_list = pump_list.filter(location__icontains=area)
    return render(request, 'pump_list.html', {
        'pumps': pump_list,
        'area': area,
    })


@user_passes_test(lambda user: user.is_staff, login_url='sign_in')
def update_pump_stock_view(request, pump_id):
    if request.method != 'POST':
        return redirect('pump_list_view')

    pump = get_object_or_404(Pump, pk=pump_id)
    form = PumpStockUpdateForm(request.POST)
    area = request.POST.get('area', '').strip()
    if form.is_valid():
        pump.available_stock = float(form.cleaned_data['available_stock'])
        pump.save(update_fields=['available_stock', 'stock_updated_at'])
        messages.success(
            request,
            _("Stock updated for %(pump)s.") % {'pump': pump.pump_name},
        )
    else:
        messages.error(request, _("Enter a valid stock amount (0 or more liters)."))

    list_url = reverse('pump_list_view')
    if area:
        list_url = f'{list_url}?{urlencode({"area": area})}'
    return redirect(list_url)


@login_required(login_url='sign_in')
def fuel_history(request):
    try:
        car = request.user.car
    except Car.DoesNotExist:
        transactions = FuelTransaction.objects.none()
    else:
        transactions = FuelTransaction.objects.filter(car=car).select_related(
            'pump'
        ).order_by('-transaction_date')

    return render(request, 'fuel_history.html', {'fuel_history': transactions})


@user_passes_test(lambda user: user.is_superuser, login_url='sign_in')
def add_pump_view(request):
    if request.method == 'POST':
        form = PumpForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('pump_list_view')
    else:
        form = PumpForm()

    return render(request, 'add_form.html', {'form': form})

from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth import authenticate, login, logout
from django.db import transaction
from django.db.models import Sum
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from fuel.models import DAILY_FUEL_LIMITS, Car, FuelTransaction
from users.forms import CustomSignUpForm


@login_required(login_url='sign_in')
def user_dashboard(request):
    try:
        car = request.user.car
    except Car.DoesNotExist:
        return render(
            request,
            'user_dashboard.html',
            {'error': _('No vehicle is registered for this account.')},
        )

    today = timezone.localdate()
    daily_limit = DAILY_FUEL_LIMITS[car.vehicle_type]
    transactions_today = FuelTransaction.objects.filter(
        car=car,
        transaction_date__date=today,
    )
    total_taken_today = transactions_today.aggregate(
        total=Sum('fuel_amount')
    )['total'] or 0

    remaining_fuel = max(daily_limit - total_taken_today, 0)

    context = {
        'car': car,
        'daily_limit': daily_limit,
        'total_taken_today': total_taken_today,
        'remaining_fuel': remaining_fuel,
        'date_today': today,
        'qr_data': {
            'name': car.owner_name,
            'phone': car.phone_number,
            'license': car.license_plate,
            'type': car.vehicle_type,
            'fuel': car.fuel_type,
        },
    }
    return render(request, 'user_dashboard.html', context)


@transaction.atomic
def sign_up(request):
    if request.method == 'POST':
        form = CustomSignUpForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()
            Car.objects.create(
                user=user,
                owner_name=form.cleaned_data['owner_name'],
                phone_number=form.cleaned_data['phone_number'],
                license_plate=form.cleaned_data['license_plate'],
                vehicle_type=form.cleaned_data['vehicle_type'],
                fuel_type=form.cleaned_data['fuel_type'],
                profile_pic=form.cleaned_data['profile_pic'],
            )
            login(request, user)
            return redirect('my-dashboard')
    else:
        form = CustomSignUpForm()

    return render(request, 'sign_up.html', {'form': form})


def sign_in(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = authenticate(
                username=form.cleaned_data['username'],
                password=form.cleaned_data['password'],
            )
            if user is not None:
                login(request, user)
                if user.is_staff:
                    return redirect('dashboard')
                return redirect('my-dashboard')
    else:
        form = AuthenticationForm()

    return render(request, 'sign_in.html', {'form': form})


@require_POST
def logout_(request):
    logout(request)
    return redirect('sign_in')
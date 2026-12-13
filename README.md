# Fuel Management System

Django web app for vehicle registration, daily fuel eligibility, fuel transactions, and fuel-pump stock lookup. The interface supports English and Bengali.

## Features

- User sign-up with one registered vehicle per user.
- Staff dashboard to check vehicle eligibility and record fuel dispenses.
- Daily limits: bike 5 L, car 15 L, truck 20 L, bus 20 L.
- Fuel transaction history for the signed-in vehicle owner.
- Public pump directory searchable by district or area text.
- Pump staff can report stock manually; stock is reduced when a dispense is recorded in this app.
- Stock is shown as unknown until someone reports it. The app does not receive live stock data from fuel stations.
- English/Bengali language switch.
- Admin-managed accounts, vehicles, pumps, and transactions.

The pump directory is not a complete nationwide database. Some mapped entries come from OpenStreetMap and include attribution in the directory. Verify station details before travelling.

## Requirements

The current environment was tested with:

- Python 3.13
- Django 6.0.4
- PostgreSQL driver `psycopg2-binary` 2.9.12
- Pillow 12.2.0
- A running PostgreSQL server

Install the Python packages in a virtual environment:

```powershell
py -3.13 -m venv env
.\env\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Local development (Windows)

1. Copy the example configuration:

   ```powershell
   Copy-Item Fuel_Mainpulate\local_settings.example.py Fuel_Mainpulate\local_settings.py
   ```

2. Edit `Fuel_Mainpulate\local_settings.py`:
   - Generate a random Django key with:

     ```powershell
     python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
     ```

     Put the generated value in `SECRET_KEY`.
   - Set the local PostgreSQL database name, user, and password.
   - Keep `DEBUG = True` and the local hosts for development only.

   `local_settings.py` is excluded by `.gitignore`; never commit it or share its secret values.

3. Create the PostgreSQL database and user, then run migrations:

   ```powershell
   python manage.py migrate
   python manage.py createsuperuser
   ```

4. Start the development server:

   ```powershell
   python manage.py runserver
   ```

   Open `http://127.0.0.1:8000/`.

## Main pages

| URL | Purpose |
| --- | --- |
| `/` | Staff fuel dashboard |
| `/users/sign_up/` | Register a user and vehicle |
| `/users/sign_in/` | Sign in |
| `/users/my-dashboard/` | Vehicle owner's dashboard |
| `/fuel_history/` | Signed-in owner's fuel history |
| `/pump_list/` | Search pumps by district or area and view reported stock |
| `/add_pump/` | Add a pump (superuser only) |
| `/admin/` | Django administration |

Fuel dispensing and stock updates require staff access. Pump lookup is text-based, not GPS distance-based. Staff should update stock when the station reports a new amount.

## Production environment

Set `DJANGO_ENV=production` in the hosting environment (Vercel automatically selects production mode when `VERCEL=1`). Do not copy `local_settings.py` to production. Set these environment variables in the hosting provider's secret/configuration panel:

| Variable | Purpose |
| --- | --- |
| `DJANGO_SECRET_KEY` | Long, random Django secret |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hostnames, without `https://` |
| `DJANGO_DEBUG` | Defaults to `false` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Comma-separated full origins, e.g. `https://fuel.example.com` |
| `DATABASE_URL` | PostgreSQL connection URL; use this or the individual `DB_*` values below |
| `DB_NAME` | PostgreSQL database name (if `DATABASE_URL` is not set) |
| `DB_USER` | PostgreSQL user (if `DATABASE_URL` is not set) |
| `DB_PASSWORD` | PostgreSQL password (if `DATABASE_URL` is not set) |
| `DB_HOST` | PostgreSQL host (if `DATABASE_URL` is not set) |
| `DB_PORT` | PostgreSQL port (if `DATABASE_URL` is not set) |
| `DJANGO_SECURE_SSL_REDIRECT` | Defaults to `true`; production should use HTTPS |
| `DJANGO_SECURE_HSTS_SECONDS` | Defaults to `0`; enable only after HTTPS is confirmed |

Then run:

```powershell
python manage.py check --deploy
python manage.py migrate
python manage.py collectstatic
```

Serve `staticfiles/` and uploaded `media/` through the production web server or storage service. Rotate any credentials that were previously stored in source code before deployment. Configure HSTS only after the HTTPS domain and proxy are verified.

### Deploying on Vercel

Vercel detects the project from `manage.py`, installs packages from `requirements.txt`, and uses the Python version in `.python-version`. Add the production environment variables above in the Vercel project settings for every environment you will deploy (Preview and Production). Use your actual Vercel domain in `DJANGO_ALLOWED_HOSTS` and `DJANGO_CSRF_TRUSTED_ORIGINS`. When Vercel sets `VERCEL=1`, settings automatically select production mode.

Vercel automatically collects and serves static files because `STATIC_ROOT` is configured. Uploaded profile images need persistent object storage; files written to a Vercel function's local filesystem are not a durable upload store.

## Tests and checks

```powershell
python manage.py check
python manage.py test
python manage.py makemigrations --check --dry-run
```

When editing translations, regenerate and compile the Bengali catalog:

```powershell
python manage.py makemessages -l bn --ignore=env/*
python manage.py compilemessages -l bn
```

The `makemessages` and `compilemessages` commands require GNU gettext tools to be installed and available on `PATH`.

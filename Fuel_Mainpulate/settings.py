
from pathlib import Path
import os
from urllib.parse import parse_qs, unquote, urlparse

from django.core.exceptions import ImproperlyConfigured

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/6.0/howto/deployment/checklist/

def _environment_bool(name, default):
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {'1', 'true', 'yes', 'on'}


def _environment_list(name):
    return [
        item.strip()
        for item in os.environ.get(name, '').split(',')
        if item.strip()
    ]


default_environment = 'production' if os.environ.get('VERCEL') == '1' else 'local'
DJANGO_ENV = os.environ.get('DJANGO_ENV', default_environment).strip().lower()
if DJANGO_ENV == 'local':
    try:
        from .local_settings import ALLOWED_HOSTS, DATABASES, DEBUG, SECRET_KEY
    except ImportError as exc:
        raise ImproperlyConfigured(
            'Local development requires Fuel_Mainpulate/local_settings.py.'
        ) from exc
    CSRF_TRUSTED_ORIGINS = []
    SECURE_SSL_REDIRECT = False
    SECURE_HSTS_SECONDS = 0
elif DJANGO_ENV == 'production':
    SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY')
    if not SECRET_KEY:
        raise ImproperlyConfigured('Set DJANGO_SECRET_KEY in the production environment.')

    DEBUG = _environment_bool('DJANGO_DEBUG', False)
    ALLOWED_HOSTS = _environment_list('DJANGO_ALLOWED_HOSTS')
    if not ALLOWED_HOSTS:
        raise ImproperlyConfigured(
            'Set DJANGO_ALLOWED_HOSTS to the production domain(s).'
        )

    database_url = os.environ.get('DATABASE_URL')
    if database_url:
        parsed_database_url = urlparse(database_url)
        if parsed_database_url.scheme not in {'postgres', 'postgresql'}:
            raise ImproperlyConfigured(
                'DATABASE_URL must use the postgres or postgresql scheme.'
            )
        database_name = parsed_database_url.path.lstrip('/')
        database_user = unquote(parsed_database_url.username or '')
        database_password = unquote(parsed_database_url.password or '')
        database_host = parsed_database_url.hostname
        if not all((database_name, database_user, database_host)):
            raise ImproperlyConfigured(
                'DATABASE_URL must include a database name, user, and host.'
            )
        database_options = parse_qs(parsed_database_url.query)
        DATABASES = {
            'default': {
                'ENGINE': 'django.db.backends.postgresql',
                'NAME': database_name,
                'USER': database_user,
                'PASSWORD': database_password,
                'HOST': database_host,
                'PORT': str(parsed_database_url.port or 5432),
                'OPTIONS': {
                    'sslmode': database_options.get('sslmode', ['require'])[0],
                },
            }
        }
    else:
        database_variables = (
            'DB_NAME',
            'DB_USER',
            'DB_PASSWORD',
            'DB_HOST',
            'DB_PORT',
        )
        missing_database_variables = [
            name for name in database_variables if not os.environ.get(name)
        ]
        if missing_database_variables:
            raise ImproperlyConfigured(
                'Set DATABASE_URL or production database environment variables: '
                + ', '.join(missing_database_variables)
            )

        DATABASES = {
            'default': {
                'ENGINE': 'django.db.backends.postgresql',
                'NAME': os.environ['DB_NAME'],
                'USER': os.environ['DB_USER'],
                'PASSWORD': os.environ['DB_PASSWORD'],
                'HOST': os.environ['DB_HOST'],
                'PORT': os.environ['DB_PORT'],
            }
        }
    CSRF_TRUSTED_ORIGINS = _environment_list('DJANGO_CSRF_TRUSTED_ORIGINS')
    SECURE_SSL_REDIRECT = _environment_bool('DJANGO_SECURE_SSL_REDIRECT', True)
    SECURE_HSTS_SECONDS = int(os.environ.get('DJANGO_SECURE_HSTS_SECONDS', '0'))
else:
    raise ImproperlyConfigured("DJANGO_ENV must be either 'local' or 'production'.")

SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'fuel',
    'users',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'Fuel_Mainpulate.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'django.template.context_processors.i18n',
            ],
        },
    },
]

WSGI_APPLICATION = 'Fuel_Mainpulate.wsgi.application'


# Password validation
# https://docs.djangoproject.com/en/6.0/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/6.0/topics/i18n/

LANGUAGE_CODE = 'en-us'

LANGUAGES = [
    ('en', 'English'),
    ('bn', 'বাংলা'),
]

LOCALE_PATHS = [
    BASE_DIR / 'locale',
]

TIME_ZONE = 'Asia/Dhaka'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/6.0/howto/static-files/

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
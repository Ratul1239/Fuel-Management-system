"""Copy this file to local_settings.py and fill in local database values."""

SECRET_KEY = 'replace-with-a-unique-random-secret'
DEBUG = True
ALLOWED_HOSTS = ['127.0.0.1', 'localhost']

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'your_local_database',
        'USER': 'your_local_database_user',
        'PASSWORD': 'your_local_database_password',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}

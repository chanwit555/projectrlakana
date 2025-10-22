from payments.utils import generate_promptpay_payload, generate_promptpay_qr

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'accounts',
    'rooms',
    'repairs',
    'payments',
]

LOGIN_REDIRECT_URL = '/rooms/'
LOGOUT_REDIRECT_URL = '/'
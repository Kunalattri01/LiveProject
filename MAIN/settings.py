
from pathlib import Path
from django.contrib import messages
import os

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/5.1/howto/deployment/checklist/

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = 'django-insecure-*rt6#r%gi6&dp%47yq$$v#^nl1y_c3!7frua+n)&siv0ap3m+o'

DEBUG = True

ALLOWED_HOSTS = ['192.168.0.225', 'localhost', '127.0.0.1','125.22.15.154']
  # Replace '*' with your client’s IP or domain name for production



# Application definition

INSTALLED_APPS = [
    # Other apps...
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',
    'UserInterface',
    'Merchant',
    'Database',
    'Master',
    'Dashboard',
    'Maintenance',
    'Production_IE',
    'Management',
    'PPC',
    'TNA',
    'Sampling',
    'Shipping',
    'Fabric_status',
    'QMS',
    'ESS',
    'BID',
    'Requirements',
]


MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'UserInterface.middleware.require_login_middleware.LoginRequiredMiddleware',
    # 'UserInterface.middleware.menus.MenuMiddleware', # Middleware for menus list
    # 'UserInterface.middleware.page404.RedirectToLoginMiddleware', # Middleware for redirect on login if incorrect url
]
LOGIN_URL = '/LoginPage/'  # Replace with the actual URL pattern name of your login view

LOGIN_EXEMPT_URLS = [
    'LoginPage/',  # Allow the login page is accessed without login
]

DATA_UPLOAD_MAX_NUMBER_FIELDS = 900000

ROOT_URLCONF = 'MAIN.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [os.path.join(BASE_DIR, 'templates')],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'MAIN.wsgi.application'

# Database
# https://docs.djangoproject.com/en/5.0/ref/settings/#databases



DATABASES = {
    'default': {
        'ENGINE': 'mssql',
        'NAME': 'ISHMAN',
        'USER': '',  # or leave blank for trusted_connection
        'PASSWORD': '',
        'HOST': 'localhost\\SQLEXPRESS',  # use instance name if not default
        'PORT': '',  # usually blank unless using non-default port
        'OPTIONS': {
            'driver': 'ODBC Driver 17 for SQL Server',
            # 'trusted_connection': 'yes',  # uncomment if using Windows Auth
        },
    }
}

# DATABASES = {
#     'default': {
#         'ENGINE': 'mssql',
#         # 'ENGINE': 'django.db.backends.mysql',
#         'NAME': 'ISHMAN',
#         'USER': 'sa',
#         'PASSWORD': 'Admin#123',
#         'HOST': '192.168.0.225',
#     },
#     'PAYROLL': {
#         'ENGINE': 'mssql',
#         # 'ENGINE': 'django.db.backends.mysql',
#         'NAME': 'payroll_11_25',
#         'USER': 'sa',
#         'PASSWORD': 'Admin#123',
#         'HOST': '192.168.0.225',
#     },
#     'ORACLE': {
#         'ENGINE': 'django.db.backends.oracle',
#         'NAME': 'DB10I',
#         'USER': 'APPS',
#         'PASSWORD': 'APPS1',
#         'HOST': '127.0.0.1',
#         'PORT': '',
#     },
#     'APPSDATA': {
#         'ENGINE': 'mssql',
#         # 'ENGINE': 'django.db.backends.mysql',
#         'NAME': 'appsdata',
#         'USER': 'sa',
#         'PASSWORD': 'Admin#123',
#         'HOST': '192.168.0.225',
#     },
#     # 'testdb': {
#     #     'ENGINE': 'mssql',
#     #     # 'ENGINE': 'django.db.backends.mysql',
#     #     'NAME': 'testdb',
#     #     'USER': 'sa',
#     #     'PASSWORD': 'Admin#123',
#     #     'HOST': '192.168.0.225',
#     # },
#     # 'default': {
#     #     'ENGINE': 'mssql',
#     #     # 'ENGINE': 'django.db.backends.mysql',
#     #     'NAME': 'testdb',
#     #     'USER': '',
#     #     'PASSWORD': '',
#     #     'HOST': 'localhost',
#     # },
#     # 'oracle': {
#     #     # 'ENGINE': 'oracle',
#     #     'ENGINE': 'django.db.backends.oracle',
#     #     'NAME': 'oracle_db',
#     #     'USER': 'APPS',
#     #     'PASSWORD': 'APPS1',
#     #     'HOST': 'DB10I',
#     #     'PORT': '1521',
#     # },
# }




# DATABASES = {
#     'default': {
#         'ENGINE': 'mssql',
#         # 'ENGINE': 'django.db.backends.mysql',
#         'NAME': 'ISHMAN',
#         'USER': 'ISHMAN',
#         'PASSWORD': 'Admin',
#         'HOST': '192.168.0.226',
#     }
# }


# Password validation
# https://docs.djangoproject.com/en/5.1/ref/settings/#auth-password-validators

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
# https://docs.djangoproject.com/en/5.0/topics/i18n/

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Kolkata'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.0/howto/static-files/
STATIC_ROOT = os.path.join(BASE_DIR, "assets/staticfiles")
STATIC_URL = '/assets/static/'
# STATICFILES_DIRS = [
#     BASE_DIR / 'assets/static',"C:/Users/dell/Desktop/Project/assets/static"
# ]
STATICFILES_DIRS = [
    os.path.join(BASE_DIR, 'assets/static'),
]

# Default primary key field type
# https://docs.djangoproject.com/en/5.0/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# MEDIA_ROOT = os.path.join(BASE_DIR, 'media')
# MEDIA_URL = '/media/'

MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'assets/static/media')

MESSAGE_TAGS = {
    messages.DEBUG: 'alert-secondary',
    messages.INFO: 'alert-info',
    messages.SUCCESS: 'alert-success',
    messages.WARNING: 'alert-warning',
    messages.ERROR: 'alert-error',
}


# settings.py
# EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'  # Use SMTP for sending emails
# EMAIL_HOST = 'smtp.office365.com'  # Your email provider's SMTP server
# EMAIL_PORT = 587  # Typically 587 for TLS or 465 for SSL
# EMAIL_USE_TLS = True  # Use TLS for secure connection (True if using port 587)
# # EMAIL_USE_SSL = True  # Use SSL for secure connection (True if using port 465)
# EMAIL_HOST_USER = 'JaiPrakash@ishman.net'  # Your email address
# EMAIL_HOST_PASSWORD = 'Singh@123'  # Your email password or app-specific password
# DEFAULT_FROM_EMAIL = 'JaiPrakash@ishman.net'  # Default sender email address

# EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'  # Use SMTP for sending emails
# EMAIL_HOST = 'mail.hostedemail.com'  # Your email provider's SMTP server
# EMAIL_PORT = 587  # Typically 587 for TLS or 465 for SSL
# EMAIL_USE_TLS = True  # Use TLS for secure connection (True if using port 587)
# # EMAIL_USE_SSL = True  # Use SSL for secure connection (True if using port 465)
# EMAIL_HOST_USER = 'appsalert@ishman.biz'  # Your email address
# EMAIL_HOST_PASSWORD = '@kingo123'  # Your email password or app-specific password
# DEFAULT_FROM_EMAIL = 'appsalert@ishman.biz'  # Default sender email address

# EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'  # Use SMTP for sending emails
# EMAIL_HOST = 'mail.hostedemail.com'  # Your email provider's SMTP server
# EMAIL_PORT = 587  # Typically 587 for TLS or 465 for SSL
# EMAIL_USE_TLS = True  # Use TLS for secure connection (True if using port 587)
# # EMAIL_USE_SSL = True  # Use SSL for secure connection (True if using port 465)
# EMAIL_HOST_USER = 'appsalert@ishman.biz'  # Your email address
# EMAIL_HOST_PASSWORD = '@kingo123'  # Your email password or app-specific password
# DEFAULT_FROM_EMAIL = 'appsalert@ishman.biz'  # Default sender email address

# ========================= [ Ready to Use( No Issue ) ] ===================

EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.office365.com'  # Microsoft 365 SMTP server
EMAIL_PORT = 587  # Port for TLS
EMAIL_USE_TLS = True  # Use TLS for secure connection
EMAIL_HOST_USER = 'developer1@ishman.net'  # Your email address
EMAIL_HOST_PASSWORD = 'erpimp@123'  # Your email account password or app-specific password
DEFAULT_FROM_EMAIL = 'developer1@ishman.net'  # Default "From" address

# settings.py
LOGOUT_REDIRECT_URL = '/LoginPage/'  # or the named URL pattern of your login view
# settings.py
SESSION_EXPIRE_AT_BROWSER_CLOSE = True


import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "django-insecure-edusphere-local-development-only-key"
)

DEBUG = True

ALLOWED_HOSTS = []


INSTALLED_APPS = [
    'jazzmin',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'core',
]


JAZZMIN_SETTINGS = {
    "site_title": "EduSphere Admin",
    "site_header": "EduSphere",
    "site_brand": "EduSphere",
    "site_logo": None,
    "login_logo": None,
    "welcome_sign": "Welcome to EduSphere Administration",
    "copyright": "EduSphere",

    "search_model": [
        "auth.User",
        "core.Student",
        "core.Teacher",
        "core.Course",
    ],

    "topmenu_links": [
        {
            "name": "Visit Website",
            "url": "/",
            "new_window": False,
            "icon": "fas fa-globe",
        },
    ],

    "show_ui_builder": False,
    "navigation_expanded": True,
    "hide_apps": [],
    "hide_models": [],

    "order_with_respect_to": ["auth", "core"],

    "icons": {
        "auth": "fas fa-users-cog",
        "auth.user": "fas fa-user-shield",
        "auth.group": "fas fa-users",
        "core.student": "fas fa-user-graduate",
        "core.teacher": "fas fa-chalkboard-teacher",
        "core.course": "fas fa-book-open",
        "core.courselesson": "fas fa-play-circle",
        "core.enrollment": "fas fa-user-check",
        "core.coursepayment": "fas fa-credit-card",
        "core.attendance": "fas fa-calendar-check",
        "core.exam": "fas fa-file-alt",
        "core.result": "fas fa-poll",
        "core.notice": "fas fa-bullhorn",
    },

    "default_icon_parents": "fas fa-folder",
    "default_icon_children": "fas fa-circle",
    "related_modal_active": True,
    "use_google_fonts_cdn": True,
    "show_sidebar": True,
    "navigation_scrollbar_small": False,

    "custom_css": "css/admin-custom.css",
}


JAZZMIN_UI_TWEAKS = {
    "theme": "flatly",
    "default_theme_mode": "light",

    "navbar": "navbar-light",
    "navbar_small_text": False,
    "navbar_fixed": True,
    "navbar_rounded": False,

    "brand_colour": "navbar-light",
    "brand_small_text": False,

    "accent": "accent-primary",

    "sidebar": "sidebar-light-primary",
    "sidebar_fixed": True,
    "sidebar_small_text": False,
    "sidebar_nav_small_text": False,
    "sidebar_nav_flat_style": True,
    "sidebar_nav_compact_style": False,
    "sidebar_nav_legacy_style": False,
    "sidebar_nav_child_indent": True,
    "sidebar_nav_accordion": True,

    "body_small_text": False,
    "content_layout": "container-fluid",
    "footer_small_text": False,

    "card_small_text": False,
    "card_style": "card-outline",
    "actions_sticky_top": True,

    "button_classes": {
        "primary": "btn-primary",
        "secondary": "btn-secondary",
        "info": "btn-info",
        "success": "btn-success",
        "warning": "btn-warning",
        "danger": "btn-danger",
    },

    "input": "form-control",
    "checkbox": "icheck-primary",
    "language_chooser": False,
    "related_modal_active": True,
}


MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]


ROOT_URLCONF = 'config.urls'


TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]


WSGI_APPLICATION = 'config.wsgi.application'


DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}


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


LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Dhaka'
USE_I18N = True
USE_TZ = True


STATIC_URL = 'static/'

STATICFILES_DIRS = [
    BASE_DIR / 'static',
]


MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'


MAILERS = {
    'default': {
        'BACKEND': 'django.core.mail.backends.console.EmailBackend',
    },
}


LOGIN_URL = '/login/'

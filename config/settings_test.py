"""
Налаштування для запуску тестів.
Наслідує основний settings.py і перевизначає тільки те, що потрібно для тестів.

Запуск:
  python manage.py test store --settings=config.settings_test
"""

from .settings import *  # noqa: F401, F403

# ── Тестова БД PostgreSQL ─────────────────────────────────────────────────────
# Django автоматично створить тестову БД з назвою "test_<NAME>" перед запуском
# тестів і видалить її після завершення.
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('DB_NAME', 'online_store'),       # noqa: F405
        'USER': os.environ.get('DB_USER', 'postgres'),           # noqa: F405
        'PASSWORD': os.environ.get('DB_PASSWORD', 'postgres'),   # noqa: F405
        'HOST': os.environ.get('DB_HOST', 'localhost'),          # noqa: F405
        'PORT': os.environ.get('DB_PORT', '5432'),               # noqa: F405
        'TEST': {
            # Назва тестової бази даних.
            # Django створює її автоматично та видаляє після тестів.
            'NAME': 'test_online_store',
        },
    }
}

# Хешування паролів — найшвидший алгоритм для тестів
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.MD5PasswordHasher',
]

# Вимикаємо дебаг під час тестів
DEBUG = False

# Спрощений шаблонізатор без кешу для коректного відображення помилок
TEMPLATES[0]['OPTIONS']['debug'] = True  # noqa: F405

# Медіа файли не потрібні в тестах
MEDIA_ROOT = '/tmp/test_media/'

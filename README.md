# ShopUA — Інтернет-магазин на Django

ShopUA — це повнофункціональний веб-застосунок інтернет-магазину, розроблений на Python/Django з використанням PostgreSQL як основної бази даних. Застосунок реалізує повний цикл електронної комерції: від перегляду каталогу товарів до оформлення замовлення з підтримкою промокодів, системи відгуків та автоматичних Telegram-сповіщень для адміністратора.

Проєкт орієнтований на малий та середній бізнес і може бути розгорнутий локально або на хмарному сервері без додаткових залежностей від сторонніх платформ.

---


## Каталог товарів
![alt text](img/image.png)

## Сторінка товару
![alt text](img/image-1.png)

## Кошик
![alt text](img/image-2.png)

## Checkout
![alt text](img/image-3.png)

## Адмін-панель
![alt text](img/image-4.png)


---

## Архітектура

Проєкт побудований за стандартною архітектурою Django **MVT (Model — View — Template)**:

```
HTTP Request
     │
     ▼
  urls.py          — маршрутизація запитів
     │
     ▼
  views.py         — бізнес-логіка, взаємодія з моделями
     │
  models.py        — опис даних, робота з PostgreSQL через ORM
     │
     ▼
 templates/        — HTML-шаблони (рендеринг відповіді)
     │
     ▼
HTTP Response
```

Застосунок складається з одного Django-додатку `store`, який містить усі моделі, представлення та шаблони. Налаштування винесені в `config/settings.py`. Статичні файли роздаються через WhiteNoise без потреби у окремому веб-сервері для статики.

**Ключові моделі:**

| Модель | Призначення |
|--------|------------|
| `Category` | Категорії товарів |
| `Product` | Товари з ціною, фото, запасами |
| `Cart` / `CartItem` | Кошик покупця |
| `Order` / `OrderItem` | Замовлення та його позиції |
| `PromoCode` | Промокоди зі знижкою, терміном та лімітом |
| `Review` | Відгуки покупців (тільки після доставки) |
| `Wishlist` | Список обраних товарів |

---

## Структура проєкту

```
online_store/
├── config/                     # Конфігурація Django
│   ├── settings.py             # Основні налаштування
│   ├── settings_test.py        # Налаштування для тестів
│   ├── urls.py                 # Кореневий маршрутизатор
│   └── wsgi.py
├── store/                      # Основний застосунок
│   ├── models.py               # Category, Product, Cart, Order, Review, Wishlist, PromoCode
│   ├── views.py                # Всі представлення (гість, користувач, адмін)
│   ├── urls.py                 # URL-маршрути застосунку
│   ├── forms.py                # Django-форми
│   ├── admin.py                # Реєстрація моделей у Django Admin
│   ├── context_processors.py   # Глобальні змінні шаблонів (cart_count)
│   └── tests.py                # 48 юніт-тестів
├── templates/
│   ├── base.html               # Базовий шаблон (navbar, footer, flash-messages)
│   ├── registration/           # login.html, register.html
│   └── store/
│       ├── product_list.html   # Каталог з фільтрами та пагінацією
│       ├── product_detail.html # Деталі товару + відгуки + wishlist
│       ├── cart.html           # Кошик
│       ├── checkout.html       # Оформлення замовлення + промокод
│       ├── order_history.html  # Список замовлень
│       ├── order_detail.html   # Деталі замовлення
│       ├── wishlist.html       # Список обраного
│       └── admin/              # Шаблони адмін-панелі
│           ├── base_admin.html
│           ├── dashboard.html
│           ├── product_*.html
│           ├── category_*.html
│           ├── order_*.html
│           └── promo_*.html
├── static/
│   ├── css/main.css
│   ├── js/main.js
│   ├── favicon.svg
│   └── favicon.png
├── media/                      # Завантажені зображення товарів
├── manage.py
└── requirements.txt
```

---

## Компоненти

| Бібліотека | Версія |
|-----------|--------|
| Python | 3.10     |
| Django | 4.2.x    |
| PostgreSQL | 14+  |
| psycopg2-binary | 2.9.x     |
| Bootstrap | 5.3.x |
| Bootstrap Icons | 1.11.x    |
| django-crispy-forms | 2.0.x |
| crispy-bootstrap5 | 0.7.x   |
| WhiteNoise | 6.5.x |
| Pillow | 10.0.x    |
| requests | 2.31.x  |

---

## Функціонал

### Гість (неавторизований)
- Перегляд каталогу товарів із пагінацією (9 товарів на сторінку)
- Фільтрація за категорією та ціновим діапазоном
- Сортування за зростанням / спаданням ціни
- Повнотекстовий пошук по назві та опису
- Перегляд детальної сторінки товару з рейтингом і відгуками
- Реєстрація та вхід

### Авторизований користувач
- Додавання товарів до кошика з перевіркою наявності на складі
- Зміна кількості та видалення позицій з кошика
- Оформлення замовлення з формою доставки
- Застосування промокоду зі знижкою (AJAX-перевірка без перезавантаження)
- Перегляд історії та деталей своїх замовлень
- Написання відгуків (тільки після отримання замовлення)
- Список обраних товарів (Wishlist)

### Адміністратор (is_staff)
- Дашборд: загальний дохід, топ-5 товарів, розбивка замовлень за статусами
- CRUD товарів із завантаженням фото
- CRUD категорій
- Перегляд усіх замовлень та зміна їх статусу
- CRUD промокодів із терміном дії та лімітом використань
- Доступ до стандартної Django Admin (`/admin/`)
- Автоматичне Telegram-сповіщення при новому замовленні

---

## Встановлення та запуск

### 1. Розпакувати проєкт

```bash
cd online_store
```

### 2. Створити та активувати віртуальне середовище

```bash
python -m venv venv

# Linux / macOS
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 3. Встановити залежності

```bash
pip install -r requirements.txt
```

### 4. Налаштувати PostgreSQL

Створіть базу даних і користувача:

```sql
CREATE DATABASE online_store;
CREATE USER shop_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE online_store TO shop_user;
```

Відкрийте `config/settings.py` і вкажіть дані підключення:

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'online_store',
        'USER': 'shop_user',
        'PASSWORD': 'your_password',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

### 5. Виконати міграції

```bash
python manage.py makemigrations
python manage.py migrate
```

### 6. Створити суперкористувача (адміна)

```bash
python manage.py createsuperuser
```

### 7. Зібрати статику

```bash
python manage.py collectstatic --noinput
```

### 8. Запустити сервер

```bash
python manage.py runserver
```

Відкрийте браузер: **http://127.0.0.1:8000**

---

## URL-адреси

| URL | Доступ | Опис |
|-----|--------|------|
| `/` | Всі | Каталог товарів |
| `/product/<id>/<slug>/` | Всі | Деталі товару |
| `/cart/` | Користувач | Кошик |
| `/checkout/` | Користувач | Оформлення замовлення |
| `/orders/` | Користувач | Історія замовлень |
| `/wishlist/` | Користувач | Список обраного |
| `/accounts/login/` | Всі | Вхід |
| `/accounts/register/` | Всі | Реєстрація |
| `/promo/check/` | Користувач | AJAX-перевірка промокоду |
| `/panel/` | Адмін | Дашборд адмін-панелі |
| `/panel/products/` | Адмін | Керування товарами |
| `/panel/categories/` | Адмін | Керування категоріями |
| `/panel/orders/` | Адмін | Керування замовленнями |
| `/panel/promos/` | Адмін | Керування промокодами |
| `/admin/` | Адмін | Django Admin |

---

## Налаштування Telegram-сповіщень

Після кожного оформленого замовлення адмін отримує повідомлення у Telegram.

1. Створіть бота через [@BotFather](https://t.me/BotFather) та отримайте токен
2. Додайте бота до потрібного чату та отримайте `chat_id`
3. Відкрийте `config/settings.py` і вкажіть:

```python
TELEGRAM_BOT_TOKEN = '1234567890:AAxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'
TELEGRAM_CHAT_ID = '-1001234567890'
```

### Налаштування посилань підтримки

Замініть у `templates/base.html` та `templates/store/product_detail.html`:
- `https://t.me/your_shop` → ваш Telegram
- `+380000000000` → ваш номер телефону
- `https://instagram.com/your_shop` → ваш Instagram

---

## Юніт-тести

### Структура тестів (`store/tests.py`)

| Клас | Тестів | Що перевіряється |
|------|--------|------------------|
| `TestModels` | 8 | Category, Product — CRUD, avg_rating, cascade delete, slug uniqueness |
| `TestCart` | 8 | Cart/CartItem — total_price, unique_together, HTTP add/remove/update |
| `TestOrder` | 9 | Order/OrderItem — CREATE, READ, UPDATE, DELETE, final_price, checkout stock |
| `TestPromoCode` | 10 | is_valid (inactive/expired/limit), apply(), AJAX /promo/check/ |
| `TestEndpoints` | 13 | Каталог, пошук, фільтри, пагінація, деталь, відгуки, wishlist, авторизація |
| |  | |

### Запуск тестів

Перед першим запуском переконайтесь, що міграції застосовані (Django автоматично створює тестову БД `test_online_store` та видаляє її після завершення):

```bash
# Всі тести
python manage.py test store --settings=config.settings_test

# З детальним виводом
python manage.py test store -v 2 --settings=config.settings_test

# Один тест-клас
python manage.py test store.tests.TestPromoCode --settings=config.settings_test

# Один конкретний тест
python manage.py test store.tests.TestCart.test_cart_total_price --settings=config.settings_test
```

Очікуваний результат:

```
Creating test database for alias 'default'...
................................................
----------------------------------------------------------------------
Ran 48 tests in 3.2s

Destroying test database for alias 'default'...
```

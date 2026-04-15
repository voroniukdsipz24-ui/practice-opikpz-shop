"""
============================================================
 Unit-тести для інтернет-магазину ShopUA
============================================================

Структура:
  TestCase 1 — Моделі (Category, Product, PromoCode)
  TestCase 2 — Кошик та CartItem
  TestCase 3 — Замовлення та OrderItem (CRUD + бізнес-логіка)
  TestCase 4 — Промокоди (валідація, термін дії, ліміт)
  TestCase 5 — HTTP-ендпоінти (каталог, деталь, кошик, checkout, відгуки)

Запуск:
  python manage.py test store
  python manage.py test store.tests.TestModels
  python manage.py test store.tests.TestPromoCode
"""

import json
from decimal import Decimal
from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone

from .models import (
    Category, Product, PromoCode,
    Cart, CartItem, Order, OrderItem,
    Review, Wishlist,
)


# ─────────────────────────────────────────────────────────────────────────────
#  Shared fixture helper
# ─────────────────────────────────────────────────────────────────────────────

class BaseTestCase(TestCase):
    """
    Базовий клас з фікстурами, що спільно використовуються у всіх тест-класах.
    Django автоматично загортає кожен тест у транзакцію та робить rollback,
    тому стан БД ніколи не переноситься між тестами.
    """

    @classmethod
    def setUpTestData(cls):
        """
        Викликається один раз перед усіма тестами класу.
        setUpTestData швидший за setUp, бо не відтворює об'єкти
        для кожного методу окремо.
        """
        # Користувачі
        cls.user = User.objects.create_user(
            username='testuser',
            password='testpass123',
            email='test@example.com',
            first_name='Тест',
            last_name='Користувач',
        )
        cls.admin = User.objects.create_user(
            username='adminuser',
            password='adminpass123',
            is_staff=True,
        )

        # Категорія
        cls.category = Category.objects.create(
            name='Електроніка',
            slug='elektronika',
            description='Смартфони, ноутбуки та інша електроніка',
        )

        # Товар
        cls.product = Product.objects.create(
            category=cls.category,
            name='Смартфон XYZ',
            slug='smartfon-xyz',
            description='Чудовий смартфон',
            price=Decimal('9999.00'),
            stock=10,
            available=True,
        )

        # Другий товар (без запасів)
        cls.out_of_stock = Product.objects.create(
            category=cls.category,
            name='Планшет ABC',
            slug='planshet-abc',
            description='Немає в наявності',
            price=Decimal('4999.00'),
            stock=0,
            available=False,
        )


# ═════════════════════════════════════════════════════════════════════════════
#  ТЕСТ 1 — Моделі: Category, Product, PromoCode
# ═════════════════════════════════════════════════════════════════════════════

class TestModels(BaseTestCase):
    """
    Перевіряє коректність роботи моделей:
      - __str__, get_absolute_url
      - avg_rating / review_count
      - каскадне видалення
      - унікальність slug
    """

    # ── Category ──────────────────────────────────────────────────────────────

    def test_category_str(self):
        """__str__ категорії повертає її назву."""
        self.assertEqual(str(self.category), 'Електроніка')

    def test_category_get_absolute_url(self):
        """get_absolute_url категорії будує коректний URL із slug."""
        url = self.category.get_absolute_url()
        self.assertIn('elektronika', url)

    def test_category_ordering(self):
        """Категорії сортуються за назвою за алфавітом."""
        Category.objects.create(name='Аксесуари', slug='aksesuary')
        Category.objects.create(name='Ноутбуки', slug='noutbuky')
        names = list(Category.objects.values_list('name', flat=True))
        self.assertEqual(names, sorted(names))

    # ── Product ───────────────────────────────────────────────────────────────

    def test_product_str(self):
        """__str__ товару повертає його назву."""
        self.assertEqual(str(self.product), 'Смартфон XYZ')

    def test_product_get_absolute_url(self):
        """get_absolute_url будує URL із pk та slug."""
        url = self.product.get_absolute_url()
        self.assertIn(str(self.product.pk), url)
        self.assertIn('smartfon-xyz', url)

    def test_product_avg_rating_no_reviews(self):
        """avg_rating повертає None якщо відгуків немає."""
        self.assertIsNone(self.product.avg_rating())

    def test_product_avg_rating_with_reviews(self):
        """avg_rating правильно рахує середнє значення кількох відгуків."""
        extra_user = User.objects.create_user(username='rev1', password='x')
        extra_user2 = User.objects.create_user(username='rev2', password='x')
        Review.objects.create(user=extra_user,  product=self.product, rating=4, text='Добре')
        Review.objects.create(user=extra_user2, product=self.product, rating=2, text='Погано')
        self.product.reviews.all()  # force evaluation
        avg = self.product.avg_rating()
        self.assertEqual(avg, 3.0)

    def test_product_review_count(self):
        """review_count повертає кількість відгуків для товару."""
        extra_user = User.objects.create_user(username='cnt1', password='x')
        Review.objects.create(user=extra_user, product=self.product, rating=5, text='Відмінно')
        self.assertEqual(self.product.review_count(), 1)

    def test_product_cascade_delete_with_category(self):
        """При видаленні категорії товари також видаляються (CASCADE)."""
        cat = Category.objects.create(name='Тимчасова', slug='tmp-cat')
        Product.objects.create(
            category=cat, name='Тимчасовий товар', slug='tmp-prod',
            price=Decimal('100.00'), stock=1,
        )
        cat.delete()
        self.assertFalse(Product.objects.filter(slug='tmp-prod').exists())

    def test_product_slug_uniqueness(self):
        """Спроба створити два товари з однаковим slug підіймає виняток."""
        from django.db import IntegrityError
        with self.assertRaises(IntegrityError):
            Product.objects.create(
                category=self.category,
                name='Дублікат',
                slug='smartfon-xyz',   # slug вже зайнятий
                price=Decimal('1.00'),
                stock=1,
            )


# ═════════════════════════════════════════════════════════════════════════════
#  ТЕСТ 2 — Кошик: Cart та CartItem
# ═════════════════════════════════════════════════════════════════════════════

class TestCart(BaseTestCase):
    """
    Перевіряє логіку кошика:
      - get_total_price / get_total_items
      - унікальність CartItem (product+cart)
      - ендпоінти додавання / видалення / оновлення
    """

    def setUp(self):
        """Перед кожним тестом — чистий кошик для авторизованого користувача."""
        self.client = Client()
        self.client.login(username='testuser', password='testpass123')
        self.cart, _ = Cart.objects.get_or_create(user=self.user)
        # Очищаємо кошик перед кожним тестом
        self.cart.cart_items.all().delete()

    # ── Модель ────────────────────────────────────────────────────────────────

    def test_cart_total_price(self):
        """get_total_price правильно підсумовує вартість всіх позицій."""
        CartItem.objects.create(cart=self.cart, product=self.product, quantity=2)
        expected = self.product.price * 2
        self.assertEqual(self.cart.get_total_price(), expected)

    def test_cart_total_items(self):
        """get_total_items повертає загальну кількість одиниць товару."""
        CartItem.objects.create(cart=self.cart, product=self.product, quantity=3)
        self.assertEqual(self.cart.get_total_items(), 3)

    def test_cart_item_unique_together(self):
        """Не можна додати один товар у кошик двічі (унікальна пара cart+product)."""
        from django.db import IntegrityError
        CartItem.objects.create(cart=self.cart, product=self.product, quantity=1)
        with self.assertRaises(IntegrityError):
            CartItem.objects.create(cart=self.cart, product=self.product, quantity=1)

    def test_cart_item_get_cost(self):
        """get_cost позиції = ціна товару × кількість."""
        item = CartItem.objects.create(cart=self.cart, product=self.product, quantity=3)
        self.assertEqual(item.get_cost(), self.product.price * 3)

    # ── HTTP: додавання в кошик ───────────────────────────────────────────────

    def test_cart_add_view_increments_quantity(self):
        """POST на cart_add збільшує кількість якщо товар вже є в кошику."""
        url = reverse('store:cart_add', args=[self.product.pk])
        self.client.get(url)   # 1-й раз
        self.client.get(url)   # 2-й раз
        item = CartItem.objects.get(cart=self.cart, product=self.product)
        self.assertEqual(item.quantity, 2)

    def test_cart_add_out_of_stock_rejected(self):
        """Товар без запасів не можна додати до кошика."""
        url = reverse('store:cart_add', args=[self.out_of_stock.pk])
        response = self.client.get(url, follow=True)
        self.assertFalse(
            CartItem.objects.filter(cart=self.cart, product=self.out_of_stock).exists()
        )
        # Перевіряємо що є повідомлення про відсутність товару
        messages_list = [str(m) for m in response.context['messages']]
        self.assertTrue(any('наявності' in m for m in messages_list))

    def test_cart_remove_view(self):
        """POST на cart_remove видаляє позицію з кошика."""
        item = CartItem.objects.create(cart=self.cart, product=self.product, quantity=1)
        url = reverse('store:cart_remove', args=[item.pk])
        self.client.post(url)
        self.assertFalse(CartItem.objects.filter(pk=item.pk).exists())

    def test_cart_update_view_changes_quantity(self):
        """POST на cart_update змінює кількість товару у кошику."""
        item = CartItem.objects.create(cart=self.cart, product=self.product, quantity=1)
        url = reverse('store:cart_update', args=[item.pk])
        self.client.post(url, {'quantity': 4})
        item.refresh_from_db()
        self.assertEqual(item.quantity, 4)

    def test_cart_update_zero_removes_item(self):
        """Якщо кількість = 0, позиція видаляється з кошика."""
        item = CartItem.objects.create(cart=self.cart, product=self.product, quantity=2)
        url = reverse('store:cart_update', args=[item.pk])
        self.client.post(url, {'quantity': 0})
        self.assertFalse(CartItem.objects.filter(pk=item.pk).exists())

    def test_cart_requires_login(self):
        """Неавторизований користувач перенаправляється на сторінку входу."""
        anon = Client()
        response = anon.get(reverse('store:cart_detail'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login', response['Location'])


# ═════════════════════════════════════════════════════════════════════════════
#  ТЕСТ 3 — Замовлення: Order та OrderItem (CRUD + бізнес-логіка)
# ═════════════════════════════════════════════════════════════════════════════

class TestOrder(BaseTestCase):
    """
    Перевіряє:
      - створення замовлення з позиціями (CREATE)
      - метод final_price (знижка)
      - зміну статусу замовлення (UPDATE)
      - видалення замовлення (DELETE)
      - зменшення stock при оформленні через checkout
      - перегляд списку замовлень (GET)
    """

    def _make_order(self, status='pending', discount=Decimal('0')):
        """Допоміжний метод — створює замовлення з одним товаром."""
        order = Order.objects.create(
            user=self.user,
            first_name='Іван', last_name='Петренко',
            email='ivan@example.com', phone='+380501234567',
            address='м. Київ, вул. Хрещатик, 1',
            total_price=self.product.price,
            discount_amount=discount,
            status=status,
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            price=self.product.price,
            quantity=1,
        )
        return order

    # ── CREATE ────────────────────────────────────────────────────────────────

    def test_order_create(self):
        """Замовлення та позиції коректно зберігаються в базі даних."""
        order = self._make_order()
        self.assertIsNotNone(order.pk)
        self.assertEqual(order.items.count(), 1)
        self.assertEqual(order.status, 'pending')
        self.assertEqual(order.total_price, self.product.price)

    def test_order_str(self):
        """__str__ замовлення містить його номер та ім'я користувача."""
        order = self._make_order()
        self.assertIn(str(order.pk), str(order))
        self.assertIn(self.user.username, str(order))

    # ── READ ──────────────────────────────────────────────────────────────────

    def test_order_history_view_returns_200(self):
        """Авторизований користувач бачить сторінку своїх замовлень (200)."""
        self._make_order()
        self.client = Client()
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(reverse('store:order_history'))
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'testuser', response.content)

    def test_order_detail_view_returns_200(self):
        """Деталі замовлення доступні власнику (200)."""
        order = self._make_order()
        self.client = Client()
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(reverse('store:order_detail', args=[order.pk]))
        self.assertEqual(response.status_code, 200)

    def test_order_detail_forbidden_for_other_user(self):
        """Інший користувач не може переглянути чуже замовлення (404)."""
        order = self._make_order()
        other = User.objects.create_user(username='other', password='other123')
        c = Client()
        c.login(username='other', password='other123')
        response = c.get(reverse('store:order_detail', args=[order.pk]))
        self.assertEqual(response.status_code, 404)

    # ── UPDATE ────────────────────────────────────────────────────────────────

    def test_order_status_update(self):
        """Статус замовлення можна змінити і зберегти в базі даних."""
        order = self._make_order(status='pending')
        order.status = 'shipped'
        order.save()
        order.refresh_from_db()
        self.assertEqual(order.status, 'shipped')

    # ── DELETE ────────────────────────────────────────────────────────────────

    def test_order_item_cascade_delete(self):
        """При видаленні замовлення позиції також видаляються (CASCADE)."""
        order = self._make_order()
        item_pk = order.items.first().pk
        order.delete()
        self.assertFalse(OrderItem.objects.filter(pk=item_pk).exists())

    # ── Business logic ────────────────────────────────────────────────────────

    def test_order_final_price_with_discount(self):
        """final_price повертає суму за мінусом знижки."""
        discount = Decimal('500.00')
        order = self._make_order(discount=discount)
        expected = self.product.price - discount
        self.assertEqual(order.final_price(), expected)

    def test_order_item_get_cost(self):
        """get_cost позиції = ціна × кількість."""
        order = self._make_order()
        item = order.items.first()
        self.assertEqual(item.get_cost(), item.price * item.quantity)

    def test_checkout_decreases_stock(self):
        """
        Оформлення замовлення через checkout зменшує кількість товару на складі.
        """
        # Скидаємо stock до відомого значення
        self.product.stock = 5
        self.product.available = True
        self.product.save()

        c = Client()
        c.login(username='testuser', password='testpass123')

        # Наповнюємо кошик
        cart, _ = Cart.objects.get_or_create(user=self.user)
        cart.cart_items.all().delete()
        CartItem.objects.create(cart=cart, product=self.product, quantity=2)

        response = c.post(reverse('store:checkout'), {
            'first_name': 'Іван',
            'last_name': 'Петренко',
            'email': 'ivan@test.com',
            'phone': '+380501234567',
            'address': 'Київ, вул. Хрещатик, 1',
            'notes': '',
            'promo_code': '',
        }, follow=True)

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 3)   # 5 − 2 = 3


# ═════════════════════════════════════════════════════════════════════════════
#  ТЕСТ 4 — Промокоди: логіка валідації та обмежень
# ═════════════════════════════════════════════════════════════════════════════

class TestPromoCode(BaseTestCase):
    """
    Перевіряє всі умови методу PromoCode.is_valid():
      - неактивний промокод
      - ще не розпочатий / прострочений
      - вичерпаний ліміт
      - коректний промокод
      - AJAX-ендпоінт /promo/check/
    """

    def _make_promo(self, **kwargs):
        defaults = dict(code='TEST10', discount_percent=10, is_active=True)
        defaults.update(kwargs)
        return PromoCode.objects.create(**defaults)

    # ── is_valid ──────────────────────────────────────────────────────────────

    def test_promo_valid_active_no_limits(self):
        """Активний промокод без обмежень вважається дійсним."""
        promo = self._make_promo()
        ok, msg = promo.is_valid()
        self.assertTrue(ok)
        self.assertEqual(msg, '')

    def test_promo_invalid_inactive(self):
        """Неактивний промокод відхиляється з відповідним повідомленням."""
        promo = self._make_promo(code='INACTIVE', is_active=False)
        ok, msg = promo.is_valid()
        self.assertFalse(ok)
        self.assertIn('неактивний', msg.lower())

    def test_promo_invalid_not_started(self):
        """Промокод з valid_from у майбутньому ще не діє."""
        future = timezone.now() + timedelta(days=7)
        promo = self._make_promo(code='FUTURE', valid_from=future)
        ok, msg = promo.is_valid()
        self.assertFalse(ok)
        self.assertIn('не діє', msg.lower())

    def test_promo_invalid_expired(self):
        """Прострочений промокод (valid_to у минулому) відхиляється."""
        past = timezone.now() - timedelta(days=1)
        promo = self._make_promo(code='EXPIRED', valid_to=past)
        ok, msg = promo.is_valid()
        self.assertFalse(ok)
        self.assertIn('термін', msg.lower())

    def test_promo_invalid_max_uses_reached(self):
        """Промокод з вичерпаним лімітом використань відхиляється."""
        promo = self._make_promo(code='LIMIT', max_uses=5, used_count=5)
        ok, msg = promo.is_valid()
        self.assertFalse(ok)
        self.assertIn('ліміт', msg.lower())

    def test_promo_valid_within_date_range(self):
        """Промокод у межах часового діапазону вважається дійсним."""
        past   = timezone.now() - timedelta(days=3)
        future = timezone.now() + timedelta(days=3)
        promo = self._make_promo(code='RANGE', valid_from=past, valid_to=future)
        ok, msg = promo.is_valid()
        self.assertTrue(ok)

    def test_promo_valid_uses_below_limit(self):
        """Промокод з unused_count < max_uses є дійсним."""
        promo = self._make_promo(code='PARTIAL', max_uses=10, used_count=7)
        ok, msg = promo.is_valid()
        self.assertTrue(ok)

    # ── apply ─────────────────────────────────────────────────────────────────

    def test_promo_apply_increments_used_count(self):
        """apply() збільшує лічильник used_count на 1."""
        promo = self._make_promo(code='APPLY', used_count=0)
        promo.apply(Decimal('1000.00'))
        promo.refresh_from_db()
        self.assertEqual(promo.used_count, 1)

    def test_promo_apply_calculates_discount(self):
        """apply() повертає правильну суму знижки."""
        promo = self._make_promo(code='CALC', discount_percent=20)
        discount = promo.apply(Decimal('500.00'))
        self.assertEqual(discount, Decimal('100.00'))   # 500 × 20% = 100

    # ── AJAX endpoint ─────────────────────────────────────────────────────────

    def test_promo_check_endpoint_valid(self):
        """
        POST /promo/check/ з дійсним промокодом повертає JSON {ok: true}.
        """
        self._make_promo(code='AJAXOK')
        c = Client()
        c.login(username='testuser', password='testpass123')
        response = c.post(
            reverse('store:promo_check'),
            {'promo_code': 'AJAXOK'},

        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertTrue(data['ok'])
        self.assertIn('discount_percent', data)

    def test_promo_check_endpoint_invalid(self):
        """
        POST /promo/check/ з невідомим промокодом повертає JSON {ok: false}.
        """
        c = Client()
        c.login(username='testuser', password='testpass123')
        response = c.post(
            reverse('store:promo_check'),
            {'promo_code': 'NONEXISTENT'},
            content_type='application/x-www-form-urlencoded',
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertFalse(data['ok'])
        self.assertIn('error', data)

    def test_promo_check_endpoint_requires_login(self):
        """Неавторизований запит до /promo/check/ перенаправляється (302)."""
        response = Client().post(
            reverse('store:promo_check'),
            {'promo_code': 'TEST10'},
        )
        self.assertEqual(response.status_code, 302)


# ═════════════════════════════════════════════════════════════════════════════
#  ТЕСТ 5 — HTTP-ендпоінти: каталог, деталь товару, відгуки, wishlist
# ═════════════════════════════════════════════════════════════════════════════

class TestEndpoints(BaseTestCase):
    """
    Перевіряє HTTP-відповіді ключових сторінок:
      - каталог (пошук, фільтр, сортування)
      - деталь товару
      - відгуки (дозвіл / заборона / дублікат)
      - wishlist (toggle)
      - захист від анонімних користувачів
    """

    def setUp(self):
        self.client = Client()
        self.client.login(username='testuser', password='testpass123')

    # ── Каталог ───────────────────────────────────────────────────────────────

    def test_product_list_status_200(self):
        """Головна сторінка каталогу повертає 200."""
        response = self.client.get(reverse('store:product_list'))
        self.assertEqual(response.status_code, 200)

    def test_product_list_search(self):
        """Пошук за назвою повертає тільки відповідні товари."""
        response = self.client.get(reverse('store:product_list'), {'q': 'Смартфон'})
        self.assertEqual(response.status_code, 200)
        # page_obj містить знайдені товари
        products_on_page = list(response.context['page_obj'])
        names = [p.name for p in products_on_page]
        self.assertIn('Смартфон XYZ', names)
        # Планшет не повинен потрапити в результати пошуку по "Смартфон"
        self.assertNotIn('Планшет ABC', names)

    def test_product_list_filter_by_min_price(self):
        """Фільтр min_price прибирає товари дешевші за мінімальну ціну."""
        response = self.client.get(
            reverse('store:product_list'),
            {'min_price': '9000'}
        )
        products = list(response.context['page_obj'])
        for p in products:
            self.assertGreaterEqual(p.price, Decimal('9000'))

    def test_product_list_sort_price_asc(self):
        """Сортування price_asc розміщує дешевші товари першими."""
        # Додаємо ще один доступний товар з нижчою ціною
        Product.objects.create(
            category=self.category, name='Дешевий товар', slug='cheap',
            price=Decimal('199.00'), stock=5, available=True,
        )
        response = self.client.get(
            reverse('store:product_list'),
            {'sort': 'price_asc'}
        )
        products = list(response.context['page_obj'])
        prices = [p.price for p in products]
        self.assertEqual(prices, sorted(prices))

    def test_product_list_pagination(self):
        """При наявності > 9 товарів з'являється пагінація."""
        for i in range(10):
            Product.objects.create(
                category=self.category,
                name=f'Пагінація товар {i}',
                slug=f'pag-prod-{i}',
                price=Decimal('100.00'),
                stock=1, available=True,
            )
        response = self.client.get(reverse('store:product_list'))
        self.assertTrue(response.context['page_obj'].has_other_pages())

    # ── Деталь товару ─────────────────────────────────────────────────────────

    def test_product_detail_status_200(self):
        """Сторінка деталей доступного товару повертає 200."""
        response = self.client.get(self.product.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Смартфон XYZ')

    def test_product_detail_404_for_unavailable(self):
        """Сторінка недоступного товару повертає 404."""
        response = self.client.get(self.out_of_stock.get_absolute_url())
        self.assertEqual(response.status_code, 404)

    # ── Відгуки ───────────────────────────────────────────────────────────────

    def test_review_create_forbidden_without_delivery(self):
        """
        Користувач без доставленого замовлення не може залишити відгук:
        перенаправляється назад без збереження.
        """
        url = reverse('store:review_create', args=[self.product.pk])
        response = self.client.post(url, {'rating': 5, 'text': 'Тест'}, follow=True)
        self.assertFalse(
            Review.objects.filter(user=self.user, product=self.product).exists()
        )

    def test_review_create_allowed_after_delivery(self):
        """
        Користувач із замовленням зі статусом delivered може залишити відгук.
        """
        # Створюємо доставлене замовлення з цим товаром
        order = Order.objects.create(
            user=self.user,
            first_name='Тест', last_name='Тест',
            email='t@t.com', phone='+380',
            address='Київ', total_price=self.product.price,
            status='delivered',
        )
        OrderItem.objects.create(
            order=order, product=self.product,
            price=self.product.price, quantity=1,
        )
        url = reverse('store:review_create', args=[self.product.pk])
        response = self.client.post(
            url,
            {'rating': 5, 'text': 'Чудовий товар!'},
            follow=True,
        )
        self.assertTrue(
            Review.objects.filter(user=self.user, product=self.product).exists()
        )

    def test_review_duplicate_blocked(self):
        """Другий відгук від того ж користувача для того ж товару не зберігається."""
        # Вже наявний відгук
        Review.objects.create(
            user=self.user, product=self.product, rating=4, text='Вже є'
        )
        url = reverse('store:review_create', args=[self.product.pk])
        self.client.post(url, {'rating': 5, 'text': 'Дублікат'}, follow=True)
        # Повинен залишитись лише один відгук
        self.assertEqual(
            Review.objects.filter(user=self.user, product=self.product).count(), 1
        )

    # ── Wishlist ──────────────────────────────────────────────────────────────

    def test_wishlist_toggle_add(self):
        """Перший виклик toggle_wishlist додає товар до обраного."""
        url = reverse('store:wishlist_toggle', args=[self.product.pk])
        self.client.get(url, follow=True)
        wishlist = Wishlist.objects.get(user=self.user)
        self.assertIn(self.product, wishlist.products.all())

    def test_wishlist_toggle_remove(self):
        """Повторний виклик toggle_wishlist видаляє товар з обраного."""
        wishlist, _ = Wishlist.objects.get_or_create(user=self.user)
        wishlist.products.add(self.product)
        url = reverse('store:wishlist_toggle', args=[self.product.pk])
        self.client.get(url, follow=True)
        self.assertNotIn(self.product, wishlist.products.all())

    def test_wishlist_view_status_200(self):
        """Сторінка обраного повертає 200 для авторизованого користувача."""
        response = self.client.get(reverse('store:wishlist_detail'))
        self.assertEqual(response.status_code, 200)

    # ── Захист ───────────────────────────────────────────────────────────────

    def test_checkout_requires_login(self):
        """Неавторизований GET на /checkout/ перенаправляється на login."""
        response = Client().get(reverse('store:checkout'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('login', response['Location'])

    def test_admin_panel_forbidden_for_regular_user(self):
        """Звичайний користувач не має доступу до адмін-панелі (redirect)."""
        response = self.client.get(reverse('store:admin_dashboard'))
        # staff_member_required перенаправляє на admin/login/
        self.assertIn(response.status_code, [302, 403])

    def test_admin_panel_accessible_for_staff(self):
        """Адмін (is_staff=True) має доступ до панелі (200)."""
        c = Client()
        c.login(username='adminuser', password='adminpass123')
        response = c.get(reverse('store:admin_dashboard'))
        self.assertEqual(response.status_code, 200)

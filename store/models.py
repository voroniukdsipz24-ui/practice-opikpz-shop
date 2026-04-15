from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone


class Category(models.Model):
    name = models.CharField('Назва', max_length=200)
    slug = models.SlugField('Slug', unique=True)
    description = models.TextField('Опис', blank=True)
    image = models.ImageField('Зображення', upload_to='categories/', blank=True, null=True)

    class Meta:
        verbose_name = 'Категорія'
        verbose_name_plural = 'Категорії'
        ordering = ['name']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('store:product_list_by_category', kwargs={'slug': self.slug})


class PromoCode(models.Model):
    code = models.CharField('Код', max_length=50, unique=True)
    discount_percent = models.PositiveSmallIntegerField(
        'Знижка (%)', validators=[MinValueValidator(1), MaxValueValidator(100)]
    )
    is_active = models.BooleanField('Активний', default=True)
    valid_from = models.DateTimeField('Діє з', null=True, blank=True)
    valid_to = models.DateTimeField('Діє до', null=True, blank=True)
    max_uses = models.PositiveIntegerField(
        'Макс. використань', null=True, blank=True,
        help_text='Залиште порожнім для необмеженої кількості'
    )
    used_count = models.PositiveIntegerField('Використано разів', default=0)
    created = models.DateTimeField('Створено', auto_now_add=True)

    class Meta:
        verbose_name = 'Промокод'
        verbose_name_plural = 'Промокоди'

    def __str__(self):
        return f'{self.code} — {self.discount_percent}%'

    def is_valid(self):
        """Return (ok: bool, error_msg: str)."""
        if not self.is_active:
            return False, 'Промокод неактивний.'
        now = timezone.now()
        if self.valid_from and now < self.valid_from:
            return False, 'Промокод ще не діє.'
        if self.valid_to and now > self.valid_to:
            return False, 'Термін дії промокоду минув.'
        if self.max_uses is not None and self.used_count >= self.max_uses:
            return False, 'Промокод вичерпав ліміт використань.'
        return True, ''

    def apply(self, total):
        """Increment used_count and return discount amount."""
        from decimal import Decimal
        self.used_count += 1
        self.save(update_fields=['used_count'])
        return (total * self.discount_percent / 100).quantize(Decimal('0.01'))


class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='products', verbose_name='Категорія')
    name = models.CharField('Назва', max_length=200)
    slug = models.SlugField('Slug', unique=True)
    description = models.TextField('Опис', blank=True)
    price = models.DecimalField('Ціна', max_digits=10, decimal_places=2)
    image = models.ImageField('Зображення', upload_to='products/', blank=True, null=True)
    stock = models.PositiveIntegerField('Кількість на складі', default=0)
    available = models.BooleanField('Доступний', default=True)
    created = models.DateTimeField('Створено', auto_now_add=True)
    updated = models.DateTimeField('Оновлено', auto_now=True)

    class Meta:
        verbose_name = 'Товар'
        verbose_name_plural = 'Товари'
        ordering = ['-created']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('store:product_detail', kwargs={'pk': self.pk, 'slug': self.slug})

    def avg_rating(self):
        reviews = self.reviews.all()
        if reviews:
            return round(sum(r.rating for r in reviews) / len(reviews), 1)
        return None

    def review_count(self):
        return self.reviews.count()


class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Очікує'),
        ('processing', 'Обробляється'),
        ('shipped', 'Відправлено'),
        ('delivered', 'Доставлено'),
        ('cancelled', 'Скасовано'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders', verbose_name='Користувач')
    created = models.DateTimeField('Створено', auto_now_add=True)
    updated = models.DateTimeField('Оновлено', auto_now=True)
    status = models.CharField('Статус', max_length=20, choices=STATUS_CHOICES, default='pending')
    first_name = models.CharField("Ім'я", max_length=100)
    last_name = models.CharField('Прізвище', max_length=100)
    email = models.EmailField('Email')
    phone = models.CharField('Телефон', max_length=20)
    address = models.TextField('Адреса доставки')
    total_price = models.DecimalField('Сума без знижки', max_digits=10, decimal_places=2, default=0)
    discount_amount = models.DecimalField('Знижка', max_digits=10, decimal_places=2, default=0)
    promo_code = models.ForeignKey(PromoCode, null=True, blank=True, on_delete=models.SET_NULL, verbose_name='Промокод')
    notes = models.TextField('Примітки', blank=True)

    class Meta:
        verbose_name = 'Замовлення'
        verbose_name_plural = 'Замовлення'
        ordering = ['-created']

    def __str__(self):
        return f'Замовлення #{self.pk} — {self.user.username}'

    def final_price(self):
        return self.total_price - self.discount_amount


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items', verbose_name='Замовлення')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name='Товар')
    price = models.DecimalField('Ціна', max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField('Кількість', default=1)

    class Meta:
        verbose_name = 'Позиція замовлення'
        verbose_name_plural = 'Позиції замовлення'

    def __str__(self):
        return f'{self.product.name} x{self.quantity}'

    def get_cost(self):
        return self.price * self.quantity


class Cart(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='cart', verbose_name='Користувач')
    created = models.DateTimeField('Створено', auto_now_add=True)
    updated = models.DateTimeField('Оновлено', auto_now=True)

    class Meta:
        verbose_name = 'Кошик'
        verbose_name_plural = 'Кошики'

    def __str__(self):
        return f'Кошик {self.user.username}'

    def get_total_price(self):
        return sum(item.get_cost() for item in self.cart_items.all())

    def get_total_items(self):
        return sum(item.quantity for item in self.cart_items.all())


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='cart_items', verbose_name='Кошик')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name='Товар')
    quantity = models.PositiveIntegerField('Кількість', default=1)

    class Meta:
        verbose_name = 'Позиція кошика'
        verbose_name_plural = 'Позиції кошика'
        unique_together = ('cart', 'product')

    def __str__(self):
        return f'{self.product.name} x{self.quantity}'

    def get_cost(self):
        return self.product.price * self.quantity


class Review(models.Model):
    RATING_CHOICES = [(i, str(i)) for i in range(1, 6)]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews', verbose_name='Користувач')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews', verbose_name='Товар')
    rating = models.PositiveSmallIntegerField(
        'Оцінка', choices=RATING_CHOICES,
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    text = models.TextField('Текст відгуку')
    created = models.DateTimeField('Дата', auto_now_add=True)

    class Meta:
        verbose_name = 'Відгук'
        verbose_name_plural = 'Відгуки'
        ordering = ['-created']
        unique_together = ('user', 'product')

    def __str__(self):
        return f'{self.user.username} → {self.product.name} ({self.rating}★)'


class Wishlist(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='wishlist', verbose_name='Користувач')
    products = models.ManyToManyField(Product, blank=True, related_name='wishlisted_by', verbose_name='Товари')

    class Meta:
        verbose_name = 'Список обраного'
        verbose_name_plural = 'Списки обраного'

    def __str__(self):
        return f'Обране {self.user.username}'

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Product, Category, Order, Review, PromoCode


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True, label='Email')
    first_name = forms.CharField(max_length=100, required=True, label="Ім'я")
    last_name = forms.CharField(max_length=100, required=True, label='Прізвище')

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'password1', 'password2')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        if commit:
            user.save()
        return user


class CheckoutForm(forms.Form):
    first_name = forms.CharField(max_length=100, label="Ім'я")
    last_name = forms.CharField(max_length=100, label='Прізвище')
    email = forms.EmailField(label='Email')
    phone = forms.CharField(max_length=20, label='Телефон')
    address = forms.CharField(widget=forms.Textarea(attrs={'rows': 3}), label='Адреса доставки')
    promo_code = forms.CharField(
        max_length=50, required=False, label='Промокод',
        widget=forms.TextInput(attrs={'placeholder': 'Введіть промокод (необов\'язково)'})
    )
    notes = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 2}),
        required=False,
        label='Примітки до замовлення'
    )


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['category', 'name', 'slug', 'description', 'price', 'image', 'stock', 'available']
        labels = {
            'category': 'Категорія', 'name': 'Назва', 'slug': 'Slug (URL)',
            'description': 'Опис', 'price': 'Ціна (грн)', 'image': 'Зображення',
            'stock': 'Кількість на складі', 'available': 'Доступний',
        }


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'slug', 'description', 'image']
        labels = {
            'name': 'Назва', 'slug': 'Slug (URL)',
            'description': 'Опис', 'image': 'Зображення',
        }


class OrderStatusForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['status']
        labels = {'status': 'Статус замовлення'}


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ['rating', 'text']
        labels = {'rating': 'Оцінка', 'text': 'Ваш відгук'}
        widgets = {
            'rating': forms.Select(choices=[(i, f'{i} ★') for i in range(1, 6)]),
            'text': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Поділіться враженнями про товар...'}),
        }


class PromoCodeForm(forms.ModelForm):
    class Meta:
        model = PromoCode
        fields = ['code', 'discount_percent', 'is_active', 'valid_from', 'valid_to', 'max_uses']
        labels = {
            'code': 'Код промокоду',
            'discount_percent': 'Знижка (%)',
            'is_active': 'Активний',
            'valid_from': 'Діє з',
            'valid_to': 'Діє до',
            'max_uses': 'Макс. використань (порожньо = без ліміту)',
        }
        widgets = {
            'valid_from': forms.DateTimeInput(attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'),
            'valid_to': forms.DateTimeInput(attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['valid_from'].input_formats = ['%Y-%m-%dT%H:%M']
        self.fields['valid_to'].input_formats = ['%Y-%m-%dT%H:%M']

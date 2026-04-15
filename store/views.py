import requests as http_requests
from decimal import Decimal

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.core.paginator import Paginator
from django.db.models import Q, Sum, Count
from django.conf import settings

from .models import (
    Category, Product, Cart, CartItem,
    Order, OrderItem, Review, Wishlist, PromoCode,
)
from .forms import (
    RegisterForm, CheckoutForm, ProductForm, CategoryForm,
    OrderStatusForm, ReviewForm, PromoCodeForm,
)


# ── Helpers ──────────────────────────────────────────────────────────────────

def send_telegram_notification(order):
    token = getattr(settings, 'TELEGRAM_BOT_TOKEN', '')
    chat_id = getattr(settings, 'TELEGRAM_CHAT_ID', '')
    if not token or not chat_id:
        return
    items_text = '\n'.join(
        f'  • {i.product.name} x{i.quantity} = {i.get_cost()} грн'
        for i in order.items.all()
    )
    discount_line = f'\n💸 Знижка: -{order.discount_amount} грн' if order.discount_amount else ''
    text = (
        f'🛒 *Нове замовлення #{order.pk}*\n\n'
        f'👤 {order.first_name} {order.last_name}\n'
        f'📞 {order.phone}\n'
        f'📧 {order.email}\n\n'
        f'📦 Товари:\n{items_text}'
        f'{discount_line}\n'
        f'💰 *Разом: {order.final_price()} грн*'
    )
    try:
        http_requests.post(
            f'https://api.telegram.org/bot{token}/sendMessage',
            data={'chat_id': chat_id, 'text': text, 'parse_mode': 'Markdown'},
            timeout=5,
        )
    except Exception:
        pass


# ── Public ───────────────────────────────────────────────────────────────────

def product_list(request):
    categories = Category.objects.all()
    products = Product.objects.filter(available=True).select_related('category')

    category = None
    category_slug = request.GET.get('category', '')
    query = request.GET.get('q', '')
    sort = request.GET.get('sort', '')
    min_price = request.GET.get('min_price', '')
    max_price = request.GET.get('max_price', '')

    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=category)

    if query:
        products = products.filter(Q(name__icontains=query) | Q(description__icontains=query))

    if min_price:
        try:
            products = products.filter(price__gte=Decimal(min_price))
        except Exception:
            pass

    if max_price:
        try:
            products = products.filter(price__lte=Decimal(max_price))
        except Exception:
            pass

    if sort == 'price_asc':
        products = products.order_by('price')
    elif sort == 'price_desc':
        products = products.order_by('-price')

    paginator = Paginator(products, 9)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'store/product_list.html', {
        'categories': categories,
        'page_obj': page_obj,
        'category': category,
        'query': query,
        'sort': sort,
        'min_price': min_price,
        'max_price': max_price,
        'total_count': paginator.count,
    })


def product_list_by_category(request, slug):
    return redirect(f'/?category={slug}')


def product_detail(request, pk, slug):
    product = get_object_or_404(Product, pk=pk, slug=slug, available=True)
    related = Product.objects.filter(category=product.category, available=True).exclude(pk=pk)[:4]
    reviews = product.reviews.select_related('user').all()

    can_review = False
    user_review = None
    in_wishlist = False

    if request.user.is_authenticated:
        has_delivered = Order.objects.filter(
            user=request.user, status='delivered', items__product=product
        ).exists()
        user_review = reviews.filter(user=request.user).first()
        can_review = has_delivered and not user_review
        wishlist, _ = Wishlist.objects.get_or_create(user=request.user)
        in_wishlist = wishlist.products.filter(pk=pk).exists()

    return render(request, 'store/product_detail.html', {
        'product': product,
        'related': related,
        'reviews': reviews,
        'review_form': ReviewForm() if can_review else None,
        'can_review': can_review,
        'user_review': user_review,
        'in_wishlist': in_wishlist,
    })


def register(request):
    if request.user.is_authenticated:
        return redirect('store:product_list')
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Реєстрація успішна! Ласкаво просимо!')
            return redirect('store:product_list')
    else:
        form = RegisterForm()
    return render(request, 'registration/register.html', {'form': form})


# ── Cart ─────────────────────────────────────────────────────────────────────

@login_required
def cart_detail(request):
    cart, _ = Cart.objects.get_or_create(user=request.user)
    return render(request, 'store/cart.html', {'cart': cart})


@login_required
def cart_add(request, product_id):
    product = get_object_or_404(Product, pk=product_id, available=True)
    if product.stock < 1:
        messages.error(request, f'"{product.name}" немає в наявності.')
        return redirect(request.META.get('HTTP_REFERER', '/'))
    cart, _ = Cart.objects.get_or_create(user=request.user)
    item, created = CartItem.objects.get_or_create(cart=cart, product=product)
    if not created:
        if item.quantity >= product.stock:
            messages.warning(request, f'Максимальна доступна кількість "{product.name}" вже у кошику.')
            return redirect(request.META.get('HTTP_REFERER', '/'))
        item.quantity += 1
        item.save()
    messages.success(request, f'"{product.name}" додано до кошика.')
    return redirect(request.META.get('HTTP_REFERER', '/'))


@login_required
def cart_remove(request, item_id):
    item = get_object_or_404(CartItem, pk=item_id, cart__user=request.user)
    item.delete()
    messages.success(request, 'Товар видалено з кошика.')
    return redirect('store:cart_detail')


@login_required
def cart_update(request, item_id):
    item = get_object_or_404(CartItem, pk=item_id, cart__user=request.user)
    qty = int(request.POST.get('quantity', 1))
    if qty > 0:
        if qty > item.product.stock:
            messages.warning(request, f'Доступно лише {item.product.stock} шт.')
            qty = item.product.stock
        item.quantity = qty
        item.save()
    else:
        item.delete()
    return redirect('store:cart_detail')


# ── Checkout ─────────────────────────────────────────────────────────────────

@login_required
def promo_check(request):
    """AJAX endpoint — validates a promo code without creating an order."""
    from django.http import JsonResponse
    if request.method != 'POST':
        return JsonResponse({'ok': False, 'error': 'Метод не підтримується.'}, status=405)

    code_str = request.POST.get('promo_code', '').strip().upper()
    if not code_str:
        return JsonResponse({'ok': False, 'error': 'Введіть промокод.'})

    try:
        promo = PromoCode.objects.get(code=code_str)
    except PromoCode.DoesNotExist:
        return JsonResponse({'ok': False, 'error': 'Промокод не знайдено.'})

    ok, error = promo.is_valid()
    if not ok:
        return JsonResponse({'ok': False, 'error': error})

    return JsonResponse({
        'ok': True,
        'discount_percent': promo.discount_percent,
        'message': f'Промокод діє! Знижка {promo.discount_percent}%.',
    })


@login_required
def checkout(request):
    cart, _ = Cart.objects.get_or_create(user=request.user)
    if not cart.cart_items.exists():
        messages.warning(request, 'Ваш кошик порожній.')
        return redirect('store:cart_detail')

    for ci in cart.cart_items.select_related('product').all():
        if ci.quantity > ci.product.stock:
            messages.error(
                request,
                f'"{ci.product.name}": доступно лише {ci.product.stock} шт. Оновіть кошик.'
            )
            return redirect('store:cart_detail')

    promo_obj = None
    discount = Decimal('0')
    total = cart.get_total_price()
    promo_error = ''
    promo_success = ''

    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        promo_code_str = request.POST.get('promo_code', '').strip().upper()

        if promo_code_str:
            try:
                promo_obj = PromoCode.objects.get(code=promo_code_str)
                ok, error_msg = promo_obj.is_valid()
                if ok:
                    discount = (total * promo_obj.discount_percent / 100).quantize(Decimal('0.01'))
                    promo_success = f'Знижку {promo_obj.discount_percent}% застосовано!'
                else:
                    promo_error = error_msg
                    promo_obj = None
            except PromoCode.DoesNotExist:
                promo_error = 'Промокод не знайдено.'
                promo_obj = None

        if form.is_valid() and not promo_error:
            order = Order.objects.create(
                user=request.user,
                first_name=form.cleaned_data['first_name'],
                last_name=form.cleaned_data['last_name'],
                email=form.cleaned_data['email'],
                phone=form.cleaned_data['phone'],
                address=form.cleaned_data['address'],
                notes=form.cleaned_data.get('notes', ''),
                total_price=total,
                discount_amount=discount,
                promo_code=promo_obj,
            )
            for ci in cart.cart_items.select_related('product').all():
                OrderItem.objects.create(
                    order=order,
                    product=ci.product,
                    price=ci.product.price,
                    quantity=ci.quantity,
                )
                ci.product.stock -= ci.quantity
                if ci.product.stock <= 0:
                    ci.product.stock = 0
                    ci.product.available = False
                ci.product.save()

            # Increment promo usage
            if promo_obj:
                promo_obj.used_count += 1
                promo_obj.save(update_fields=['used_count'])

            cart.cart_items.all().delete()
            send_telegram_notification(order)
            messages.success(request, f'Замовлення #{order.pk} успішно оформлено!')
            return redirect('store:order_detail', pk=order.pk)
    else:
        form = CheckoutForm(initial={
            'first_name': request.user.first_name,
            'last_name': request.user.last_name,
            'email': request.user.email,
        })

    return render(request, 'store/checkout.html', {
        'form': form,
        'cart': cart,
        'promo_error': promo_error,
        'promo_success': promo_success,
        'discount': discount,
        'final_total': total - discount,
    })


# ── Orders ───────────────────────────────────────────────────────────────────

@login_required
def order_history(request):
    orders = Order.objects.filter(user=request.user).prefetch_related('items__product')
    return render(request, 'store/order_history.html', {'orders': orders})


@login_required
def order_detail(request, pk):
    order = get_object_or_404(Order, pk=pk, user=request.user)
    return render(request, 'store/order_detail.html', {'order': order})


# ── Reviews ──────────────────────────────────────────────────────────────────

@login_required
def review_create(request, product_id):
    product = get_object_or_404(Product, pk=product_id)

    if request.method != 'POST':
        return redirect(product.get_absolute_url())

    has_delivered = Order.objects.filter(
        user=request.user, status='delivered', items__product=product
    ).exists()
    if not has_delivered:
        messages.error(request, 'Ви можете залишити відгук лише після отримання товару.')
        return redirect(product.get_absolute_url())

    if Review.objects.filter(user=request.user, product=product).exists():
        messages.warning(request, 'Ви вже залишили відгук для цього товару.')
        return redirect(product.get_absolute_url())

    form = ReviewForm(request.POST)
    if form.is_valid():
        review = form.save(commit=False)
        review.user = request.user
        review.product = product
        review.save()
        messages.success(request, 'Дякуємо за ваш відгук!')
    else:
        for field_errors in form.errors.values():
            for err in field_errors:
                messages.error(request, err)

    return redirect(product.get_absolute_url())


# ── Wishlist ─────────────────────────────────────────────────────────────────

@login_required
def wishlist_detail(request):
    wishlist, _ = Wishlist.objects.get_or_create(user=request.user)
    return render(request, 'store/wishlist.html', {'wishlist': wishlist})


@login_required
def wishlist_toggle(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    wishlist, _ = Wishlist.objects.get_or_create(user=request.user)
    if wishlist.products.filter(pk=product_id).exists():
        wishlist.products.remove(product)
        messages.success(request, f'"{product.name}" видалено з обраного.')
    else:
        wishlist.products.add(product)
        messages.success(request, f'"{product.name}" додано до обраного.')
    return redirect(request.META.get('HTTP_REFERER', '/'))


# ── Admin panel ───────────────────────────────────────────────────────────────

@staff_member_required
def admin_dashboard(request):
    products_count = Product.objects.count()
    orders_count = Order.objects.count()
    categories_count = Category.objects.count()

    total_revenue = Order.objects.exclude(status='cancelled').aggregate(s=Sum('total_price'))['s'] or Decimal('0')
    total_discount = Order.objects.exclude(status='cancelled').aggregate(s=Sum('discount_amount'))['s'] or Decimal('0')
    net_revenue = total_revenue - total_discount

    recent_orders = Order.objects.select_related('user').order_by('-created')[:10]

    top_products = (
        OrderItem.objects
        .values('product__name', 'product__id')
        .annotate(total_sold=Sum('quantity'))
        .order_by('-total_sold')[:5]
    )

    status_stats = {s: Order.objects.filter(status=s).count() for s, _ in Order.STATUS_CHOICES}

    return render(request, 'store/admin/dashboard.html', {
        'products_count': products_count,
        'orders_count': orders_count,
        'categories_count': categories_count,
        'net_revenue': net_revenue,
        'recent_orders': recent_orders,
        'top_products': top_products,
        'status_stats': status_stats,
    })


@staff_member_required
def admin_product_list(request):
    products = Product.objects.select_related('category').all()
    return render(request, 'store/admin/product_list.html', {'products': products})


@staff_member_required
def admin_product_create(request):
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Товар успішно створено.')
            return redirect('store:admin_product_list')
    else:
        form = ProductForm()
    return render(request, 'store/admin/product_form.html', {'form': form, 'title': 'Новий товар'})


@staff_member_required
def admin_product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, 'Товар оновлено.')
            return redirect('store:admin_product_list')
    else:
        form = ProductForm(instance=product)
    return render(request, 'store/admin/product_form.html', {'form': form, 'title': 'Редагувати товар', 'product': product})


@staff_member_required
def admin_product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        product.delete()
        messages.success(request, 'Товар видалено.')
        return redirect('store:admin_product_list')
    return render(request, 'store/admin/confirm_delete.html', {'object': product, 'type': 'товар'})


@staff_member_required
def admin_category_list(request):
    categories = Category.objects.all()
    return render(request, 'store/admin/category_list.html', {'categories': categories})


@staff_member_required
def admin_category_create(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Категорію створено.')
            return redirect('store:admin_category_list')
    else:
        form = CategoryForm()
    return render(request, 'store/admin/category_form.html', {'form': form, 'title': 'Нова категорія'})


@staff_member_required
def admin_category_edit(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        form = CategoryForm(request.POST, request.FILES, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, 'Категорію оновлено.')
            return redirect('store:admin_category_list')
    else:
        form = CategoryForm(instance=category)
    return render(request, 'store/admin/category_form.html', {'form': form, 'title': 'Редагувати категорію'})


@staff_member_required
def admin_category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        category.delete()
        messages.success(request, 'Категорію видалено.')
        return redirect('store:admin_category_list')
    return render(request, 'store/admin/confirm_delete.html', {'object': category, 'type': 'категорію'})


@staff_member_required
def admin_order_list(request):
    orders = Order.objects.select_related('user').all()
    return render(request, 'store/admin/order_list.html', {'orders': orders})


@staff_member_required
def admin_order_detail(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == 'POST':
        form = OrderStatusForm(request.POST, instance=order)
        if form.is_valid():
            form.save()
            messages.success(request, 'Статус замовлення оновлено.')
            return redirect('store:admin_order_detail', pk=pk)
    else:
        form = OrderStatusForm(instance=order)
    return render(request, 'store/admin/order_detail.html', {'order': order, 'form': form})


@staff_member_required
def admin_promo_list(request):
    promos = PromoCode.objects.all().order_by('-created')
    return render(request, 'store/admin/promo_list.html', {'promos': promos})


@staff_member_required
def admin_promo_create(request):
    if request.method == 'POST':
        form = PromoCodeForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Промокод створено.')
            return redirect('store:admin_promo_list')
    else:
        form = PromoCodeForm()
    return render(request, 'store/admin/promo_form.html', {'form': form, 'title': 'Новий промокод'})


@staff_member_required
def admin_promo_edit(request, pk):
    promo = get_object_or_404(PromoCode, pk=pk)
    if request.method == 'POST':
        form = PromoCodeForm(request.POST, instance=promo)
        if form.is_valid():
            form.save()
            messages.success(request, 'Промокод оновлено.')
            return redirect('store:admin_promo_list')
    else:
        form = PromoCodeForm(instance=promo)
    return render(request, 'store/admin/promo_form.html', {'form': form, 'title': 'Редагувати промокод'})


@staff_member_required
def admin_promo_delete(request, pk):
    promo = get_object_or_404(PromoCode, pk=pk)
    if request.method == 'POST':
        promo.delete()
        messages.success(request, 'Промокод видалено.')
        return redirect('store:admin_promo_list')
    return render(request, 'store/admin/confirm_delete.html', {'object': promo, 'type': 'промокод'})

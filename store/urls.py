from django.urls import path
from . import views

app_name = 'store'

urlpatterns = [
    # Public
    path('', views.product_list, name='product_list'),
    path('category/<slug:slug>/', views.product_list_by_category, name='product_list_by_category'),

    # Reviews — MUST be before product_detail to avoid URL conflict
    path('product/<int:product_id>/review/', views.review_create, name='review_create'),

    # Product detail
    path('product/<int:pk>/<slug:slug>/', views.product_detail, name='product_detail'),
    path('accounts/register/', views.register, name='register'),

    # Cart
    path('cart/', views.cart_detail, name='cart_detail'),
    path('cart/add/<int:product_id>/', views.cart_add, name='cart_add'),
    path('cart/remove/<int:item_id>/', views.cart_remove, name='cart_remove'),
    path('cart/update/<int:item_id>/', views.cart_update, name='cart_update'),

    # Orders
    path('checkout/', views.checkout, name='checkout'),
    path('orders/', views.order_history, name='order_history'),
    path('orders/<int:pk>/', views.order_detail, name='order_detail'),

    # Promo check (AJAX)
    path('promo/check/', views.promo_check, name='promo_check'),

    # Wishlist
    path('wishlist/', views.wishlist_detail, name='wishlist_detail'),
    path('wishlist/toggle/<int:product_id>/', views.wishlist_toggle, name='wishlist_toggle'),

    # Admin panel
    path('panel/', views.admin_dashboard, name='admin_dashboard'),
    path('panel/products/', views.admin_product_list, name='admin_product_list'),
    path('panel/products/new/', views.admin_product_create, name='admin_product_create'),
    path('panel/products/<int:pk>/edit/', views.admin_product_edit, name='admin_product_edit'),
    path('panel/products/<int:pk>/delete/', views.admin_product_delete, name='admin_product_delete'),
    path('panel/categories/', views.admin_category_list, name='admin_category_list'),
    path('panel/categories/new/', views.admin_category_create, name='admin_category_create'),
    path('panel/categories/<int:pk>/edit/', views.admin_category_edit, name='admin_category_edit'),
    path('panel/categories/<int:pk>/delete/', views.admin_category_delete, name='admin_category_delete'),
    path('panel/orders/', views.admin_order_list, name='admin_order_list'),
    path('panel/orders/<int:pk>/', views.admin_order_detail, name='admin_order_detail'),
    path('panel/promos/', views.admin_promo_list, name='admin_promo_list'),
    path('panel/promos/new/', views.admin_promo_create, name='admin_promo_create'),
    path('panel/promos/<int:pk>/edit/', views.admin_promo_edit, name='admin_promo_edit'),
    path('panel/promos/<int:pk>/delete/', views.admin_promo_delete, name='admin_promo_delete'),
]

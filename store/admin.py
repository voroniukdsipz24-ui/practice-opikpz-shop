from django.contrib import admin
from .models import Category, Product, Order, OrderItem, Cart, CartItem, Review, Wishlist, PromoCode


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug']
    prepopulated_fields = {'slug': ('name',)}


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ['price', 'get_cost']

    def get_cost(self, obj):
        return obj.get_cost()
    get_cost.short_description = 'Вартість'


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'price', 'stock', 'available']
    list_filter = ['available', 'category']
    list_editable = ['price', 'stock', 'available']
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ['name', 'description']


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'status', 'total_price', 'discount_amount', 'created']
    list_filter = ['status']
    inlines = [OrderItemInline]
    readonly_fields = ['created', 'updated']


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['user', 'product', 'rating', 'created']
    list_filter = ['rating']


@admin.register(PromoCode)
class PromoCodeAdmin(admin.ModelAdmin):
    list_display = ['code', 'discount_percent', 'is_active', 'created']
    list_editable = ['is_active']


admin.site.register(Cart)
admin.site.register(CartItem)
admin.site.register(Wishlist)

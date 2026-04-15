def cart_count(request):
    count = 0
    if request.user.is_authenticated:
        try:
            cart = request.user.cart
            count = cart.get_total_items()
        except Exception:
            count = 0
    return {'cart_count': count}

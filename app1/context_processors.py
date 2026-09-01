from .models import Product, CATEGORY_CHOICES


def nav_categories(request):
    """Expose only the product categories that actually have products so the
    header "Products" dropdown never links to an empty category page."""
    present = set(
        Product.objects.values_list('category', flat=True).distinct()
    )
    categories = [
        {'code': code, 'label': label}
        for code, label in CATEGORY_CHOICES
        if code in present
    ]
    return {
        'nav_categories': categories,
        'nav_category_codes': present,
    }

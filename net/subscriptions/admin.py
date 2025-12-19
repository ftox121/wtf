from django.contrib import admin
from .models import Subscription, Category

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'icon']

@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ['name', 'user', 'amount', 'currency', 'frequency', 'next_payment', 'is_active']
    list_filter = ['is_active', 'frequency', 'category']
    search_fields = ['name', 'description']
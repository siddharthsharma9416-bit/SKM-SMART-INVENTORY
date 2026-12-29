from django.contrib import admin
from .models import Product, DamageReport, Notification


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('id', 'brand', 'name', 'category', 'quantity', 'mfg_date', 'expiry_date', 'rack')
    list_filter = ('category',)
    search_fields = ('brand', 'name', 'rack')


@admin.register(DamageReport)
class DamageReportAdmin(admin.ModelAdmin):
    list_display = ('id', 'product', 'quantity', 'reason', 'status', 'submitted_by', 'created_at')
    list_filter = ('status', 'reason')
    search_fields = ('product__name', 'product__brand')


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'product', 'is_read', 'created_at')
    list_filter = ('is_read',)
    search_fields = ('title', 'message')

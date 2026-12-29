from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    ProductViewSet,
    DamageReportViewSet,
    NotificationViewSet,
    dashboard_summary,
    check_expiry,
    admin_login,
    admin_logout
)

router = DefaultRouter()

router.register('products', ProductViewSet, basename='product')
router.register('damage-reports', DamageReportViewSet, basename='damage-report')
router.register('notifications', NotificationViewSet, basename='notification')

urlpatterns = [
    path('', include(router.urls)),
    path('dashboard/', dashboard_summary, name='dashboard-summary'),
    path('check-expiry/', check_expiry, name='check-expiry'),
    path('admin-login/', admin_login, name='admin-login'),
    path('admin-logout/', admin_logout, name='admin-logout'),
]

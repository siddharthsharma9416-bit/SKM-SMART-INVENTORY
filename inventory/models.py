
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


# PRODUCT INVENTORY
class Product(models.Model):

    CATEGORY_CHOICES = [
        ('Namkeen', 'Namkeen'),
        ('Biscuits', 'Biscuits'),
        ('Cold Drinks', 'Cold Drinks'),
        ('Grocery', 'Grocery'),
        ('Dairy', 'Dairy'),
        ('Personal Care', 'Personal Care'),
    ]

    brand = models.CharField(max_length=100)
    name = models.CharField(max_length=150)
    category = models.CharField(
        max_length=50,
        choices=CATEGORY_CHOICES
    )

    quantity = models.PositiveIntegerField(default=0)
    mfg_date = models.DateField()
    expiry_date = models.DateField()
    rack = models.CharField(max_length=50, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def shelf_life(self):
        today = timezone.localdate()

        total_days = (self.expiry_date - self.mfg_date).days
        remaining_days = (self.expiry_date - today).days

        if today > self.expiry_date:
            return {'percent': 0, 'status': 'Expired'}

        if total_days <= 0:
            return {'percent': 0, 'status': 'Invalid'}

        percent = round((remaining_days / total_days) * 100)

        if percent >= 60:
            status = 'Good'
        elif percent >= 40:
            status = 'Near Expiry'
        else:
            status = 'Critical'

        return {
            'percent': max(0, min(100, percent)),
            'status': status
        }

    def __str__(self):
        return f"{self.brand} - {self.name}"


# DAMAGE REPORT
class DamageReport(models.Model):

    REASON_CHOICES = [
        ('Broken', 'Broken'),
        ('Leakage', 'Leakage'),
        ('Packaging Damage', 'Packaging Damage'),
        ('Other', 'Other'),
    ]

    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name='damage_reports'
    )

    quantity = models.PositiveIntegerField()
    reason = models.CharField(
        max_length=50,
        choices=REASON_CHOICES
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Pending'
    )

    submitted_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='submitted_damage_reports'
    )

    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_damage_reports'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.product.name} - {self.status}"


# NOTIFICATIONS
class Notification(models.Model):

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )

    title = models.CharField(max_length=150)
    message = models.TextField()

    alert_key = models.CharField(
        max_length=200,
        unique=True
    )

    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

from datetime import timedelta

from django.contrib.auth import authenticate, login as django_login, logout as django_logout
from django.db import transaction
from django.db.models import Sum
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_POST
import json

from rest_framework import viewsets, status
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response

from .models import Product, DamageReport, Notification
from .serializers import (
    ProductSerializer,
    DamageReportSerializer,
    NotificationSerializer
)


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all().order_by('-id')
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Product.objects.all().order_by('-id')

        category = self.request.query_params.get('category')
        search = self.request.query_params.get('search')

        if category:
            queryset = queryset.filter(category=category)

        if search:
            queryset = queryset.filter(
                name__icontains=search
            ) | queryset.filter(
                brand__icontains=search
            )

        return queryset


class DamageReportViewSet(viewsets.ModelViewSet):
    queryset = DamageReport.objects.all().order_by('-id')
    serializer_class = DamageReportSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if self.request.user.is_staff:
            return DamageReport.objects.all().order_by('-id')

        return DamageReport.objects.filter(
            submitted_by=self.request.user
        ).order_by('-id')

    def perform_create(self, serializer):
        serializer.save(submitted_by=self.request.user)

    @action(
        detail=True,
        methods=['post'],
        permission_classes=[IsAdminUser]
    )
    def approve(self, request, pk=None):
        with transaction.atomic():
            report = DamageReport.objects.select_for_update().get(pk=pk)

            if report.status != 'Pending':
                return Response(
                    {'error': 'Report already reviewed.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            product = Product.objects.select_for_update().get(
                pk=report.product_id
            )

            if report.quantity <= 0 or report.quantity > product.quantity:
                return Response(
                    {'error': 'Invalid damage quantity or insufficient stock.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            product.quantity -= report.quantity
            product.save()

            report.status = 'Approved'
            report.reviewed_by = request.user
            report.reviewed_at = timezone.now()
            report.save()

            Notification.objects.create(
                product=product,
                title='Damage Report Approved',
                message=f'{report.quantity} units of {product.name} deducted.',
                alert_key=f'damage-approved-{report.id}'
            )

        return Response({'message': 'Damage approved and stock deducted.'})

    @action(
        detail=True,
        methods=['post'],
        permission_classes=[IsAdminUser]
    )
    def reject(self, request, pk=None):
        report = self.get_object()

        if report.status != 'Pending':
            return Response(
                {'error': 'Report already reviewed.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        report.status = 'Rejected'
        report.reviewed_by = request.user
        report.reviewed_at = timezone.now()
        report.save()

        return Response({'message': 'Damage report rejected.'})


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Notification.objects.all().order_by('-created_at')
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def dashboard_summary(request):
    today = timezone.localdate()

    products = Product.objects.all()

    total_products = products.count()
    total_stock = products.aggregate(
        total=Sum('quantity')
    )['total'] or 0

    near_expiry = 0
    critical = 0
    expired = 0

    for product in products:
        info = product.shelf_life()
        if info['status'] == 'Near Expiry':
            near_expiry += 1
        elif info['status'] == 'Critical':
            critical += 1
        elif info['status'] == 'Expired':
            expired += 1

    pending_damage = DamageReport.objects.filter(
        status='Pending'
    ).count()

    return Response({
        'total_products': total_products,
        'total_stock': total_stock,
        'near_expiry': near_expiry,
        'critical': critical,
        'expired': expired,
        'pending_damage': pending_damage
    })


@api_view(['POST'])
@permission_classes([IsAdminUser])
def check_expiry(request):
    today = timezone.localdate()
    products = Product.objects.all()

    created = 0

    for product in products:
        info = product.shelf_life()
        product_status = info['status']

        if product_status in ['Near Expiry', 'Critical', 'Expired']:
            alert_key = f"expiry-{product.id}-{product.expiry_date}-{product_status}"

            _, was_created = Notification.objects.get_or_create(
                alert_key=alert_key,
                defaults={
                    'product': product,
                    'title': f'{product.name} - {product_status}',
                    'message': (
                        f'{product.brand} {product.name} '
                        f'has expiry status: {product_status}.'
                    )
                }
            )

            if was_created:
                created += 1

    return Response({
        'message': 'Expiry check completed.',
        'new_notifications': created
    })


@require_POST
def admin_login(request):
    try:
        data = json.loads(request.body or '{}')
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid request.'}, status=400)

    username = str(data.get('username', '')).strip()
    password = str(data.get('password', ''))

    user = authenticate(request, username=username, password=password)
    if user is None:
        return JsonResponse({'error': 'Invalid username or password!'}, status=401)

    if not user.is_staff:
        return JsonResponse({'error': 'This account does not have admin access.'}, status=403)

    django_login(request, user)
    return JsonResponse({'username': user.username})


@require_POST
def admin_logout(request):
    django_logout(request)
    return JsonResponse({'message': 'Logged out.'})

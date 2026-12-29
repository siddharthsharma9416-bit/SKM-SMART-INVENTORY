from rest_framework import serializers
from .models import Product, DamageReport, Notification


class ProductSerializer(serializers.ModelSerializer):

    shelf_life_info = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')

    def get_shelf_life_info(self, obj):
        return obj.shelf_life()


class DamageReportSerializer(serializers.ModelSerializer):

    product_name = serializers.CharField(
        source='product.name',
        read_only=True
    )

    class Meta:
        model = DamageReport
        fields = '__all__'
        read_only_fields = (
            'status',
            'submitted_by',
            'reviewed_by',
            'created_at',
            'reviewed_at'
        )


class NotificationSerializer(serializers.ModelSerializer):

    class Meta:
        model = Notification
        fields = '__all__'
        read_only_fields = ('created_at',)

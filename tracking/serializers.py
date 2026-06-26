from rest_framework import serializers
from .models import Parcel, ParcelHistory

class ParcelHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model  = ParcelHistory
        fields = ['status', 'changed_at', 'note']

class ParcelSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    history        = ParcelHistorySerializer(many=True, read_only=True)

    class Meta:
        model  = Parcel
        fields = [
            'id', 'tracking_number', 'sender_name', 'recipient_name',
            'recipient_address', 'recipient_email', 'status',
            'status_display', 'created_at', 'updated_at', 'history'
        ]
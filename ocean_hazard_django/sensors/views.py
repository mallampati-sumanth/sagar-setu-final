from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from .models import Sensor, SensorReading
from .serializers import (
    SensorSerializer, SensorDetailSerializer, 
    SensorReadingSerializer
)


class SensorViewSet(viewsets.ModelViewSet):
    """ViewSet for Sensor model"""
    queryset = Sensor.objects.all()
    serializer_class = SensorSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['sensor_type', 'status', 'is_active']
    search_fields = ['name', 'location', 'id']
    ordering_fields = ['name', 'installation_date', 'battery_level']
    ordering = ['name']
    
    def get_serializer_class(self):
        """Use detailed serializer for retrieve action"""
        if self.action == 'retrieve':
            return SensorDetailSerializer
        return SensorSerializer
    
    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get only active sensors"""
        active_sensors = self.queryset.filter(is_active=True, status='active')
        serializer = self.get_serializer(active_sensors, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def low_battery(self, request):
        """Get sensors with low battery"""
        low_battery = self.queryset.filter(battery_level__lt=30, is_active=True)
        serializer = self.get_serializer(low_battery, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def maintenance_required(self, request):
        """Get sensors requiring maintenance"""
        maintenance = self.queryset.filter(status='maintenance_required')
        serializer = self.get_serializer(maintenance, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def mark_maintenance(self, request, pk=None):
        """Mark sensor as maintained"""
        sensor = self.get_object()
        sensor.last_maintenance = timezone.now()
        sensor.status = 'active'
        sensor.save()
        serializer = self.get_serializer(sensor)
        return Response(serializer.data)


class SensorReadingViewSet(viewsets.ModelViewSet):
    """ViewSet for SensorReading model"""
    queryset = SensorReading.objects.all().select_related('sensor')
    serializer_class = SensorReadingSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['sensor', 'sensor__sensor_type']
    ordering_fields = ['timestamp']
    ordering = ['-timestamp']
    
    def perform_create(self, serializer):
        """Update sensor's last_reading when creating a reading"""
        reading = serializer.save()
        reading.sensor.last_reading = reading.timestamp
        reading.sensor.save(update_fields=['last_reading'])
    
    @action(detail=False, methods=['get'])
    def recent(self, request):
        """Get recent readings (last 24 hours)"""
        from datetime import timedelta
        cutoff = timezone.now() - timedelta(hours=24)
        recent_readings = self.queryset.filter(timestamp__gte=cutoff)
        serializer = self.get_serializer(recent_readings, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def anomalies(self, request):
        """Get anomalous readings"""
        # Find readings with extreme values
        anomalous = self.queryset.filter(
            temperature__lt=5
        ) | self.queryset.filter(
            temperature__gt=35
        ) | self.queryset.filter(
            ph__lt=7.0
        ) | self.queryset.filter(
            ph__gt=9.0
        )
        serializer = self.get_serializer(anomalous, many=True)
        return Response(serializer.data)

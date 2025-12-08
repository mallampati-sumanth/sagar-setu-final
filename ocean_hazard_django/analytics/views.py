from rest_framework import viewsets, filters, status
from rest_framework.decorators import action, api_view
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from django.db.models import Count, Avg, Q
from datetime import timedelta
from .models import DashboardMetric, AlertSummary, WaterQualityTrend
from .serializers import (
    DashboardMetricSerializer, AlertSummarySerializer,
    WaterQualityTrendSerializer, AnalyticsSummarySerializer
)
from reports.models import Report
from sensors.models import Sensor


class DashboardMetricViewSet(viewsets.ModelViewSet):
    """ViewSet for DashboardMetric model"""
    queryset = DashboardMetric.objects.all()
    serializer_class = DashboardMetricSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['metric_type', 'location', 'date']
    ordering_fields = ['date', 'value']
    ordering = ['-date']
    
    @action(detail=False, methods=['get'])
    def latest(self, request):
        """Get latest metrics for dashboard"""
        latest_date = DashboardMetric.objects.latest('date').date
        latest_metrics = self.queryset.filter(date=latest_date)
        serializer = self.get_serializer(latest_metrics, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def trends(self, request):
        """Get metric trends over time"""
        metric_type = request.query_params.get('metric_type', 'total_reports')
        days = int(request.query_params.get('days', 30))
        
        cutoff_date = timezone.now().date() - timedelta(days=days)
        trends = self.queryset.filter(
            metric_type=metric_type,
            date__gte=cutoff_date
        ).order_by('date')
        
        serializer = self.get_serializer(trends, many=True)
        return Response(serializer.data)


class AlertSummaryViewSet(viewsets.ModelViewSet):
    """ViewSet for AlertSummary model"""
    queryset = AlertSummary.objects.all()
    serializer_class = AlertSummarySerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['region', 'alert_level', 'date']
    ordering_fields = ['date', 'hazard_count', 'critical_incidents']
    ordering = ['-date', '-critical_incidents']
    
    @action(detail=False, methods=['get'])
    def current(self, request):
        """Get current day alerts"""
        today = timezone.now().date()
        current_alerts = self.queryset.filter(date=today)
        serializer = self.get_serializer(current_alerts, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def critical_regions(self, request):
        """Get regions with critical alerts"""
        critical = self.queryset.filter(alert_level='critical').order_by('-critical_incidents')
        serializer = self.get_serializer(critical, many=True)
        return Response(serializer.data)


class WaterQualityTrendViewSet(viewsets.ModelViewSet):
    """ViewSet for WaterQualityTrend model"""
    queryset = WaterQualityTrend.objects.all()
    serializer_class = WaterQualityTrendSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['region', 'date']
    ordering_fields = ['date', 'pollution_index']
    ordering = ['-date']
    
    @action(detail=False, methods=['get'])
    def poor_quality(self, request):
        """Get areas with poor water quality"""
        poor = self.queryset.filter(pollution_index__gt=75)
        serializer = self.get_serializer(poor, many=True)
        return Response(serializer.data)


@api_view(['GET'])
def analytics_summary(request):
    """Comprehensive analytics summary"""
    # Calculate metrics
    total_reports = Report.objects.count()
    verified_reports = Report.objects.filter(verified=True).count()
    pending_reports = Report.objects.filter(status='pending').count()
    critical_alerts = Report.objects.filter(severity='critical', verified=True).count()
    active_sensors = Sensor.objects.filter(is_active=True).count()
    
    # Report trends (last 30 days)
    thirty_days_ago = timezone.now() - timedelta(days=30)
    daily_reports = Report.objects.filter(
        date_reported__gte=thirty_days_ago
    ).extra(
        select={'day': 'date(date_reported)'}
    ).values('day').annotate(count=Count('id')).order_by('day')
    
    # Severity distribution
    severity_dist = Report.objects.values('severity').annotate(
        count=Count('id')
    )
    severity_distribution = {item['severity']: item['count'] for item in severity_dist}
    
    # Top hazard types
    top_hazards = Report.objects.values('report_type').annotate(
        count=Count('id')
    ).order_by('-count')[:5]
    
    # Regional alerts
    regional = AlertSummary.objects.filter(
        date=timezone.now().date()
    ).order_by('-critical_incidents')[:10]
    
    data = {
        'total_reports': total_reports,
        'verified_reports': verified_reports,
        'pending_reports': pending_reports,
        'critical_alerts': critical_alerts,
        'active_sensors': active_sensors,
        'average_water_quality': 0,  # Calculate from water quality trends
        'report_trend': list(daily_reports),
        'severity_distribution': severity_distribution,
        'top_hazard_types': list(top_hazards),
        'regional_alerts': AlertSummarySerializer(regional, many=True).data
    }
    
    serializer = AnalyticsSummarySerializer(data=data)
    serializer.is_valid(raise_exception=True)
    return Response(serializer.data)

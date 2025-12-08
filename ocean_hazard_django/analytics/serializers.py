from rest_framework import serializers
from .models import DashboardMetric, AlertSummary, WaterQualityTrend, UserActivityLog


class DashboardMetricSerializer(serializers.ModelSerializer):
    """Serializer for DashboardMetric model"""
    
    class Meta:
        model = DashboardMetric
        fields = [
            'id', 'metric_type', 'value', 'unit', 'date', 'location', 'created_at'
        ]
        read_only_fields = ['created_at']


class AlertSummarySerializer(serializers.ModelSerializer):
    """Serializer for AlertSummary model"""
    
    class Meta:
        model = AlertSummary
        fields = [
            'id', 'region', 'alert_level', 'hazard_count', 'critical_incidents',
            'date', 'last_updated', 'oil_spills', 'plastic_debris', 
            'chemical_pollution', 'marine_distress'
        ]
        read_only_fields = ['last_updated']


class WaterQualityTrendSerializer(serializers.ModelSerializer):
    """Serializer for WaterQualityTrend model"""
    
    class Meta:
        model = WaterQualityTrend
        fields = [
            'id', 'location', 'date', 'avg_temperature', 'avg_ph', 
            'avg_dissolved_oxygen', 'avg_turbidity', 'avg_salinity',
            'quality_index', 'quality_status', 'sample_count', 'created_at'
        ]
        read_only_fields = ['created_at']


class UserActivityLogSerializer(serializers.ModelSerializer):
    """Serializer for UserActivityLog model"""
    user_name = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = UserActivityLog
        fields = [
            'id', 'user', 'user_name', 'activity_type', 'description',
            'ip_address', 'timestamp', 'related_report_id', 'related_sensor_id'
        ]
        read_only_fields = ['timestamp']


class DashboardStatsSerializer(serializers.Serializer):
    """Serializer for dashboard statistics"""
    total_reports = serializers.IntegerField()
    active_sensors = serializers.IntegerField()
    critical_alerts = serializers.IntegerField()
    verified_reports = serializers.IntegerField()
    pending_reports = serializers.IntegerField()
    total_users = serializers.IntegerField()
    recent_activity_count = serializers.IntegerField()


class ChartDataSerializer(serializers.Serializer):
    """Serializer for chart data"""
    labels = serializers.ListField(child=serializers.CharField())
    datasets = serializers.ListField(
        child=serializers.DictField(
            child=serializers.CharField()
        )
    )


class AnalyticsSummarySerializer(serializers.Serializer):
    """Combined analytics summary serializer"""
    dashboard_stats = DashboardStatsSerializer()
    recent_alerts = AlertSummarySerializer(many=True)
    trend_data = WaterQualityTrendSerializer(many=True)
    activity_log = UserActivityLogSerializer(many=True)
    chart_data = ChartDataSerializer(many=True, required=False)
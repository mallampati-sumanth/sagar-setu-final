from rest_framework import serializers
from .models import Report, ReportImage, ReportComment
from users.serializers import PublicUserSerializer


class ReportImageSerializer(serializers.ModelSerializer):
    """Serializer for ReportImage model"""
    
    class Meta:
        model = ReportImage
        fields = ['id', 'image', 'caption', 'uploaded_at']
        read_only_fields = ['uploaded_at']


class ReportCommentSerializer(serializers.ModelSerializer):
    """Serializer for ReportComment model"""
    author = PublicUserSerializer(read_only=True)
    
    class Meta:
        model = ReportComment
        fields = ['id', 'author', 'content', 'created_at', 'is_internal']
        read_only_fields = ['created_at']


class ReportSerializer(serializers.ModelSerializer):
    """Serializer for Report model"""
    coordinates = serializers.ReadOnlyField()
    reported_by = PublicUserSerializer(read_only=True)
    verified_by = PublicUserSerializer(read_only=True)
    images = ReportImageSerializer(many=True, read_only=True)
    comments = ReportCommentSerializer(many=True, read_only=True)
    
    class Meta:
        model = Report
        fields = [
            'id', 'report_type', 'title', 'description', 'location', 
            'latitude', 'longitude', 'coordinates', 'severity', 'status',
            'reported_by', 'reporter_name', 'reporter_email', 'reporter_type',
            'date_reported', 'date_verified', 'date_resolved', 'verified',
            'verified_by', 'estimated_area', 'estimated_impact', 'actions_taken',
            'priority_score', 'images', 'comments'
        ]
        read_only_fields = [
            'date_reported', 'date_verified', 'date_resolved', 'verified',
            'verified_by', 'images', 'comments'
        ]


class ReportCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating reports"""

    
    class Meta:
        model = Report
        fields = [
            'report_type', 'title', 'description', 'location', 
            'latitude', 'longitude', 'severity', 'reporter_name', 
            'reporter_email', 'estimated_area', 'estimated_impact'
        ]
    
    def create(self, validated_data):
        # Auto-generate report ID
        last_report = Report.objects.order_by('-id').first()
        if last_report:
            last_id_num = int(last_report.id.split('-')[1])
            new_id = f"RPT-{str(last_id_num + 1).zfill(3)}"
        else:
            new_id = "RPT-001"
        
        validated_data['id'] = new_id
        
        # Set reporter information if user is authenticated
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            validated_data['reported_by'] = request.user
            validated_data['reporter_type'] = request.user.user_type
            if not validated_data.get('reporter_name'):
                validated_data['reporter_name'] = request.user.full_name
            if not validated_data.get('reporter_email'):
                validated_data['reporter_email'] = request.user.email
        
        return super().create(validated_data)


class ReportDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for single report view"""
    coordinates = serializers.ReadOnlyField()
    reported_by = PublicUserSerializer(read_only=True)
    verified_by = PublicUserSerializer(read_only=True)
    images = ReportImageSerializer(many=True, read_only=True)
    comments = ReportCommentSerializer(many=True, read_only=True)
    
    class Meta:
        model = Report
        fields = '__all__'
        read_only_fields = [
            'id', 'date_reported', 'date_verified', 'date_resolved', 
            'verified', 'verified_by', 'reported_by'
        ]


class ReportUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating reports (admin only)"""
    
    class Meta:
        model = Report
        fields = [
            'status', 'severity', 'verified', 'actions_taken', 
            'priority_score', 'estimated_impact'
        ]


class ReportListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for report lists"""
    coordinates = serializers.ReadOnlyField()
    reported_by_name = serializers.CharField(source='reported_by.full_name', read_only=True)
    image_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Report
        fields = [
            'id', 'report_type', 'title', 'location', 'coordinates',
            'severity', 'status', 'verified', 'date_reported',
            'reported_by_name', 'reporter_name', 'image_count'
        ]
    
    def get_image_count(self, obj):
        return obj.images.count()


class ReportCommentCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating report comments"""
    
    class Meta:
        model = ReportComment
        fields = ['content', 'is_internal']
    
    def create(self, validated_data):
        # Set author from request context
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            validated_data['author'] = request.user
        
        # Set report from URL parameter
        report_id = self.context.get('report_id')
        if report_id:
            try:
                report = Report.objects.get(id=report_id)
                validated_data['report'] = report
            except Report.DoesNotExist:
                raise serializers.ValidationError("Report not found")
        
        return super().create(validated_data)


class ReportGeoJSONSerializer(serializers.ModelSerializer):
    """GeoJSON format serializer for map integration"""
    
    class Meta:
        model = Report
        fields = [
            'id', 'report_type', 'title', 'description', 'latitude', 'longitude',
            'severity', 'status', 'verified', 'date_reported'
        ]
    
    def to_representation(self, instance):
        """Convert to GeoJSON Feature format"""
        data = super().to_representation(instance)
        return {
            'type': 'Feature',
            'geometry': {
                'type': 'Point',
                'coordinates': [float(instance.longitude), float(instance.latitude)]
            },
            'properties': {
                'id': data['id'],
                'report_type': data['report_type'],
                'title': data['title'],
                'description': data['description'],
                'severity': data['severity'],
                'status': data['status'],
                'verified': data['verified'],
                'date_reported': data['date_reported']
            }
        }
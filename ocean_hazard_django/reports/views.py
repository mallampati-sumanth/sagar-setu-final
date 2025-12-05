from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly, IsAdminUser
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from .models import Report, ReportImage, ReportComment
from .serializers import (
    ReportSerializer, ReportDetailSerializer, ReportCreateSerializer,
    ReportImageSerializer, ReportCommentSerializer, ReportGeoJSONSerializer
)


class ReportViewSet(viewsets.ModelViewSet):
    """ViewSet for Report model"""
    queryset = Report.objects.all().select_related('reported_by', 'verified_by')
    serializer_class = ReportSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['report_type', 'severity', 'status', 'verified', 'reported_by']
    search_fields = ['title', 'description', 'location']
    ordering_fields = ['date_reported', 'priority_score', 'severity']
    ordering = ['-date_reported']
    
    def get_serializer_class(self):
        """Use appropriate serializer based on action"""
        if self.action == 'create':
            return ReportCreateSerializer
        elif self.action == 'retrieve':
            return ReportDetailSerializer
        return ReportSerializer
    
    def get_queryset(self):
        """Filter queryset based on user permissions"""
        queryset = super().get_queryset()
        
        # Non-authenticated users only see verified reports
        if not self.request.user.is_authenticated:
            return queryset.filter(verified=True)
        
        # Regular users see verified + their own reports
        if not self.request.user.is_staff:
            return queryset.filter(
                verified=True
            ) | queryset.filter(
                reported_by=self.request.user
            )
        
        # Staff see everything
        return queryset
    
    def perform_create(self, serializer):
        """Set reported_by to current user"""
        serializer.save(reported_by=self.request.user)
    
    @action(detail=False, methods=['get'])
    def pending(self, request):
        """Get pending reports (staff only)"""
        if not request.user.is_staff:
            return Response(
                {'error': 'Permission denied'},
                status=status.HTTP_403_FORBIDDEN
            )
        pending = self.queryset.filter(status='pending')
        serializer = self.get_serializer(pending, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def critical(self, request):
        """Get critical severity reports"""
        critical = self.queryset.filter(severity='critical', verified=True)
        serializer = self.get_serializer(critical, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def geojson(self, request):
        """Get reports as GeoJSON for mapping"""
        reports = self.get_queryset().filter(verified=True)
        
        # Apply filters
        report_type = request.query_params.get('report_type')
        severity = request.query_params.get('severity')
        
        if report_type:
            reports = reports.filter(report_type=report_type)
        if severity:
            reports = reports.filter(severity=severity)
        
        serializer = ReportGeoJSONSerializer(reports, many=True)
        
        return Response({
            'type': 'FeatureCollection',
            'features': serializer.data
        })
    
    @action(detail=True, methods=['post'], permission_classes=[IsAdminUser])
    def verify(self, request, pk=None):
        """Verify a report (admin only)"""
        report = self.get_object()
        report.verified = True
        report.verified_by = request.user
        report.verification_date = timezone.now()
        report.status = 'verified'
        report.save()
        
        serializer = self.get_serializer(report)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], permission_classes=[IsAdminUser])
    def resolve(self, request, pk=None):
        """Mark report as resolved"""
        report = self.get_object()
        report.status = 'resolved'
        report.resolved_date = timezone.now()
        report.resolution_notes = request.data.get('resolution_notes', '')
        report.save()
        
        serializer = self.get_serializer(report)
        return Response(serializer.data)


class ReportImageViewSet(viewsets.ModelViewSet):
    """ViewSet for ReportImage model"""
    queryset = ReportImage.objects.all().select_related('report')
    serializer_class = ReportImageSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['report', 'has_geotag', 'location_verified']


class ReportCommentViewSet(viewsets.ModelViewSet):
    """ViewSet for ReportComment model"""
    queryset = ReportComment.objects.all().select_related('report', 'author')
    serializer_class = ReportCommentSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['report', 'author']
    ordering = ['-created_at']
    
    def perform_create(self, serializer):
        """Set author to current user"""
        serializer.save(author=self.request.user)

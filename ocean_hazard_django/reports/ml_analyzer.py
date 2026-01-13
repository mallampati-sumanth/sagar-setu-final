"""
Advanced ML Analysis System for Ocean Hazard Reports
Provides comprehensive analysis of images, locations, descriptions, and automated verification
"""

import os
import json
import re
import random
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import math
from PIL import Image, ExifTags
from PIL.ExifTags import TAGS
import io
import base64

from django.conf import settings
from django.utils import timezone
# Removed GIS dependencies to avoid GDAL requirement

# Try to import ML libraries with fallback for demo
try:
    import numpy as np
    ML_AVAILABLE = True
except ImportError:
    ML_AVAILABLE = False
    import random


class MLHazardAnalyzer:
    """Comprehensive ML analyzer for ocean hazard reports"""
    
    # Hazard classification patterns
    HAZARD_PATTERNS = {
        'oil_spill': {
            'keywords': ['oil', 'spill', 'petroleum', 'crude', 'slick', 'black water', 'fuel leak', 'tar'],
            'color_indicators': ['black', 'dark brown', 'rainbow sheen', 'iridescent'],
            'severity_indicators': ['large area', 'spreading', 'wildlife affected', 'beach contamination']
        },
        'plastic_debris': {
            'keywords': ['plastic', 'bottles', 'bags', 'debris', 'trash', 'waste', 'litter', 'garbage'],
            'color_indicators': ['white', 'clear', 'colorful', 'mixed colors'],
            'severity_indicators': ['dense accumulation', 'large quantity', 'floating mass']
        },
        'chemical_pollution': {
            'keywords': ['chemical', 'foam', 'bubbles', 'discolored water', 'toxic', 'industrial waste'],
            'color_indicators': ['unusual color', 'green', 'red', 'yellow water', 'foam'],
            'severity_indicators': ['strong odor', 'dead fish', 'skin irritation']
        },
        'marine_life_distress': {
            'keywords': ['dead fish', 'dying', 'whale', 'dolphin', 'turtle', 'stranded', 'beached'],
            'color_indicators': ['red water', 'algae bloom'],
            'severity_indicators': ['mass mortality', 'multiple species', 'large animals']
        },
        'algae_bloom': {
            'keywords': ['algae', 'bloom', 'red tide', 'green water', 'thick water', 'scum'],
            'color_indicators': ['red', 'green', 'brown', 'thick consistency'],
            'severity_indicators': ['extensive area', 'thick coverage', 'fish kills']
        }
    }
    
    # Location validation thresholds
    LOCATION_THRESHOLDS = {
        'coastal_distance': 50,  # km from coast
        'depth_analysis': True,
        'current_patterns': True
    }
    
    def __init__(self):
        self.ml_enabled = ML_AVAILABLE
        self.confidence_threshold = 0.7
        
    def analyze_report(self, report) -> Dict:
        """
        Comprehensive analysis of a report including all aspects
        Returns detailed analysis with recommendations
        """
        analysis = {
            'report_id': report.id,
            'timestamp': timezone.now().isoformat(),
            'overall_score': 0,
            'confidence': 0,
            'analysis_results': {},
            'recommendations': [],
            'automated_actions': [],
            'verification_status': 'pending'
        }
        
        try:
            # 1. Text Analysis
            text_analysis = self._analyze_text_content(report)
            analysis['analysis_results']['text'] = text_analysis
            
            # 2. Location Analysis
            location_analysis = self._analyze_location(report)
            analysis['analysis_results']['location'] = location_analysis
            
            # 3. Image Analysis
            if report.images.exists():
                image_analysis = self._analyze_images(report)
                analysis['analysis_results']['images'] = image_analysis
            else:
                analysis['analysis_results']['images'] = {
                    'status': 'no_images',
                    'score': 0,
                    'confidence': 0
                }
            
            # 4. Temporal Analysis
            temporal_analysis = self._analyze_temporal_patterns(report)
            analysis['analysis_results']['temporal'] = temporal_analysis
            
            # 5. Cross-reference with historical data
            historical_analysis = self._analyze_historical_context(report)
            analysis['analysis_results']['historical'] = historical_analysis
            
            # 6. Community Validation Analysis
            community_analysis = self._analyze_community_validation(report)
            analysis['analysis_results']['community'] = community_analysis
            
            # 7. Calculate overall scores
            analysis = self._calculate_overall_scores(analysis)
            
            # 8. Generate recommendations
            analysis = self._generate_recommendations(analysis, report)
            
            # 9. Determine automated actions
            analysis = self._determine_automated_actions(analysis, report)
            
        except Exception as e:
            analysis['error'] = str(e)
            analysis['analysis_results']['error'] = f"Analysis failed: {str(e)}"
        
        return analysis
    
    def _analyze_text_content(self, report) -> Dict:
        """Advanced text analysis using NLP techniques"""
        text_content = f"{report.title} {report.description}".lower()
        
        analysis = {
            'hazard_classification': {},
            'severity_indicators': [],
            'urgency_score': 0,
            'credibility_score': 0,
            'language_quality': 0
        }
        
        # Hazard type classification
        max_score = 0
        predicted_type = None
        
        for hazard_type, patterns in self.HAZARD_PATTERNS.items():
            score = 0
            matched_keywords = []
            
            # Keyword matching
            for keyword in patterns['keywords']:
                if keyword in text_content:
                    score += 1
                    matched_keywords.append(keyword)
            
            # Color indicator matching
            for color in patterns['color_indicators']:
                if color in text_content:
                    score += 0.5
            
            # Severity indicator matching
            severity_score = 0
            for indicator in patterns['severity_indicators']:
                if indicator in text_content:
                    severity_score += 1
                    analysis['severity_indicators'].append(indicator)
            
            final_score = score + (severity_score * 0.3)
            
            analysis['hazard_classification'][hazard_type] = {
                'score': final_score,
                'matched_keywords': matched_keywords,
                'confidence': min(final_score / len(patterns['keywords']), 1.0)
            }
            
            if final_score > max_score:
                max_score = final_score
                predicted_type = hazard_type
        
        # Urgency analysis
        urgency_keywords = ['urgent', 'emergency', 'immediate', 'critical', 'dangerous', 'spreading']
        urgency_score = sum(1 for keyword in urgency_keywords if keyword in text_content)
        analysis['urgency_score'] = min(urgency_score / len(urgency_keywords), 1.0)
        
        # Credibility analysis
        credibility_indicators = {
            'positive': ['witnessed', 'observed', 'measured', 'documented', 'coordinates', 'time'],
            'negative': ['heard', 'maybe', 'possibly', 'unclear', 'not sure']
        }
        
        positive_score = sum(1 for word in credibility_indicators['positive'] if word in text_content)
        negative_score = sum(1 for word in credibility_indicators['negative'] if word in text_content)
        
        analysis['credibility_score'] = max(0, (positive_score - negative_score) / 
                                          (positive_score + negative_score + 1))
        
        # Language quality (simple heuristic)
        words = text_content.split()
        if len(words) > 0:
            analysis['language_quality'] = min(len([w for w in words if len(w) > 3]) / len(words), 1.0)
        
        analysis['predicted_hazard_type'] = predicted_type
        analysis['overall_text_score'] = (max_score / 10) * 0.6 + analysis['credibility_score'] * 0.4
        
        return analysis
    
    def _analyze_location(self, report) -> Dict:
        """Advanced geospatial analysis of report location"""
        analysis = {
            'coordinate_validity': False,
            'coastal_proximity': 0,
            'risk_zone_assessment': 'unknown',
            'historical_incident_density': 0,
            'accessibility_score': 0
        }
        
        if report.latitude and report.longitude:
            lat, lng = float(report.latitude), float(report.longitude)
            
            # Basic coordinate validation
            if -90 <= lat <= 90 and -180 <= lng <= 180:
                analysis['coordinate_validity'] = True
                
                # Coastal proximity analysis (simplified)
                # In real implementation, this would use coastal database
                coastal_distance = self._calculate_coastal_distance(lat, lng)
                analysis['coastal_proximity'] = max(0, 1 - (coastal_distance / 100))  # Normalize to 100km
                
                # Risk zone assessment
                analysis['risk_zone_assessment'] = self._assess_risk_zone(lat, lng, report.report_type)
                
                # Historical incident analysis
                analysis['historical_incident_density'] = self._calculate_incident_density(lat, lng, report.report_type)
                
                # Accessibility score
                analysis['accessibility_score'] = self._calculate_accessibility(lat, lng)
        
        return analysis
    
    def _analyze_images(self, report) -> Dict:
        """Advanced image analysis including EXIF, visual content, and authenticity"""
        analysis = {
            'image_count': report.images.count(),
            'geotagged_count': 0,
            'authenticity_scores': [],
            'visual_analysis': {},
            'exif_analysis': {},
            'overall_image_score': 0
        }
        
        total_authenticity = 0
        
        for img in report.images.all():
            img_analysis = self._analyze_single_image(img, report)
            
            # EXIF analysis
            if img.gps_latitude and img.gps_longitude:
                analysis['geotagged_count'] += 1
                
                # Location consistency check
                if report.latitude and report.longitude:
                    distance = self._calculate_distance(
                        report.latitude, report.longitude,
                        img.gps_latitude, img.gps_longitude
                    )
                    consistency_score = max(0, 1 - (distance / 10))  # Within 10km is good
                    img_analysis['location_consistency'] = consistency_score
            
            # Camera authenticity
            if img.camera_make and img.camera_model:
                img_analysis['camera_authenticity'] = self._validate_camera_model(
                    img.camera_make, img.camera_model
                )
            
            # Visual content analysis (mock implementation)
            visual_score = self._analyze_visual_content(img, report.report_type)
            img_analysis['visual_match_score'] = visual_score
            
            # Overall image authenticity
            authenticity_factors = [
                img_analysis.get('location_consistency', 0.5),
                img_analysis.get('camera_authenticity', 0.5),
                img_analysis.get('visual_match_score', 0.5)
            ]
            img_authenticity = sum(authenticity_factors) / len(authenticity_factors)
            analysis['authenticity_scores'].append(img_authenticity)
            total_authenticity += img_authenticity
        
        if analysis['image_count'] > 0:
            analysis['overall_image_score'] = total_authenticity / analysis['image_count']
            analysis['geotagged_percentage'] = analysis['geotagged_count'] / analysis['image_count']
        
        return analysis
    
    def _analyze_single_image(self, image, report) -> Dict:
        """Detailed analysis of a single image"""
        analysis = {}
        
        try:
            # Mock visual analysis - in real implementation would use computer vision
            analysis['estimated_hazard_severity'] = random.uniform(0.3, 0.9) if ML_AVAILABLE else 0.5
            analysis['color_analysis'] = self._mock_color_analysis(report.report_type)
            analysis['object_detection'] = self._mock_object_detection(report.report_type)
            
        except Exception as e:
            analysis['error'] = str(e)
        
        return analysis
    
    def _analyze_temporal_patterns(self, report) -> Dict:
        """Analyze temporal aspects of the report"""
        analysis = {
            'reporting_delay': 0,
            'peak_hazard_time': False,
            'seasonal_relevance': 0,
            'temporal_credibility': 0
        }
        
        now = timezone.now()
        report_time = report.date_reported
        
        # Reporting delay analysis
        delay_hours = (now - report_time).total_seconds() / 3600
        analysis['reporting_delay'] = min(delay_hours / 24, 7)  # Normalize to 7 days
        
        # Peak hazard time analysis (mock)
        hour = report_time.hour
        if report.report_type in ['oil_spill', 'chemical_pollution']:
            # Industrial hazards more likely during work hours
            analysis['peak_hazard_time'] = 8 <= hour <= 18
        elif report.report_type in ['illegal_fishing']:
            # Illegal activities more likely at night
            analysis['peak_hazard_time'] = hour <= 6 or hour >= 20
        
        # Seasonal relevance (mock)
        month = report_time.month
        seasonal_scores = {
            'algae_bloom': [0.3, 0.3, 0.5, 0.7, 0.9, 1.0, 1.0, 0.9, 0.7, 0.5, 0.3, 0.3],
            'coastal_erosion': [0.8, 0.9, 1.0, 0.7, 0.5, 0.3, 0.3, 0.3, 0.5, 0.7, 0.9, 1.0]
        }
        
        if report.report_type in seasonal_scores:
            analysis['seasonal_relevance'] = seasonal_scores[report.report_type][month - 1]
        else:
            analysis['seasonal_relevance'] = 0.7  # Default relevance
        
        return analysis
    
    def _analyze_historical_context(self, report) -> Dict:
        """Analyze report against historical data"""
        from .models import Report
        
        analysis = {
            'similar_reports_nearby': 0,
            'incident_frequency': 0,
            'escalation_pattern': False,
            'duplicate_probability': 0
        }
        
        if report.latitude and report.longitude:
            # Find similar reports within 10km radius in last 30 days
            recent_reports = Report.objects.filter(
                report_type=report.report_type,
                date_reported__gte=timezone.now() - timedelta(days=30)
            ).exclude(id=report.id)
            
            similar_count = 0
            for r in recent_reports:
                if r.latitude and r.longitude:
                    distance = self._calculate_distance(
                        report.latitude, report.longitude,
                        r.latitude, r.longitude
                    )
                    if distance <= 10:  # Within 10km
                        similar_count += 1
            
            analysis['similar_reports_nearby'] = similar_count
            
            # Duplicate probability calculation
            if similar_count > 0:
                # Check for very close reports (within 1km and 24 hours)
                very_recent = recent_reports.filter(
                    date_reported__gte=timezone.now() - timedelta(hours=24)
                )
                
                for r in very_recent:
                    if r.latitude and r.longitude:
                        distance = self._calculate_distance(
                            report.latitude, report.longitude,
                            r.latitude, r.longitude
                        )
                        if distance <= 1:  # Within 1km
                            # High probability of duplicate
                            analysis['duplicate_probability'] = min(0.8 + (distance * 0.1), 1.0)
                            break
        
        return analysis
    
    def _analyze_community_validation(self, report) -> Dict:
        """Analyze community validation data for ML decision making"""
        try:
            from .models_community_validation import CommunityValidation
        except ImportError:
            return {'status': 'not_available', 'score': 0}
        
        analysis = {
            'validation_exists': False,
            'total_votes': 0,
            'upvotes': 0,
            'downvotes': 0,
            'upvote_percentage': 0,
            'confidence_score': 0,
            'validation_active': False,
            'validation_expired': False,
            'community_trust_score': 0,
            'vote_distribution': {},
            'voter_credibility': 0,
            'recommendation': 'NEEDS_REVIEW',  # APPROVE or NEEDS_REVIEW
            'recommendation_confidence': 0
        }
        
        try:
            # Check if community validation exists for this report
            validation = CommunityValidation.objects.filter(report=report).first()
            
            if not validation:
                analysis['status'] = 'no_community_validation'
                return analysis
            
            analysis['validation_exists'] = True
            analysis['total_votes'] = validation.total_votes
            analysis['upvotes'] = validation.upvotes_count
            analysis['downvotes'] = validation.downvotes_count
            analysis['validation_active'] = validation.is_validation_active
            analysis['validation_expired'] = validation.is_expired
            analysis['confidence_score'] = validation.confidence_score
            
            # Calculate upvote percentage
            if validation.total_votes > 0:
                analysis['upvote_percentage'] = (validation.upvotes_count / validation.total_votes) * 100
            
            # Analyze vote distribution
            analysis['vote_distribution'] = {
                'upvote_ratio': validation.upvotes_count / max(validation.total_votes, 1),
                'downvote_ratio': validation.downvotes_count / max(validation.total_votes, 1),
                'vote_count_category': self._categorize_vote_count(validation.total_votes)
            }
            
            # Calculate community trust score based on voting patterns
            community_trust = self._calculate_community_trust(validation)
            analysis['community_trust_score'] = community_trust
            
            # Analyze voter credibility (based on distance, timing, etc.)
            voter_credibility = self._analyze_voter_credibility(validation)
            analysis['voter_credibility'] = voter_credibility
            
            # Generate ML recommendation based on community data
            recommendation, confidence = self._generate_community_based_recommendation(
                validation, community_trust, voter_credibility
            )
            analysis['recommendation'] = recommendation
            analysis['recommendation_confidence'] = confidence
            
            # Additional insights
            analysis['insights'] = []
            
            if validation.total_votes == 0:
                analysis['insights'].append('No community votes yet - wait for validation')
            elif validation.total_votes < 3:
                analysis['insights'].append('Low vote count - needs more community input')
            elif analysis['upvote_percentage'] >= 80:
                analysis['insights'].append('Strong community approval - high credibility')
            elif analysis['upvote_percentage'] <= 20:
                analysis['insights'].append('Strong community rejection - possible fake report')
            elif 40 <= analysis['upvote_percentage'] <= 60:
                analysis['insights'].append('Mixed community response - manual review recommended')
            
            if validation.is_expired and validation.total_votes == 0:
                analysis['insights'].append('Validation expired without votes - low community engagement')
            
        except Exception as e:
            analysis['error'] = str(e)
            analysis['status'] = 'analysis_failed'
        
        return analysis
    
    def _categorize_vote_count(self, total_votes: int) -> str:
        """Categorize the number of votes received"""
        if total_votes == 0:
            return 'no_votes'
        elif total_votes < 3:
            return 'very_low'
        elif total_votes < 5:
            return 'low'
        elif total_votes < 10:
            return 'moderate'
        elif total_votes < 20:
            return 'good'
        else:
            return 'excellent'
    
    def _calculate_community_trust(self, validation) -> float:
        """Calculate trust score based on community voting patterns"""
        if validation.total_votes == 0:
            return 0.0
        
        # Base trust on vote ratio
        upvote_ratio = validation.upvotes_count / validation.total_votes
        
        # Adjust for vote count (more votes = more reliable)
        vote_weight = min(validation.total_votes / 10, 1.0)  # Caps at 10 votes
        
        # Calculate weighted trust score
        trust_score = upvote_ratio * (0.7 + 0.3 * vote_weight)
        
        return round(trust_score, 3)
    
    def _analyze_voter_credibility(self, validation) -> float:
        """Analyze credibility of voters based on voting patterns"""
        votes = validation.votes.all()
        
        if not votes.exists():
            return 0.0
        
        credibility_factors = []
        
        for vote in votes:
            vote_credibility = 1.0
            
            # Distance factor (closer voters are more credible)
            if vote.distance_from_report_km <= 1:
                vote_credibility *= 1.0  # Very close
            elif vote.distance_from_report_km <= 3:
                vote_credibility *= 0.9  # Close
            elif vote.distance_from_report_km <= 5:
                vote_credibility *= 0.8  # Moderate distance
            else:
                vote_credibility *= 0.6  # Far
            
            # Time factor (earlier votes within window are more credible)
            time_since_report = (vote.voted_at - validation.validation_start_time).total_seconds()
            validation_window = validation.validation_duration_hours * 3600
            if time_since_report / validation_window < 0.5:
                vote_credibility *= 1.1  # Early vote
            
            # Comment factor (votes with comments are more credible)
            if vote.comment and len(vote.comment) > 20:
                vote_credibility *= 1.15
            
            credibility_factors.append(min(vote_credibility, 1.2))
        
        # Average credibility
        avg_credibility = sum(credibility_factors) / len(credibility_factors)
        return round(min(avg_credibility, 1.0), 3)
    
    def _generate_community_based_recommendation(self, validation, community_trust, voter_credibility) -> Tuple[str, float]:
        """Generate ML recommendation based on community validation data"""
        
        # No votes case
        if validation.total_votes == 0:
            return 'NEEDS_REVIEW', 0.0
        
        # Calculate combined score
        upvote_ratio = validation.upvotes_count / validation.total_votes
        vote_count_factor = min(validation.total_votes / 10, 1.0)
        
        # Weighted scoring
        combined_score = (
            upvote_ratio * 0.4 +
            community_trust * 0.3 +
            voter_credibility * 0.2 +
            vote_count_factor * 0.1
        )
        
        # Decision thresholds
        if combined_score >= 0.75 and validation.total_votes >= 3:
            # Strong approval
            if upvote_ratio >= 0.8:
                return 'APPROVE', round(combined_score, 3)
            else:
                return 'NEEDS_REVIEW', round(combined_score, 3)
        
        elif combined_score >= 0.60 and validation.total_votes >= 5:
            # Moderate approval with good vote count
            if upvote_ratio >= 0.7:
                return 'APPROVE', round(combined_score, 3)
            else:
                return 'NEEDS_REVIEW', round(combined_score, 3)
        
        elif combined_score < 0.40:
            # Low score or high downvotes
            return 'NEEDS_REVIEW', round(1.0 - combined_score, 3)
        
        else:
            # Uncertain - needs manual review
            return 'NEEDS_REVIEW', round(0.5, 3)
    
    def _calculate_overall_scores(self, analysis) -> Dict:
        """Calculate overall confidence and verification scores"""
        scores = []
        weights = []
        
        # Text analysis score (25%)
        if 'text' in analysis['analysis_results']:
            text_score = analysis['analysis_results']['text'].get('overall_text_score', 0)
            scores.append(text_score)
            weights.append(0.25)
        
        # Location analysis score (20%)
        if 'location' in analysis['analysis_results']:
            loc_analysis = analysis['analysis_results']['location']
            location_score = (
                (1.0 if loc_analysis['coordinate_validity'] else 0.0) * 0.4 +
                loc_analysis['coastal_proximity'] * 0.3 +
                (0.8 if loc_analysis['risk_zone_assessment'] == 'high_risk' else 0.5) * 0.3
            )
            scores.append(location_score)
            weights.append(0.20)
        
        # Image analysis score (20%)
        if 'images' in analysis['analysis_results']:
            img_score = analysis['analysis_results']['images'].get('overall_image_score', 0)
            scores.append(img_score)
            weights.append(0.20)
        
        # Temporal analysis score (10%)
        if 'temporal' in analysis['analysis_results']:
            temp_analysis = analysis['analysis_results']['temporal']
            temporal_score = (
                (1 - temp_analysis['reporting_delay'] / 7) * 0.3 +
                (1.0 if temp_analysis['peak_hazard_time'] else 0.7) * 0.3 +
                temp_analysis['seasonal_relevance'] * 0.4
            )
            scores.append(temporal_score)
            weights.append(0.10)
        
        # Historical context score (10%)
        if 'historical' in analysis['analysis_results']:
            hist_analysis = analysis['analysis_results']['historical']
            historical_score = max(0, 1 - hist_analysis['duplicate_probability'])
            scores.append(historical_score)
            weights.append(0.10)
        
        # Community validation score (15%)
        if 'community' in analysis['analysis_results']:
            comm_analysis = analysis['analysis_results']['community']
            
            if comm_analysis.get('validation_exists') and comm_analysis.get('total_votes', 0) > 0:
                # Calculate community score based on multiple factors
                upvote_ratio = comm_analysis.get('upvote_percentage', 0) / 100
                community_trust = comm_analysis.get('community_trust_score', 0)
                voter_credibility = comm_analysis.get('voter_credibility', 0)
                vote_count_factor = min(comm_analysis.get('total_votes', 0) / 10, 1.0)
                
                # Weighted community score
                community_score = (
                    upvote_ratio * 0.4 +
                    community_trust * 0.3 +
                    voter_credibility * 0.2 +
                    vote_count_factor * 0.1
                )
                
                scores.append(community_score)
                weights.append(0.15)
            else:
                # No community validation - neutral score with reduced weight
                scores.append(0.5)
                weights.append(0.05)
        
        # Calculate weighted average
        if scores and weights:
            total_weight = sum(weights)
            analysis['overall_score'] = sum(s * w for s, w in zip(scores, weights)) / total_weight
            analysis['confidence'] = min(analysis['overall_score'] + 0.1, 1.0)
        
        return analysis
    
    def _generate_recommendations(self, analysis, report) -> Dict:
        """Generate actionable recommendations based on analysis"""
        recommendations = []
        
        overall_score = analysis['overall_score']
        confidence = analysis['confidence']
        
        # Community validation recommendations (highest priority)
        if 'community' in analysis['analysis_results']:
            comm_analysis = analysis['analysis_results']['community']
            
            if comm_analysis.get('validation_exists'):
                total_votes = comm_analysis.get('total_votes', 0)
                upvote_pct = comm_analysis.get('upvote_percentage', 0)
                ml_recommendation = comm_analysis.get('recommendation', 'NEEDS_REVIEW')
                rec_confidence = comm_analysis.get('recommendation_confidence', 0)
                
                # Generate community-based recommendations
                if ml_recommendation == 'APPROVE' and total_votes >= 3:
                    recommendations.append(
                        f"✅ COMMUNITY APPROVED: {upvote_pct:.0f}% upvotes ({comm_analysis['upvotes']}↑/{comm_analysis['downvotes']}↓) "
                        f"- Confidence: {rec_confidence:.1%}"
                    )
                    recommendations.append("👥 Strong community validation - recommend approval")
                
                elif total_votes >= 3 and upvote_pct < 40:
                    recommendations.append(
                        f"⚠️ COMMUNITY CONCERN: Only {upvote_pct:.0f}% upvotes ({comm_analysis['upvotes']}↑/{comm_analysis['downvotes']}↓)"
                    )
                    recommendations.append("🚨 High community rejection - investigate for fake report")
                
                elif 40 <= upvote_pct <= 70 and total_votes >= 3:
                    recommendations.append(
                        f"🤔 MIXED VALIDATION: {upvote_pct:.0f}% upvotes ({comm_analysis['upvotes']}↑/{comm_analysis['downvotes']}↓)"
                    )
                    recommendations.append("⚖️ Divided community opinion - manual review required")
                
                elif total_votes < 3:
                    recommendations.append(
                        f"⏳ LOW VOTE COUNT: Only {total_votes} vote(s) - needs more community validation"
                    )
                
                # Add insights from community analysis
                for insight in comm_analysis.get('insights', []):
                    recommendations.append(f"💡 {insight}")
            else:
                recommendations.append("📢 No community validation yet - encourage nearby users to vote")
        
        # High confidence recommendations
        if confidence >= 0.8 and overall_score >= 0.7:
            recommendations.extend([
                "✅ HIGH ML CONFIDENCE: Recommend immediate verification and approval",
                "🎯 Strong evidence supports hazard classification",
                "📍 Location data appears authentic and relevant"
            ])
        
        # Medium confidence recommendations  
        elif confidence >= 0.6 and overall_score >= 0.5:
            recommendations.extend([
                "⚠️ MEDIUM ML CONFIDENCE: Requires manual review before approval",
                "🔍 Consider requesting additional evidence",
                "📞 Contact reporter for clarification if needed"
            ])
        
        # Low confidence recommendations
        else:
            recommendations.extend([
                "❌ LOW ML CONFIDENCE: High scrutiny required before approval",
                "🚨 Multiple verification factors indicate potential issues",
                "🔄 Consider marking as 'needs more information'"
            ])
        
        # Specific recommendations based on analysis results
        if 'images' in analysis['analysis_results']:
            img_analysis = analysis['analysis_results']['images']
            if img_analysis.get('status') != 'no_images':
                if img_analysis.get('geotagged_count', 0) == 0:
                    recommendations.append("📷 No geotagged images - request location verification")
                elif img_analysis.get('geotagged_percentage', 0) < 0.5:
                    recommendations.append("📍 Only some images geotagged - partial location verification")
        
        if 'historical' in analysis['analysis_results']:
            hist_analysis = analysis['analysis_results']['historical']
            if hist_analysis['duplicate_probability'] > 0.6:
                recommendations.append("🔄 HIGH DUPLICATE RISK - Check for existing similar reports")
            elif hist_analysis['similar_reports_nearby'] > 3:
                recommendations.append("📊 Multiple similar reports in area - possible escalating situation")
        
        analysis['recommendations'] = recommendations
        return analysis
    
    def _determine_automated_actions(self, analysis, report) -> Dict:
        """Determine what automated actions should be taken"""
        actions = []
        
        overall_score = analysis['overall_score']
        confidence = analysis['confidence']
        
        # Community validation actions (highest priority)
        if 'community' in analysis['analysis_results']:
            comm_analysis = analysis['analysis_results']['community']
            
            if comm_analysis.get('validation_exists') and comm_analysis.get('total_votes', 0) >= 3:
                ml_recommendation = comm_analysis.get('recommendation', 'NEEDS_REVIEW')
                upvote_pct = comm_analysis.get('upvote_percentage', 0)
                
                # Strong community approval
                if ml_recommendation == 'APPROVE' and upvote_pct >= 80:
                    actions.append({
                        'action': 'community_auto_approve',
                        'reason': f'Strong community approval ({upvote_pct:.0f}% upvotes)',
                        'priority': 'high',
                        'community_votes': f"{comm_analysis['upvotes']}↑/{comm_analysis['downvotes']}↓"
                    })
                
                # Strong community rejection
                elif upvote_pct < 30:
                    actions.append({
                        'action': 'flag_for_review',
                        'reason': f'Community rejection detected ({upvote_pct:.0f}% upvotes)',
                        'priority': 'critical',
                        'community_votes': f"{comm_analysis['upvotes']}↑/{comm_analysis['downvotes']}↓"
                    })
        
        # Auto-approval for high-confidence reports
        if confidence >= 0.85 and overall_score >= 0.8:
            actions.append({
                'action': 'auto_approve',
                'reason': 'High confidence ML verification',
                'priority': 'high'
            })
        
        # Auto-flagging for potential duplicates
        if 'historical' in analysis['analysis_results']:
            duplicate_prob = analysis['analysis_results']['historical']['duplicate_probability']
            if duplicate_prob > 0.7:
                actions.append({
                    'action': 'flag_duplicate',
                    'reason': f'Duplicate probability: {duplicate_prob:.1%}',
                    'priority': 'medium'
                })
        
        # Priority escalation for critical hazards
        if analysis['analysis_results'].get('text', {}).get('urgency_score', 0) > 0.7:
            actions.append({
                'action': 'escalate_priority',
                'reason': 'High urgency indicators detected',
                'priority': 'critical'
            })
        
        # Location verification requests
        if not analysis['analysis_results'].get('location', {}).get('coordinate_validity', False):
            actions.append({
                'action': 'request_location',
                'reason': 'Invalid or missing coordinates',
                'priority': 'low'
            })
        
        analysis['automated_actions'] = actions
        return analysis
    
    # Helper methods
    def _calculate_distance(self, lat1, lng1, lat2, lng2) -> float:
        """Calculate distance between two points in kilometers"""
        R = 6371  # Earth radius in km
        
        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        delta_lat = math.radians(lat2 - lat1)
        delta_lng = math.radians(lng2 - lng1)
        
        a = (math.sin(delta_lat / 2) ** 2 +
             math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lng / 2) ** 2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        
        return R * c
    
    def _calculate_coastal_distance(self, lat, lng) -> float:
        """Mock coastal distance calculation - replace with real coastal database"""
        # Simplified: assume anything between certain lat/lng is coastal
        coastal_regions = [
            # Indian coastal approximate bounds
            (8.0, 77.0, 37.0, 97.0),  # Indian mainland coast
            # Add more coastal region bounds
        ]
        
        min_distance = float('inf')
        for region in coastal_regions:
            min_lat, min_lng, max_lat, max_lng = region
            # Distance to nearest edge of coastal region
            distance = min(
                abs(lat - min_lat), abs(lat - max_lat),
                abs(lng - min_lng), abs(lng - max_lng)
            ) * 111  # Rough km per degree
            min_distance = min(min_distance, distance)
        
        return max(0, min_distance)
    
    def _assess_risk_zone(self, lat, lng, hazard_type) -> str:
        """Assess if location is in high-risk zone for specific hazard type"""
        # Mock implementation - replace with real risk zone database
        risk_zones = {
            'oil_spill': [(18.0, 72.0, 20.0, 74.0)],  # Mumbai coast example
            'illegal_fishing': [(8.0, 77.0, 10.0, 79.0)],  # Kerala coast example
        }
        
        if hazard_type in risk_zones:
            for zone in risk_zones[hazard_type]:
                min_lat, min_lng, max_lat, max_lng = zone
                if min_lat <= lat <= max_lat and min_lng <= lng <= max_lng:
                    return 'high_risk'
        
        return 'normal_risk'
    
    def _calculate_incident_density(self, lat, lng, hazard_type) -> float:
        """Calculate historical incident density in area"""
        # Mock implementation
        return random.uniform(0.1, 0.8) if ML_AVAILABLE else 0.3
    
    def _calculate_accessibility(self, lat, lng) -> float:
        """Calculate how accessible the location is for verification"""
        # Mock implementation - in reality would use road network data
        return random.uniform(0.2, 1.0) if ML_AVAILABLE else 0.6
    
    def _validate_camera_model(self, make, model) -> float:
        """Validate if camera make/model combination is legitimate"""
        # Common camera manufacturers and their models
        valid_combinations = {
            'Apple': ['iPhone'],
            'Samsung': ['Galaxy', 'SM-'],
            'Google': ['Pixel'],
            'OnePlus': ['OnePlus'],
            'Xiaomi': ['Mi', 'Redmi'],
            'Canon': ['EOS', 'PowerShot'],
            'Nikon': ['D', 'COOLPIX'],
            'Sony': ['Alpha', 'DSC-']
        }
        
        for manufacturer, models in valid_combinations.items():
            if manufacturer.lower() in make.lower():
                for model_pattern in models:
                    if model_pattern.lower() in model.lower():
                        return 0.9  # High authenticity
        
        return 0.3  # Lower authenticity for unknown combinations
    
    def _analyze_visual_content(self, image, hazard_type) -> float:
        """Mock visual content analysis - replace with computer vision"""
        # In real implementation, would use CNN models to analyze image content
        return random.uniform(0.4, 0.9) if ML_AVAILABLE else 0.6
    
    def _mock_color_analysis(self, hazard_type) -> Dict:
        """Mock color analysis for demonstration"""
        color_profiles = {
            'oil_spill': {'dominant_colors': ['black', 'brown'], 'confidence': 0.8},
            'algae_bloom': {'dominant_colors': ['green', 'red'], 'confidence': 0.7},
            'plastic_debris': {'dominant_colors': ['white', 'mixed'], 'confidence': 0.6}
        }
        return color_profiles.get(hazard_type, {'dominant_colors': ['unknown'], 'confidence': 0.5})
    
    def _mock_object_detection(self, hazard_type) -> Dict:
        """Mock object detection for demonstration"""
        objects = {
            'oil_spill': ['oil_slick', 'contaminated_water', 'affected_wildlife'],
            'plastic_debris': ['plastic_bottles', 'bags', 'containers'],
            'marine_life_distress': ['dead_fish', 'distressed_animals']
        }
        detected = objects.get(hazard_type, ['environmental_hazard'])
        return {
            'detected_objects': detected[:2],  # Simulate 1-2 detected objects
            'confidence_scores': [random.uniform(0.6, 0.9) for _ in detected[:2]]
        }


class MLVerificationEngine:
    """Engine for ML-based verification decisions"""
    
    def __init__(self):
        self.analyzer = MLHazardAnalyzer()
    
    def batch_analyze_reports(self, report_queryset) -> Dict:
        """Analyze multiple reports and provide batch recommendations"""
        batch_results = {
            'total_analyzed': 0,
            'auto_approve_candidates': [],
            'needs_review': [],
            'likely_duplicates': [],
            'high_priority': [],
            'analysis_summary': {}
        }
        
        for report in report_queryset:
            analysis = self.analyzer.analyze_report(report)
            batch_results['total_analyzed'] += 1
            
            # Categorize based on analysis results
            if analysis['confidence'] >= 0.8 and analysis['overall_score'] >= 0.7:
                batch_results['auto_approve_candidates'].append({
                    'report_id': report.id,
                    'score': analysis['overall_score'],
                    'confidence': analysis['confidence']
                })
            elif analysis['confidence'] < 0.5:
                batch_results['needs_review'].append({
                    'report_id': report.id,
                    'score': analysis['overall_score'],
                    'issues': self._extract_issues(analysis)
                })
            
            # Check for duplicates
            if 'historical' in analysis['analysis_results']:
                duplicate_prob = analysis['analysis_results']['historical']['duplicate_probability']
                if duplicate_prob > 0.6:
                    batch_results['likely_duplicates'].append({
                        'report_id': report.id,
                        'duplicate_probability': duplicate_prob
                    })
            
            # High priority items
            if analysis['analysis_results'].get('text', {}).get('urgency_score', 0) > 0.7:
                batch_results['high_priority'].append({
                    'report_id': report.id,
                    'urgency_score': analysis['analysis_results']['text']['urgency_score']
                })
        
        # Generate summary
        batch_results['analysis_summary'] = {
            'approval_rate': len(batch_results['auto_approve_candidates']) / max(batch_results['total_analyzed'], 1),
            'review_rate': len(batch_results['needs_review']) / max(batch_results['total_analyzed'], 1),
            'duplicate_rate': len(batch_results['likely_duplicates']) / max(batch_results['total_analyzed'], 1)
        }
        
        return batch_results
    
    def _extract_issues(self, analysis) -> List[str]:
        """Extract main issues from analysis"""
        issues = []
        
        if analysis['analysis_results'].get('location', {}).get('coordinate_validity') is False:
            issues.append('Invalid coordinates')
        
        if analysis['analysis_results'].get('images', {}).get('geotagged_count', 0) == 0:
            issues.append('No geotagged images')
        
        if analysis['confidence'] < 0.5:
            issues.append('Low confidence score')
        
        return issues


# Global analyzer instance
ml_analyzer = MLHazardAnalyzer()
ml_engine = MLVerificationEngine()
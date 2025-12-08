from rest_framework import serializers
from .models import Sensor, SensorReading


class SensorSerializer(serializers.ModelSerializer):
    """Serializer for Sensor model"""
    coordinates = serializers.ReadOnlyField()
    
    class Meta:
        model = Sensor
        fields = [
            'id', 'name', 'sensor_type', 'location', 'latitude', 'longitude',
            'coordinates', 'status', 'last_reading', 'battery_level', 
            'signal_strength', 'installation_date', 'last_maintenance', 'is_active'
        ]
        read_only_fields = ['installation_date', 'last_reading']


class SensorReadingSerializer(serializers.ModelSerializer):
    """Serializer for SensorReading model"""
    sensor_name = serializers.CharField(source='sensor.name', read_only=True)
    sensor_type = serializers.CharField(source='sensor.sensor_type', read_only=True)
    
    class Meta:
        model = SensorReading
        fields = [
            'id', 'sensor', 'sensor_name', 'sensor_type', 'timestamp',
            # Water Quality Parameters
            'temperature', 'ph', 'dissolved_oxygen', 'turbidity', 'salinity',
            # Pollution Parameters
            'oil_concentration', 'plastic_debris_count', 'chemical_pollutants',
            # Marine Life Parameters
            'marine_life_count', 'species_detected',
            # Weather Parameters
            'wind_speed', 'wind_direction', 'wave_height', 'atmospheric_pressure'
        ]
        read_only_fields = ['timestamp']


class SensorDetailSerializer(SensorSerializer):
    """Detailed serializer for Sensor with recent readings"""
    recent_readings = SensorReadingSerializer(source='readings', many=True, read_only=True)
    
    class Meta(SensorSerializer.Meta):
        fields = SensorSerializer.Meta.fields + ['recent_readings']
    
    def to_representation(self, instance):
        data = super().to_representation(instance)
        # Only include last 10 readings to avoid too much data
        if 'recent_readings' in data:
            data['recent_readings'] = data['recent_readings'][:10]
        return data


class SensorCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating new sensors"""
    
    class Meta:
        model = Sensor
        fields = [
            'id', 'name', 'sensor_type', 'location', 'latitude', 'longitude',
            'battery_level', 'signal_strength'
        ]


class SensorReadingCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating sensor readings"""
    
    class Meta:
        model = SensorReading
        fields = [
            'sensor', 'temperature', 'ph', 'dissolved_oxygen', 'turbidity', 
            'salinity', 'oil_concentration', 'plastic_debris_count', 
            'chemical_pollutants', 'marine_life_count', 'species_detected',
            'wind_speed', 'wind_direction', 'wave_height', 'atmospheric_pressure'
        ]
    
    def create(self, validated_data):
        reading = super().create(validated_data)
        # Update sensor's last_reading timestamp
        reading.sensor.last_reading = reading.timestamp
        reading.sensor.save(update_fields=['last_reading'])
        return reading
from rest_framework import serializers
from .models import User


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model"""
    full_name = serializers.ReadOnlyField()
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name', 'full_name',
            'user_type', 'location', 'phone_number', 'status', 'verified',
            'reports_submitted', 'join_date', 'last_active', 'bio', 'profile_picture',
            'aadhar_number', 'aadhar_photo'
        ]
        read_only_fields = ['id', 'reports_submitted', 'join_date', 'last_active']


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Serializer for user registration"""
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True)
    
    class Meta:
        model = User
        fields = [
            'username', 'email', 'first_name', 'last_name', 'password', 
            'password_confirm', 'user_type', 'location', 'phone_number',
            'aadhar_number', 'aadhar_photo'
        ]
    
    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError("Passwords don't match")
        return attrs
    
    def create(self, validated_data):
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        user = User.objects.create_user(**validated_data)
        user.set_password(password)
        user.save()
        return user


class UserProfileSerializer(serializers.ModelSerializer):
    """Serializer for user profile updates"""
    
    class Meta:
        model = User
        fields = [
            'first_name', 'last_name', 'email', 'user_type', 'location', 
            'phone_number', 'bio', 'profile_picture'
        ]


class PublicUserSerializer(serializers.ModelSerializer):
    """Public serializer for user information (limited fields)"""
    full_name = serializers.ReadOnlyField()
    
    class Meta:
        model = User
        fields = ['id', 'username', 'full_name', 'user_type', 'verified']
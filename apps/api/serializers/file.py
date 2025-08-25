from rest_framework import serializers
from apps.files.models import File


class FileUploadSerializer(serializers.ModelSerializer):
    class Meta:
        model = File
        fields = ['id', 'original_name', 'file_type', 'file_size', 'uploaded_at', 'file']
        read_only_fields = ['id', 'file_type', 'file_size', 'uploaded_by', 'uploaded_at']

    def create(self, validated_data):
        validated_data['uploaded_by'] = self.context['request'].user

        if 'original_name' not in validated_data and 'file' in validated_data:
            validated_data['original_name'] = validated_data['file'].name

        return File.objects.create(**validated_data)
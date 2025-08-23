import os
import uuid
from django.db import models
from django.conf import settings


def upload_to_path(instance, filename):
    """
    Generate unique file path for uploads.

    This ensures files don't overwrite each other and creates
    a organized directory structure.
    """
    # Get file extension
    ext = filename.split('.')[-1]
    # Generate unique filename
    unique_filename = f"{uuid.uuid4()}.{ext}"
    # Return path: uploads/year/month/day/filename
    from datetime import datetime
    now = datetime.now()
    return f"uploads/{now.year}/{now.month:02d}/{now.day:02d}/{unique_filename}"


class File(models.Model):
    """
    Centralized file management model.

    This model handles all file uploads in the system - both presentation
    files for lectures and homework submission files.
    """

    # File information
    original_name = models.CharField(max_length=255)
    stored_name = models.CharField(max_length=255, unique=True)
    file_type = models.CharField(max_length=50, blank=True)
    file_size = models.IntegerField(help_text="File size in bytes")
    mime_type = models.CharField(max_length=100, blank=True)

    # File storage
    file = models.FileField(upload_to=upload_to_path)

    # Metadata
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='uploaded_files'
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'files'

    def __str__(self):
        return self.original_name

    def save(self, *args, **kwargs):
        """Override save to populate file metadata."""
        if self.file:
            # Set stored_name to the actual file name
            self.stored_name = os.path.basename(self.file.name)
            # Set file size
            self.file_size = self.file.size
            # Extract file type from extension
            if '.' in self.original_name:
                self.file_type = self.original_name.split('.')[-1].lower()

        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        """Delete file from storage when model is deleted."""
        if self.file:
            self.file.delete(save=False)
        super().delete(*args, **kwargs)
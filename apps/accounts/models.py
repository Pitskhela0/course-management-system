from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    Custom User model that extends Django's AbstractUser.

    This model adds role-based functionality to distinguish between
    Teachers and Students in our course management system.
    """

    class Role(models.TextChoices):
        TEACHER = 'Teacher', 'Teacher'
        STUDENT = 'Student', 'Student'

    # Override email to make it required and unique
    email = models.EmailField(unique=True)

    # Add required fields from our database schema
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        help_text="User's role in the system"
    )

    # Timestamps (created_at is automatically added by Django as date_joined)
    updated_at = models.DateTimeField(auto_now=True)

    # Make email the login field instead of username
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'first_name', 'last_name', 'role']

    class Meta:
        db_table = 'users'  # Match our SQL schema table name
        indexes = [
            models.Index(fields=['role'], name='idx_users_role'),
        ]

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.role})"

    @property
    def full_name(self):
        """Return full name of the user."""
        return f"{self.first_name} {self.last_name}"

    def is_teacher(self):
        """Check if user is a teacher."""
        return self.role == self.Role.TEACHER

    def is_student(self):
        """Check if user is a student."""
        return self.role == self.Role.STUDENT
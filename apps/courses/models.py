from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError


class Course(models.Model):
    """
    Course model representing a course in the system.

    Each course has an owner (teacher) and can have multiple teachers
    and students associated with it.
    """

    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='owned_courses',
        help_text="The teacher who created this course"
    )

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)  # Soft delete

    # Many-to-many relationships with through_fields specified
    teachers = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        through='CourseTeacher',
        through_fields=('course', 'teacher'),  # Fix: Specify which fields to use
        related_name='teaching_courses',
        blank=True
    )
    students = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        through='Enrollment',
        through_fields=('course', 'student'),  # Fix: Specify which fields to use
        related_name='enrolled_courses',
        blank=True
    )

    class Meta:
        db_table = 'courses'
        indexes = [
            models.Index(fields=['owner'], name='idx_courses_owner_id'),
        ]

    def __str__(self):
        return self.name

    def clean(self):
        """Validate that owner is a teacher."""
        if self.owner and not self.owner.is_teacher():
            raise ValidationError("Course owner must be a teacher.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

class CourseTeacher(models.Model):
    """
    Junction table for Course-Teacher many-to-many relationship.

    This allows tracking additional information about the teacher's
    role in the course, such as management permissions.
    """

    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    can_manage_teachers = models.BooleanField(
        default=False,
        help_text="Can this teacher add/remove other teachers?"
    )
    added_at = models.DateTimeField(auto_now_add=True)
    added_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='added_teachers'
    )

    class Meta:
        db_table = 'course_teacher'
        unique_together = ('teacher', 'course')

    def __str__(self):
        return f"{self.teacher.full_name} teaches {self.course.name}"

    def clean(self):
        """Validate that user is actually a teacher."""
        if self.teacher and not self.teacher.is_teacher():
            raise ValidationError("User must be a teacher.")


class Enrollment(models.Model):
    """
    Junction table for Course-Student many-to-many relationship.

    Tracks when students enroll in courses and who enrolled them.
    """

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    enrolled_at = models.DateTimeField(auto_now_add=True)
    enrolled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='enrolled_students'
    )

    class Meta:
        db_table = 'enrollment'
        unique_together = ('student', 'course')

    def __str__(self):
        return f"{self.student.full_name} enrolled in {self.course.name}"

    def clean(self):
        """Validate that user is actually a student."""
        if self.student and not self.student.is_student():
            raise ValidationError("User must be a student.")


class Lecture(models.Model):
    """
    Lecture model representing individual lectures within a course.

    Each lecture belongs to a course and can have an associated
    presentation file and homework assignments.
    """

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='lectures'
    )
    topic = models.CharField(max_length=255)
    presentation_file = models.ForeignKey(
        'files.File',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='lectures'
    )
    sequence_number = models.IntegerField(
        help_text="Order of lecture in the course"
    )

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'lectures'
        unique_together = ('course', 'sequence_number')
        indexes = [
            models.Index(fields=['course'], name='idx_lectures_course_id'),
        ]
        ordering = ['sequence_number']

    def __str__(self):
        return f"{self.course.name} - {self.topic}"


class Homework(models.Model):
    """
    Homework assignment model.

    Each homework belongs to a lecture and contains assignment details
    including title, description, and due date.
    """

    lecture = models.ForeignKey(
        Lecture,
        on_delete=models.CASCADE,
        related_name='homework_assignments'
    )
    title = models.CharField(max_length=255)
    description = models.TextField()
    due_date = models.DateTimeField()

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'homework'
        indexes = [
            models.Index(fields=['lecture'], name='idx_homework_lecture_id'),
        ]

    def __str__(self):
        return f"{self.lecture.topic} - {self.title}"
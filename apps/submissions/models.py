from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator


class HomeworkSubmission(models.Model):
    """
    Model for homework submissions by students.

    Supports versioning - students can resubmit and only the latest
    submission is considered active.
    """

    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        SUBMITTED = 'submitted', 'Submitted'
        GRADED = 'graded', 'Graded'

    homework = models.ForeignKey(
        'courses.Homework',
        on_delete=models.CASCADE,
        related_name='submissions'
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='homework_submissions'
    )

    # Submission content
    submission_text = models.TextField(blank=True)
    submission_file = models.ForeignKey(
        'files.File',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='homework_submissions'
    )

    # Submission metadata
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SUBMITTED
    )
    is_latest = models.BooleanField(
        default=True,
        help_text="Is this the latest submission for this homework?"
    )

    # Timestamps
    submitted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'homework_submissions'
        indexes = [
            models.Index(fields=['homework'], name='idx_hw_sub_homework'),      # Shortened
            models.Index(fields=['student'], name='idx_hw_sub_student'),        # Shortened
            models.Index(fields=['status'], name='idx_hw_sub_status'),          # Shortened
            models.Index(fields=['is_latest'], name='idx_hw_sub_latest'),       # Shortened
        ]
        # Ensure only one latest submission per homework/student combination
        constraints = [
            models.UniqueConstraint(
                fields=['homework', 'student'],
                condition=models.Q(is_latest=True),
                name='unique_latest_submission'
            )
        ]

    def __str__(self):
        return f"{self.student.full_name} - {self.homework.title}"

    def clean(self):
        """Validate that student is enrolled in the course."""
        if self.student and not self.student.is_student():
            raise ValidationError("Only students can submit homework.")

        # Check if student is enrolled in the course
        if (self.homework and self.student and
                not self.homework.lecture.course.students.filter(id=self.student.id).exists()):
            raise ValidationError("Student must be enrolled in the course.")

    def save(self, *args, **kwargs):
        """Handle submission versioning logic."""
        if self.is_latest:
            # Set all other submissions for this homework/student to not latest
            HomeworkSubmission.objects.filter(
                homework=self.homework,
                student=self.student
            ).exclude(id=self.id).update(is_latest=False)

        self.full_clean()
        super().save(*args, **kwargs)

class Grade(models.Model):
    """
    Grade model for homework submissions.

    Each submission can have at most one grade, assigned by a teacher.
    """

    submission = models.OneToOneField(
        HomeworkSubmission,
        on_delete=models.CASCADE,
        related_name='grade'
    )
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='assigned_grades'
    )
    grade = models.IntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Grade out of 100"
    )

    # Timestamps
    graded_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'grades'
        indexes = [
            models.Index(fields=['submission'], name='idx_grades_submission_id'),
        ]

    def __str__(self):
        return f"{self.submission.student.full_name} - {self.grade}/100"

    def clean(self):
        """Validate that teacher is assigned to the course."""
        if self.teacher and not self.teacher.is_teacher():
            raise ValidationError("Only teachers can assign grades.")

        # Check if teacher teaches the course
        course = self.submission.homework.lecture.course
        if not course.teachers.filter(id=self.teacher.id).exists():
            raise ValidationError("Teacher must be assigned to the course to grade.")

    def save(self, *args, **kwargs):
        """Update submission status when graded."""
        self.full_clean()
        super().save(*args, **kwargs)

        # Update submission status to graded
        self.submission.status = HomeworkSubmission.Status.GRADED
        self.submission.save(update_fields=['status'])


class GradeComment(models.Model):
    """
    Comments on grades - allows multiple comments per grade.

    Both teachers and students can add comments to facilitate
    communication about the grade.
    """

    grade = models.ForeignKey(
        Grade,
        on_delete=models.CASCADE,
        related_name='comments'
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='grade_comments'
    )
    comment = models.TextField()

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'grade_comments'
        indexes = [
            models.Index(fields=['grade'], name='idx_grade_comments_grade_id'),
        ]
        ordering = ['created_at']

    def __str__(self):
        return f"Comment by {self.author.full_name} on {self.grade}"
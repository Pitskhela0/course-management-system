from django.test import TestCase
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import timedelta

from apps.courses.models import Course, Lecture, Homework, Enrollment, CourseTeacher
from apps.submissions.models import HomeworkSubmission, Grade
from apps.api.serializers import UserRegistrationSerializer

User = get_user_model()


class UserModelTest(TestCase):
    """Test core User model functionality"""

    def test_create_teacher(self):
        """Test teacher creation and role methods"""
        teacher = User.objects.create_user(
            email='teacher@test.com',
            username='teacher',
            first_name='John',
            last_name='Doe',
            role='Teacher',
            password='testpass123'
        )

        self.assertTrue(teacher.is_teacher())
        self.assertFalse(teacher.is_student())
        self.assertEqual(teacher.full_name, 'John Doe')

    def test_create_student(self):
        """Test student creation and role methods"""
        student = User.objects.create_user(
            email='student@test.com',
            username='student',
            first_name='Jane',
            last_name='Smith',
            role='Student',
            password='testpass123'
        )

        self.assertTrue(student.is_student())
        self.assertFalse(student.is_teacher())


class CourseModelTest(TestCase):
    """Test Course model business logic"""

    def setUp(self):
        self.teacher = User.objects.create_user(
            email='teacher@test.com',
            username='teacher',
            first_name='John',
            last_name='Teacher',
            role='Teacher',
            password='testpass123'
        )

    def test_course_creation(self):
        """Test basic course creation"""
        course = Course.objects.create(
            name='Python Programming',
            description='Learn Python',
            owner=self.teacher
        )

        self.assertEqual(course.name, 'Python Programming')
        self.assertEqual(course.owner, self.teacher)
        self.assertIsNotNone(course.created_at)


class HomeworkSubmissionTest(TestCase):
    """Test homework submission logic"""

    def setUp(self):
        self.teacher = User.objects.create_user(
            email='teacher@test.com', username='teacher',
            first_name='Teacher', last_name='User', role='Teacher', password='pass123'
        )
        self.student = User.objects.create_user(
            email='student@test.com', username='student',
            first_name='Student', last_name='User', role='Student', password='pass123'
        )

        self.course = Course.objects.create(
            name='Test Course', description='Test', owner=self.teacher
        )
        self.lecture = Lecture.objects.create(
            course=self.course, topic='Test Lecture', sequence_number=1
        )
        self.homework = Homework.objects.create(
            lecture=self.lecture, title='Test HW',
            description='Test', due_date=timezone.now() + timedelta(days=7)
        )

        Enrollment.objects.create(student=self.student, course=self.course, enrolled_by=self.teacher)

    def test_submission_versioning(self):
        """Test that new submissions mark old ones as not latest"""
        sub1 = HomeworkSubmission.objects.create(
            homework=self.homework, student=self.student,
            submission_text='First', is_latest=True
        )

        sub2 = HomeworkSubmission.objects.create(
            homework=self.homework, student=self.student,
            submission_text='Second', is_latest=True
        )

        sub1.refresh_from_db()
        self.assertFalse(sub1.is_latest)
        self.assertTrue(sub2.is_latest)


class GradeModelTest(TestCase):
    """Test grading functionality"""

    def setUp(self):
        self.teacher = User.objects.create_user(
            email='teacher@test.com', username='teacher',
            first_name='T', last_name='User', role='Teacher', password='pass'
        )
        self.student = User.objects.create_user(
            email='student@test.com', username='student',
            first_name='S', last_name='User', role='Student', password='pass'
        )

        self.course = Course.objects.create(name='Course', description='Test', owner=self.teacher)

        CourseTeacher.objects.create(
            course=self.course,
            teacher=self.teacher,
            added_by=self.teacher
        )

        lecture = Lecture.objects.create(course=self.course, topic='Topic', sequence_number=1)
        homework = Homework.objects.create(
            lecture=lecture, title='HW', description='Test',
            due_date=timezone.now() + timedelta(days=7)
        )
        Enrollment.objects.create(student=self.student, course=self.course, enrolled_by=self.teacher)

        self.submission = HomeworkSubmission.objects.create(
            homework=homework, student=self.student, submission_text='Answer'
        )

    def test_grade_validation(self):
        """Test grade range validation"""
        grade = Grade(submission=self.submission, teacher=self.teacher, grade=85)
        grade.full_clean()  # Should not raise

        with self.assertRaises(ValidationError):
            Grade(submission=self.submission, teacher=self.teacher, grade=-10).full_clean()

        with self.assertRaises(ValidationError):
            Grade(submission=self.submission, teacher=self.teacher, grade=150).full_clean()

    def test_grade_updates_submission_status(self):
        """Test that grading updates submission status"""
        self.assertEqual(self.submission.status, HomeworkSubmission.Status.SUBMITTED)

        Grade.objects.create(submission=self.submission, teacher=self.teacher, grade=90)

        self.submission.refresh_from_db()
        self.assertEqual(self.submission.status, HomeworkSubmission.Status.GRADED)

    def test_unassigned_teacher_cannot_grade(self):
        """Test that teachers not assigned to course cannot grade"""
        other_teacher = User.objects.create_user(
            email='other@test.com', username='other',
            first_name='Other', last_name='Teacher', role='Teacher', password='pass'
        )

        grade = Grade(submission=self.submission, teacher=other_teacher, grade=85)
        with self.assertRaises(ValidationError):
            grade.full_clean()


class UserSerializerTest(TestCase):
    """Test user-related serializers"""

    def test_registration_serializer_valid(self):
        """Test user registration with valid data"""
        data = {
            'email': 'new@test.com',
            'password': 'strongpass123',
            'password_confirm': 'strongpass123',
            'username': 'newuser',
            'first_name': 'Test',
            'last_name': 'User',
            'role': 'Student'
        }

        serializer = UserRegistrationSerializer(data=data)
        self.assertTrue(serializer.is_valid())

        user = serializer.save()
        self.assertEqual(user.email, 'new@test.com')
        self.assertTrue(user.check_password('strongpass123'))

    def test_registration_password_mismatch(self):
        """Test registration fails with mismatched passwords"""
        data = {
            'email': 'test@test.com',
            'password': 'pass1',
            'password_confirm': 'pass2',
            'username': 'user',
            'first_name': 'Test',
            'last_name': 'User',
            'role': 'Student'
        }

        serializer = UserRegistrationSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('password', serializer.errors)

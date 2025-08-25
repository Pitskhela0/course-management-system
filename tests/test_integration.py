from rest_framework.test import APITestCase
from rest_framework import status
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta

from apps.courses.models import Course, Lecture, Homework, Enrollment, CourseTeacher

User = get_user_model()


class AuthenticationFlowTest(APITestCase):
    """Test complete authentication workflow"""

    def test_registration_and_login_flow(self):
        """Test user registration followed by login"""
        register_data = {
            'email': 'test@example.com',
            'password': 'testpass123',
            'password_confirm': 'testpass123',
            'username': 'testuser',
            'first_name': 'Test',
            'last_name': 'User',
            'role': 'Teacher'
        }

        response = self.client.post('/api/v1/auth/register/', register_data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('access', response.data)

        login_data = {
            'email': 'test@example.com',
            'password': 'testpass123'
        }

        response = self.client.post('/api/v1/auth/login/', login_data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertEqual(response.data['user']['role'], 'Teacher')


class CourseManagementFlowTest(APITestCase):
    """Test complete course management workflow"""

    def setUp(self):
        self.teacher = User.objects.create_user(
            email='teacher@test.com', username='teacher',
            first_name='John', last_name='Teacher',
            role='Teacher', password='testpass123'
        )
        self.student = User.objects.create_user(
            email='student@test.com', username='student',
            first_name='Jane', last_name='Student',
            role='Student', password='testpass123'
        )

    def test_complete_course_workflow(self):
        """Test: Create course → Enroll student → Create lecture → Create homework"""
        self.client.force_authenticate(user=self.teacher)

        course_data = {
            'name': 'Integration Test Course',
            'description': 'Testing complete workflow'
        }
        response = self.client.post('/api/v1/courses/create/', course_data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        course_id = response.data['id']

        enroll_data = {'student_email': 'student@test.com'}
        response = self.client.post(f'/api/v1/courses/{course_id}/students/add/', enroll_data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        lecture_data = {
            'topic': 'Test Lecture',
            'sequence_number': 1
        }
        response = self.client.post(f'/api/v1/courses/{course_id}/lectures/create/', lecture_data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        lecture_id = response.data['id']

        due_date = (timezone.now() + timedelta(days=7)).isoformat()
        homework_data = {
            'title': 'Test Assignment',
            'description': 'Complete this test',
            'due_date': due_date
        }
        response = self.client.post(
            f'/api/v1/courses/{course_id}/lectures/{lecture_id}/homework/create/',
            homework_data
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)


class SubmissionGradingFlowTest(APITestCase):
    """Test homework submission and grading workflow"""

    def setUp(self):
        self.teacher = User.objects.create_user(
            email='teacher@test.com', username='teacher',
            first_name='Teacher', last_name='User',
            role='Teacher', password='pass123'
        )
        self.student = User.objects.create_user(
            email='student@test.com', username='student',
            first_name='Student', last_name='User',
            role='Student', password='pass123'
        )

        self.course = Course.objects.create(
            name='Test Course', description='Test', owner=self.teacher
        )


        CourseTeacher.objects.get_or_create(
            course=self.course,
            teacher=self.teacher,
            defaults={'added_by': self.teacher}
        )

        self.lecture = Lecture.objects.create(
            course=self.course, topic='Test Lecture', sequence_number=1
        )
        self.homework = Homework.objects.create(
            lecture=self.lecture, title='Test HW',
            description='Test assignment',
            due_date=timezone.now() + timedelta(days=7)
        )

        Enrollment.objects.create(
            student=self.student, course=self.course, enrolled_by=self.teacher
        )

    def test_submission_to_grading_workflow(self):
        """Test: Student submits → Teacher grades → Student views grade"""

        self.client.force_authenticate(user=self.student)
        submission_data = {
            'submission_text': 'This is my homework solution'
        }
        response = self.client.post(
            f'/api/v1/courses/{self.course.id}/lectures/{self.lecture.id}/homework/{self.homework.id}/submit/',
            submission_data
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        submission_id = response.data['id']

        self.client.force_authenticate(user=self.teacher)
        grade_data = {'grade': 85}
        response = self.client.post(f'/api/v1/submissions/{submission_id}/grade/', grade_data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['grade'], 85)

        # 3. Student views their grade
        self.client.force_authenticate(user=self.student)
        response = self.client.get(f'/api/v1/submissions/{submission_id}/grade/view/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['grade'], 85)


class PermissionIntegrationTest(APITestCase):
    """Test permission system across different scenarios"""

    def setUp(self):
        self.teacher = User.objects.create_user(
            email='teacher@test.com', username='teacher',
            role='Teacher', password='pass123'
        )
        self.student = User.objects.create_user(
            email='student@test.com', username='student',
            role='Student', password='pass123'
        )
        self.course = Course.objects.create(
            name='Test Course', owner=self.teacher
        )

    def test_role_based_permissions(self):
        """Test that roles properly restrict access"""

        self.client.force_authenticate(user=self.student)
        response = self.client.post('/api/v1/courses/create/', {
            'name': 'Unauthorized Course'
        })
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.teacher)
        response = self.client.post('/api/v1/courses/create/', {
            'name': 'Authorized Course',
            'description': 'This should work'
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        self.client.force_authenticate(user=self.student)
        response = self.client.post(f'/api/v1/courses/{self.course.id}/students/add/', {
            'student_email': 'other@test.com'
        })
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class EndToEndTest(APITestCase):
    """end-to-end test """

    def test_basic_course_submission_flow(self):
        """Test basic flow: register users → create course → submit → grade"""

        self.teacher = User.objects.create_user(
            email='e2e_teacher@test.com',
            username='e2e_teacher',
            first_name='Test', last_name='Teacher',
            role='Teacher', password='testpass123'
        )
        self.student = User.objects.create_user(
            email='e2e_student@test.com',
            username='e2e_student',
            first_name='Test', last_name='Student',
            role='Student', password='testpass123'
        )

        self.client.force_authenticate(user=self.teacher)
        course_response = self.client.post('/api/v1/courses/create/', {
            'name': 'E2E Test Course',
            'description': 'Simple end to end test'
        })
        self.assertEqual(course_response.status_code, status.HTTP_201_CREATED)
        course_id = course_response.data['id']

        enroll_response = self.client.post(f'/api/v1/courses/{course_id}/students/add/', {
            'student_email': 'e2e_student@test.com'
        })
        self.assertEqual(enroll_response.status_code, status.HTTP_201_CREATED)

        lecture_response = self.client.post(f'/api/v1/courses/{course_id}/lectures/create/', {
            'topic': 'Test Lecture',
            'sequence_number': 1
        })
        self.assertEqual(lecture_response.status_code, status.HTTP_201_CREATED)
        lecture_id = lecture_response.data['id']

        due_date = (timezone.now() + timedelta(days=7)).isoformat()
        homework_response = self.client.post(
            f'/api/v1/courses/{course_id}/lectures/{lecture_id}/homework/create/',
            {
                'title': 'Test Assignment',
                'description': 'Complete this assignment',
                'due_date': due_date
            }
        )
        self.assertEqual(homework_response.status_code, status.HTTP_201_CREATED)
        homework_id = homework_response.data['id']

        self.client.force_authenticate(user=self.student)
        submit_response = self.client.post(
            f'/api/v1/courses/{course_id}/lectures/{lecture_id}/homework/{homework_id}/submit/',
            {'submission_text': 'Here is my homework solution'}
        )
        self.assertEqual(submit_response.status_code, status.HTTP_201_CREATED)
        submission_id = submit_response.data['id']

        self.client.force_authenticate(user=self.teacher)
        grade_response = self.client.post(f'/api/v1/submissions/{submission_id}/grade/', {
            'grade': 85
        })
        self.assertEqual(grade_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(grade_response.data['grade'], 85)

        self.client.force_authenticate(user=self.student)
        grades_response = self.client.get('/api/v1/student/my-grades/')
        self.assertEqual(grades_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(grades_response.data), 1)
        self.assertEqual(grades_response.data[0]['grade'], 85)

        self.assertIn('Test Assignment', grades_response.data[0]['homework_title'])
        self.assertIn('E2E Test Course', grades_response.data[0]['course_name'])
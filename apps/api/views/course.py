from channels.layers import get_channel_layer
from rest_framework import status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from django.db import IntegrityError
from drf_spectacular.utils import extend_schema
from ...courses.tasks import (send_email_to_students, ensure_zoom_meeting, send_reminder_to_students)
from asgiref.sync import async_to_sync
from django.db import models
from apps.courses.models import Course, Lecture, Homework, Enrollment, CourseTeacher
from ..serializers.course import (
    SimpleCourseSerializer, SimpleEnrollmentSerializer, CourseTeacherSerializer,
    LectureSerializer, HomeworkSerializer
)
from ..permissions.base import IsTeacher


@extend_schema(
    responses={200: SimpleCourseSerializer(many=True)},
    description="Get list of courses"
)
@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def get_courses(request):
    if request.user.is_teacher():
        courses = Course.objects.filter(
            models.Q(owner=request.user) | models.Q(teachers=request.user)
        ).distinct().order_by('-created_at')
    else:
        courses = Course.objects.all().order_by('-created_at')

    serializer = SimpleCourseSerializer(courses, many=True)
    return Response(serializer.data)


@extend_schema(
    request=SimpleCourseSerializer,
    responses={201: SimpleCourseSerializer},
    description="Create a new course (teachers only)"
)
@api_view(['POST'])
@permission_classes([IsTeacher])
def create_course(request):
    serializer = SimpleCourseSerializer(data=request.data, context={'request': request})

    if serializer.is_valid():
        course = serializer.save()
        return Response(
            SimpleCourseSerializer(course).data,
            status=status.HTTP_201_CREATED
        )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    request=SimpleCourseSerializer,
    responses={200: SimpleCourseSerializer},
    description="Update course details (course owner only)"
)
@api_view(['PUT', 'PATCH'])
@permission_classes([IsTeacher])
def update_course(request, course_id):
    try:
        course = Course.objects.get(id=course_id, owner=request.user)
    except Course.DoesNotExist:
        return Response(
            {'error': 'Course not found or you do not own this course'},
            status=status.HTTP_404_NOT_FOUND
        )

    serializer = SimpleCourseSerializer(
        course,
        data=request.data,
        partial=request.method == 'PATCH',
        context={'request': request}
    )

    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    responses={204: None},
    description="Delete course (course owner only)"
)
@api_view(['DELETE'])
@permission_classes([IsTeacher])
def delete_course(request, course_id):
    try:
        course = Course.objects.get(id=course_id, owner=request.user)
    except Course.DoesNotExist:
        return Response(
            {'error': 'Course not found or you do not own this course'},
            status=status.HTTP_404_NOT_FOUND
        )

    course.delete()
    return Response(
        {'message': 'Course deleted successfully'},
        status=status.HTTP_204_NO_CONTENT
    )


@extend_schema(
    responses={200: SimpleEnrollmentSerializer(many=True)},
    description="Get students enrolled in course"
)
@api_view(['GET'])
@permission_classes([IsTeacher])
def get_course_students(request, course_id):
    try:
        course = Course.objects.get(id=course_id)
        if not (course.owner == request.user or course.teachers.filter(id=request.user.id).exists()):
            return Response(
                {'error': 'You do not have permission to view students in this course'},
                status=status.HTTP_403_FORBIDDEN
            )
    except Course.DoesNotExist:
        return Response(
            {'error': 'Course not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    enrollments = Enrollment.objects.filter(course=course).order_by('enrolled_at')
    serializer = SimpleEnrollmentSerializer(enrollments, many=True)
    return Response(serializer.data)


@extend_schema(
    request=SimpleEnrollmentSerializer,
    responses={201: SimpleEnrollmentSerializer},
    description="Add student to course"
)
@api_view(['POST'])
@permission_classes([IsTeacher])
def add_student_to_course(request, course_id):
    try:
        course = Course.objects.get(id=course_id)
        if not (course.owner == request.user or course.teachers.filter(id=request.user.id).exists()):
            return Response(
                {'error': 'You do not have permission to add students to this course'},
                status=status.HTTP_403_FORBIDDEN
            )
    except Course.DoesNotExist:
        return Response(
            {'error': 'Course not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    serializer = SimpleEnrollmentSerializer(
        data=request.data,
        context={'course': course, 'request': request}
    )

    if serializer.is_valid():
        try:
            enrollment = serializer.save()
            return Response(
                SimpleEnrollmentSerializer(enrollment).data,
                status=status.HTTP_201_CREATED
            )
        except IntegrityError:
            return Response(
                {'error': 'Student is already enrolled in this course'},
                status=status.HTTP_400_BAD_REQUEST
            )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    responses={204: None},
    description="Remove student from course"
)
@api_view(['DELETE'])
@permission_classes([IsTeacher])
def remove_student_from_course(request, course_id, student_id):
    try:
        course = Course.objects.get(id=course_id)
        if not (course.owner == request.user or course.teachers.filter(id=request.user.id).exists()):
            return Response(
                {'error': 'You do not have permission to remove students from this course'},
                status=status.HTTP_403_FORBIDDEN
            )
    except Course.DoesNotExist:
        return Response(
            {'error': 'Course not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    try:
        enrollment = Enrollment.objects.get(course=course, student_id=student_id)
        enrollment.delete()
        return Response(
            {'message': 'Student removed from course successfully'},
            status=status.HTTP_204_NO_CONTENT
        )
    except Enrollment.DoesNotExist:
        return Response(
            {'error': 'Student is not enrolled in this course'},
            status=status.HTTP_404_NOT_FOUND
        )


@extend_schema(
    responses={200: CourseTeacherSerializer(many=True)},
    description="Get teachers assigned to course"
)
@api_view(['GET'])
@permission_classes([IsTeacher])
def get_course_teachers(request, course_id):
    try:
        course = Course.objects.get(id=course_id, owner=request.user)
    except Course.DoesNotExist:
        return Response(
            {'error': 'Course not found or you do not own this course'},
            status=status.HTTP_404_NOT_FOUND
        )

    teachers = CourseTeacher.objects.filter(course=course).order_by('added_at')
    serializer = CourseTeacherSerializer(teachers, many=True)
    return Response(serializer.data)


@extend_schema(
    request=CourseTeacherSerializer,
    responses={201: CourseTeacherSerializer},
    description="Add teacher to course (course owner only)"
)
@api_view(['POST'])
@permission_classes([IsTeacher])
def add_teacher_to_course(request, course_id):
    try:
        course = Course.objects.get(id=course_id, owner=request.user)
    except Course.DoesNotExist:
        return Response(
            {'error': 'Course not found or you do not own this course'},
            status=status.HTTP_404_NOT_FOUND
        )

    serializer = CourseTeacherSerializer(
        data=request.data,
        context={'course': course, 'request': request}
    )

    if serializer.is_valid():
        try:
            teacher_assignment = serializer.save()
            return Response(
                CourseTeacherSerializer(teacher_assignment).data,
                status=status.HTTP_201_CREATED
            )
        except IntegrityError:
            return Response(
                {'error': 'Teacher is already assigned to this course'},
                status=status.HTTP_400_BAD_REQUEST
            )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    responses={204: None},
    description="Remove teacher from course (course owner only)"
)
@api_view(['DELETE'])
@permission_classes([IsTeacher])
def remove_teacher_from_course(request, course_id, teacher_id):
    try:
        course = Course.objects.get(id=course_id, owner=request.user)
    except Course.DoesNotExist:
        return Response(
            {'error': 'Course not found or you do not own this course'},
            status=status.HTTP_404_NOT_FOUND
        )

    try:
        teacher_assignment = CourseTeacher.objects.get(course=course, teacher_id=teacher_id)

        if teacher_assignment.teacher == course.owner:
            return Response(
                {'error': 'Cannot remove course owner from teachers'},
                status=status.HTTP_400_BAD_REQUEST
            )

        teacher_assignment.delete()
        return Response(
            {'message': 'Teacher removed from course successfully'},
            status=status.HTTP_204_NO_CONTENT
        )
    except CourseTeacher.DoesNotExist:
        return Response(
            {'error': 'Teacher is not assigned to this course'},
            status=status.HTTP_404_NOT_FOUND
        )


@extend_schema(
    responses={200: LectureSerializer(many=True)},
    description="Get lectures for course"
)
@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def get_lectures(request, course_id):
    try:
        course = Course.objects.get(id=course_id)

        if request.user.is_teacher():
            if not (course.owner == request.user or course.teachers.filter(id=request.user.id).exists()):
                return Response(
                    {'error': 'You do not have permission to view lectures in this course'},
                    status=status.HTTP_403_FORBIDDEN
                )
        else:
            if not course.students.filter(id=request.user.id).exists():
                return Response(
                    {'error': 'You must be enrolled to view lectures'},
                    status=status.HTTP_403_FORBIDDEN
                )
    except Course.DoesNotExist:
        return Response(
            {'error': 'Course not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    lectures = course.lectures.all().order_by('sequence_number')
    serializer = LectureSerializer(lectures, many=True)
    return Response(serializer.data)


@extend_schema(
    request=LectureSerializer,
    responses={201: LectureSerializer},
    description="Create lecture (course teachers only)"
)
@api_view(['POST'])
@permission_classes([IsTeacher])
def create_lecture(request, course_id):
    try:
        course = Course.objects.get(id=course_id)
        if not (course.owner == request.user or course.teachers.filter(id=request.user.id).exists()):
            return Response(
                {'error': 'You do not have permission to create lectures in this course'},
                status=status.HTTP_403_FORBIDDEN
            )
    except Course.DoesNotExist:
        return Response(
            {'error': 'Course not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    serializer = LectureSerializer(data=request.data, context={'course': course})

    if serializer.is_valid():
        lecture = serializer.save()
        #
        channel_layer = get_channel_layer()

        async_to_sync(channel_layer.group_send)(
            f"course_{course.id}",
            {
                "type": "lecture_created",
                "lecture": {
                    "id": lecture.id,
                    "topic": lecture.topic,
                    "starts_at": lecture.starts_at.isoformat() if lecture.starts_at else None,
                },
            }
        )

        starts_at = lecture.starts_at

        if starts_at:
            ensure_zoom_meeting.delay(lecture.id)

            from datetime import timedelta
            from django.utils.timezone import now

            reminder_time = starts_at - timedelta(hours=1)
            if reminder_time > now():
                student_emails = list(course.students.values_list("email", flat=True))

                send_reminder_to_students.apply_async(
                    args=[student_emails, 'Lecture reminder', f"Reminder for {course.name}, starts in 1 hour", lecture.id],
                    eta=reminder_time
                )

        return Response(LectureSerializer(lecture).data, status=status.HTTP_201_CREATED)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    request=LectureSerializer,
    responses={200: LectureSerializer},
    description="Update lecture (course teachers only)"
)
@api_view(['PUT', 'PATCH'])
@permission_classes([IsTeacher])
def update_lecture(request, course_id, lecture_id):
    try:
        course = Course.objects.get(id=course_id)
        lecture = Lecture.objects.get(id=lecture_id, course=course)

        if not (course.owner == request.user or course.teachers.filter(id=request.user.id).exists()):
            return Response(
                {'error': 'You do not have permission to update lectures in this course'},
                status=status.HTTP_403_FORBIDDEN
            )
    except Course.DoesNotExist:
        return Response(
            {'error': 'Course not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Lecture.DoesNotExist:
        return Response(
            {'error': 'Lecture not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    serializer = LectureSerializer(
        lecture,
        data=request.data,
        partial=request.method == 'PATCH',
        context={'course': course}
    )

    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    responses={204: None},
    description="Delete lecture (course teachers only)"
)
@api_view(['DELETE'])
@permission_classes([IsTeacher])
def delete_lecture(request, course_id, lecture_id):
    try:
        course = Course.objects.get(id=course_id)
        lecture = Lecture.objects.get(id=lecture_id, course=course)

        if not (course.owner == request.user or course.teachers.filter(id=request.user.id).exists()):
            return Response(
                {'error': 'You do not have permission to delete lectures in this course'},
                status=status.HTTP_403_FORBIDDEN
            )
    except Course.DoesNotExist:
        return Response(
            {'error': 'Course not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Lecture.DoesNotExist:
        return Response(
            {'error': 'Lecture not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    lecture.delete()
    return Response(
        {'message': 'Lecture deleted successfully'},
        status=status.HTTP_204_NO_CONTENT
    )


@extend_schema(
    responses={200: HomeworkSerializer(many=True)},
    description="Get homework assignments for lecture"
)
@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def get_homework(request, course_id, lecture_id):
    try:
        course = Course.objects.get(id=course_id)
        lecture = Lecture.objects.get(id=lecture_id, course=course)

        if request.user.is_teacher():
            if not (course.owner == request.user or course.teachers.filter(id=request.user.id).exists()):
                return Response(
                    {'error': 'You do not have permission to view homework in this course'},
                    status=status.HTTP_403_FORBIDDEN
                )
        else:
            if not course.students.filter(id=request.user.id).exists():
                return Response(
                    {'error': 'You must be enrolled to view homework'},
                    status=status.HTTP_403_FORBIDDEN
                )

    except Course.DoesNotExist:
        return Response(
            {'error': 'Course not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Lecture.DoesNotExist:
        return Response(
            {'error': 'Lecture not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    homework = lecture.homework_assignments.all().order_by('-created_at')
    serializer = HomeworkSerializer(homework, many=True)
    return Response(serializer.data)


@extend_schema(
    request=HomeworkSerializer,
    responses={201: HomeworkSerializer},
    description="Create homework assignment (course teachers only)"
)
@api_view(['POST'])
@permission_classes([IsTeacher])
def create_homework(request, course_id, lecture_id):
    try:
        course = Course.objects.get(id=course_id)
        lecture = Lecture.objects.get(id=lecture_id, course=course)

        if not (course.owner == request.user or course.teachers.filter(id=request.user.id).exists()):
            return Response(
                {'error': 'You do not have permission to create homework in this course'},
                status=status.HTTP_403_FORBIDDEN
            )

    except Course.DoesNotExist:
        return Response(
            {'error': 'Course not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Lecture.DoesNotExist:
        return Response(
            {'error': 'Lecture not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    serializer = HomeworkSerializer(data=request.data, context={'lecture': lecture})
    if serializer.is_valid():
        homework = serializer.save()

        student_emails = list(course.students.values_list("email", flat=True))

        send_email_to_students.delay(student_emails, "Homework", f"Homework is assigned in {course.name}")

        return Response(HomeworkSerializer(homework).data, status=status.HTTP_201_CREATED)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    request=HomeworkSerializer,
    responses={200: HomeworkSerializer},
    description="Update homework assignment (course teachers only)"
)
@api_view(['PUT', 'PATCH'])
@permission_classes([IsTeacher])
def update_homework(request, course_id, lecture_id, homework_id):
    try:
        course = Course.objects.get(id=course_id)
        lecture = Lecture.objects.get(id=lecture_id, course=course)
        homework = Homework.objects.get(id=homework_id, lecture=lecture)

        if not (course.owner == request.user or course.teachers.filter(id=request.user.id).exists()):
            return Response(
                {'error': 'You do not have permission to update homework in this course'},
                status=status.HTTP_403_FORBIDDEN
            )

    except Course.DoesNotExist:
        return Response(
            {'error': 'Course not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Lecture.DoesNotExist:
        return Response(
            {'error': 'Lecture not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Homework.DoesNotExist:
        return Response(
            {'error': 'Homework not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    serializer = HomeworkSerializer(
        homework,
        data=request.data,
        partial=request.method == 'PATCH',
        context={'lecture': lecture}
    )

    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    responses={204: None},
    description="Delete homework assignment (course teachers only)"
)
@api_view(['DELETE'])
@permission_classes([IsTeacher])
def delete_homework(request, course_id, lecture_id, homework_id):
    try:
        course = Course.objects.get(id=course_id)
        lecture = Lecture.objects.get(id=lecture_id, course=course)
        homework = Homework.objects.get(id=homework_id, lecture=lecture)

        if not (course.owner == request.user or course.teachers.filter(id=request.user.id).exists()):
            return Response(
                {'error': 'You do not have permission to delete homework in this course'},
                status=status.HTTP_403_FORBIDDEN
            )

    except Course.DoesNotExist:
        return Response(
            {'error': 'Course not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Lecture.DoesNotExist:
        return Response(
            {'error': 'Lecture not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Homework.DoesNotExist:
        return Response(
            {'error': 'Homework not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    homework.delete()
    return Response(
        {'message': 'Homework deleted successfully'},
        status=status.HTTP_204_NO_CONTENT
    )
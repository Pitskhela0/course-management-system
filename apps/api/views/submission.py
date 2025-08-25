from rest_framework import status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from django.contrib.auth import get_user_model
from drf_spectacular.utils import extend_schema

from apps.submissions.models import HomeworkSubmission, Grade, GradeComment
from apps.courses.models import Course, Lecture, Homework
from ..serializers.submission import (
    HomeworkSubmissionSerializer, SubmissionListSerializer, GradeSerializer,
    GradeCommentSerializer, StudentGradeViewSerializer
)
from ..permissions.base import IsStudent, IsTeacher

User = get_user_model()


@extend_schema(
    request=HomeworkSubmissionSerializer,
    responses={201: HomeworkSubmissionSerializer},
    description="Submit homework assignment (students only)"
)
@api_view(['POST'])
@permission_classes([IsStudent])
def submit_homework(request, course_id, lecture_id, homework_id):
    try:
        course = Course.objects.get(id=course_id)
        lecture = Lecture.objects.get(id=lecture_id, course=course)
        homework = Homework.objects.get(id=homework_id, lecture=lecture)

        if not course.students.filter(id=request.user.id).exists():
            return Response(
                {'error': 'You must be enrolled in this course to submit homework'},
                status=status.HTTP_403_FORBIDDEN
            )

    except (Course.DoesNotExist, Lecture.DoesNotExist, Homework.DoesNotExist):
        return Response(
            {'error': 'Course, lecture, or homework not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    serializer = HomeworkSubmissionSerializer(
        data=request.data,
        context={'homework': homework, 'request': request}
    )

    if serializer.is_valid():
        submission = serializer.save()
        return Response(
            HomeworkSubmissionSerializer(submission).data,
            status=status.HTTP_201_CREATED
        )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    responses={200: HomeworkSubmissionSerializer(many=True)},
    description="Get student's own submissions for homework"
)
@api_view(['GET'])
@permission_classes([IsStudent])
def my_submissions(request, course_id, lecture_id, homework_id):
    try:
        course = Course.objects.get(id=course_id)
        lecture = Lecture.objects.get(id=lecture_id, course=course)
        homework = Homework.objects.get(id=homework_id, lecture=lecture)

        if not course.students.filter(id=request.user.id).exists():
            return Response(
                {'error': 'You must be enrolled in this course'},
                status=status.HTTP_403_FORBIDDEN
            )

    except (Course.DoesNotExist, Lecture.DoesNotExist, Homework.DoesNotExist):
        return Response(
            {'error': 'Course, lecture, or homework not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    submissions = HomeworkSubmission.objects.filter(
        homework=homework,
        student=request.user
    ).order_by('-submitted_at')

    serializer = HomeworkSubmissionSerializer(submissions, many=True)
    return Response(serializer.data)


@extend_schema(
    responses={200: StudentGradeViewSerializer(many=True)},
    description="Get student's grades for all their submissions"
)
@api_view(['GET'])
@permission_classes([IsStudent])
def my_grades(request):
    grades = Grade.objects.filter(
        submission__student=request.user
    ).select_related(
        'submission', 'submission__homework', 'submission__homework__lecture__course', 'teacher'
    ).prefetch_related(
        'comments'
    ).order_by('-graded_at')

    serializer = StudentGradeViewSerializer(grades, many=True)
    return Response(serializer.data)


@extend_schema(
    responses={200: SubmissionListSerializer(many=True)},
    description="Get all submissions for homework (teachers only)"
)
@api_view(['GET'])
@permission_classes([IsTeacher])
def homework_submissions(request, course_id, lecture_id, homework_id):
    try:
        course = Course.objects.get(id=course_id)
        lecture = Lecture.objects.get(id=lecture_id, course=course)
        homework = Homework.objects.get(id=homework_id, lecture=lecture)

        if not (course.owner == request.user or course.teachers.filter(id=request.user.id).exists()):
            return Response(
                {'error': 'You do not have permission to view submissions for this course'},
                status=status.HTTP_403_FORBIDDEN
            )

    except (Course.DoesNotExist, Lecture.DoesNotExist, Homework.DoesNotExist):
        return Response(
            {'error': 'Course, lecture, or homework not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    submissions = HomeworkSubmission.objects.filter(
        homework=homework,
        is_latest=True
    ).select_related('student').order_by('student__last_name', 'student__first_name')

    serializer = SubmissionListSerializer(submissions, many=True)
    return Response(serializer.data)


@extend_schema(
    responses={200: HomeworkSubmissionSerializer},
    description="Get detailed submission view (teachers only)"
)
@api_view(['GET'])
@permission_classes([IsTeacher])
def submission_detail(request, submission_id):
    try:
        submission = HomeworkSubmission.objects.select_related(
            'student', 'homework', 'homework__lecture__course', 'submission_file'
        ).get(id=submission_id)

        course = submission.homework.lecture.course
        if not (course.owner == request.user or course.teachers.filter(id=request.user.id).exists()):
            return Response(
                {'error': 'You do not have permission to view this submission'},
                status=status.HTTP_403_FORBIDDEN
            )

    except HomeworkSubmission.DoesNotExist:
        return Response(
            {'error': 'Submission not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    serializer = HomeworkSubmissionSerializer(submission)
    return Response(serializer.data)


@extend_schema(
    request=GradeSerializer,
    responses={201: GradeSerializer},
    description="Grade a homework submission (teachers only)"
)
@api_view(['POST'])
@permission_classes([IsTeacher])
def grade_submission(request, submission_id):
    try:
        submission = HomeworkSubmission.objects.select_related(
            'homework__lecture__course'
        ).get(id=submission_id)

        course = submission.homework.lecture.course
        if not (course.owner == request.user or course.teachers.filter(id=request.user.id).exists()):
            return Response(
                {'error': 'You do not have permission to grade this submission'},
                status=status.HTTP_403_FORBIDDEN
            )

        if hasattr(submission, 'grade'):
            return Response(
                {'error': 'This submission has already been graded. Use update endpoint to modify.'},
                status=status.HTTP_400_BAD_REQUEST
            )

    except HomeworkSubmission.DoesNotExist:
        return Response(
            {'error': 'Submission not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    serializer = GradeSerializer(
        data=request.data,
        context={'submission': submission, 'request': request}
    )

    if serializer.is_valid():
        grade = serializer.save()
        return Response(
            GradeSerializer(grade).data,
            status=status.HTTP_201_CREATED
        )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    request=GradeSerializer,
    responses={200: GradeSerializer},
    description="Update grade for submission (teachers only)"
)
@api_view(['PUT', 'PATCH'])
@permission_classes([IsTeacher])
def update_grade(request, submission_id):
    try:
        submission = HomeworkSubmission.objects.select_related(
            'homework__lecture__course'
        ).get(id=submission_id)

        if not hasattr(submission, 'grade'):
            return Response(
                {'error': 'This submission has not been graded yet. Use grade endpoint first.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        grade = submission.grade

        course = submission.homework.lecture.course
        if not (course.owner == request.user or course.teachers.filter(id=request.user.id).exists()):
            return Response(
                {'error': 'You do not have permission to update this grade'},
                status=status.HTTP_403_FORBIDDEN
            )

    except HomeworkSubmission.DoesNotExist:
        return Response(
            {'error': 'Submission not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    serializer = GradeSerializer(
        grade,
        data=request.data,
        partial=request.method == 'PATCH',
        context={'submission': submission, 'request': request}
    )

    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    responses={200: GradeSerializer},
    description="Get grade details with comments"
)
@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def grade_detail(request, submission_id):
    try:
        submission = HomeworkSubmission.objects.select_related(
            'homework__lecture__course', 'student'
        ).get(id=submission_id)

        if request.user.is_student():
            if submission.student != request.user:
                return Response(
                    {'error': 'You can only view your own grades'},
                    status=status.HTTP_403_FORBIDDEN
                )
        else:
            course = submission.homework.lecture.course
            if not (course.owner == request.user or course.teachers.filter(id=request.user.id).exists()):
                return Response(
                    {'error': 'You do not have permission to view this grade'},
                    status=status.HTTP_403_FORBIDDEN
                )

        if not hasattr(submission, 'grade'):
            return Response(
                {'error': 'This submission has not been graded yet'},
                status=status.HTTP_404_NOT_FOUND
            )

    except HomeworkSubmission.DoesNotExist:
        return Response(
            {'error': 'Submission not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    grade = submission.grade
    if request.user.is_student():
        serializer = StudentGradeViewSerializer(grade)
    else:
        serializer = GradeSerializer(grade)

    return Response(serializer.data)


@extend_schema(
    request=GradeCommentSerializer,
    responses={201: GradeCommentSerializer},
    description="Add comment to grade"
)
@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def add_comment_to_grade(request, submission_id):
    try:
        submission = HomeworkSubmission.objects.select_related(
            'homework__lecture__course', 'student'
        ).get(id=submission_id)

        if not hasattr(submission, 'grade'):
            return Response(
                {'error': 'This submission has not been graded yet'},
                status=status.HTTP_404_NOT_FOUND
            )

        grade = submission.grade

        if request.user.is_student():
            if submission.student != request.user:
                return Response(
                    {'error': 'You can only comment on your own grades'},
                    status=status.HTTP_403_FORBIDDEN
                )
        else:
            course = submission.homework.lecture.course
            if not (course.owner == request.user or course.teachers.filter(id=request.user.id).exists()):
                return Response(
                    {'error': 'You do not have permission to comment on this grade'},
                    status=status.HTTP_403_FORBIDDEN
                )

    except HomeworkSubmission.DoesNotExist:
        return Response(
            {'error': 'Submission not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    serializer = GradeCommentSerializer(
        data=request.data,
        context={'grade': grade, 'request': request}
    )

    if serializer.is_valid():
        comment = serializer.save()
        return Response(
            GradeCommentSerializer(comment).data,
            status=status.HTTP_201_CREATED
        )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    responses={200: GradeCommentSerializer(many=True)},
    description="Get all comments for a grade"
)
@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def grade_comments(request, submission_id):
    try:
        submission = HomeworkSubmission.objects.select_related(
            'homework__lecture__course', 'student'
        ).get(id=submission_id)

        if request.user.is_student():
            if submission.student != request.user:
                return Response(
                    {'error': 'You can only view comments on your own grades'},
                    status=status.HTTP_403_FORBIDDEN
                )
        else:
            course = submission.homework.lecture.course
            if not (course.owner == request.user or course.teachers.filter(id=request.user.id).exists()):
                return Response(
                    {'error': 'You do not have permission to view these comments'},
                    status=status.HTTP_403_FORBIDDEN
                )

        if not hasattr(submission, 'grade'):
            return Response(
                {'error': 'This submission has not been graded yet'},
                status=status.HTTP_404_NOT_FOUND
            )

    except HomeworkSubmission.DoesNotExist:
        return Response(
            {'error': 'Submission not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    comments = GradeComment.objects.filter(
        grade=submission.grade
    ).select_related('author').order_by('created_at')

    serializer = GradeCommentSerializer(comments, many=True)
    return Response(serializer.data)
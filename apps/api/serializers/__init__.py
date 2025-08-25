from .auth import UserRegistrationSerializer, UserSerializer, LoginSerializer
from .course import (
    SimpleCourseSerializer, SimpleEnrollmentSerializer, CourseTeacherSerializer,
    LectureSerializer, HomeworkSerializer
)
from .submission import (
    HomeworkSubmissionSerializer, SubmissionListSerializer, GradeSerializer,
    GradeCommentSerializer, StudentGradeViewSerializer
)
from .file import FileUploadSerializer

__all__ = [
    'UserRegistrationSerializer',
    'UserSerializer',
    'LoginSerializer',
    'SimpleCourseSerializer',
    'SimpleEnrollmentSerializer',
    'CourseTeacherSerializer',
    'LectureSerializer',
    'HomeworkSerializer',
    'HomeworkSubmissionSerializer',
    'SubmissionListSerializer',
    'GradeSerializer',
    'GradeCommentSerializer',
    'StudentGradeViewSerializer',
    'FileUploadSerializer'
]
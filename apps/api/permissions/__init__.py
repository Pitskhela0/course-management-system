from .base import IsTeacher, IsStudent, IsTeacherOrReadOnly
from .course import IsCourseOwner, IsCourseOwnerOrTeacher, IsEnrolledStudentOrTeacher
from .submission import IsSubmissionOwnerOrTeacher, CanGradeSubmission

__all__ = [
    'IsTeacher',
    'IsStudent',
    'IsTeacherOrReadOnly',
    'IsCourseOwner',
    'IsCourseOwnerOrTeacher',
    'IsEnrolledStudentOrTeacher',
    'IsSubmissionOwnerOrTeacher',
    'CanGradeSubmission'
]
from .auth import (
    CustomTokenObtainPairView, register_user, logout_user, user_profile,
    update_profile, teacher_only_view, student_only_view, all_users_view
)
from .course import (
    get_courses, create_course, update_course, delete_course,
    get_course_students, add_student_to_course, remove_student_from_course,
    get_course_teachers, add_teacher_to_course, remove_teacher_from_course,
    get_lectures, create_lecture, update_lecture, delete_lecture,
    get_homework, create_homework, update_homework, delete_homework
)
from .submission import (
    submit_homework, my_submissions, homework_submissions, submission_detail,
    grade_submission, update_grade, grade_detail, add_comment_to_grade,
    grade_comments, my_grades
)
from .file import upload_file

__all__ = [
    'CustomTokenObtainPairView',
    'register_user',
    'logout_user',
    'user_profile',
    'update_profile',
    'teacher_only_view',
    'student_only_view',
    'all_users_view',
    'get_courses',
    'create_course',
    'update_course',
    'delete_course',
    'get_course_students',
    'add_student_to_course',
    'remove_student_from_course',
    'get_course_teachers',
    'add_teacher_to_course',
    'remove_teacher_from_course',
    'get_lectures',
    'create_lecture',
    'update_lecture',
    'delete_lecture',
    'get_homework',
    'create_homework',
    'update_homework',
    'delete_homework',
    'submit_homework',
    'my_submissions',
    'homework_submissions',
    'submission_detail',
    'grade_submission',
    'update_grade',
    'grade_detail',
    'add_comment_to_grade',
    'grade_comments',
    'my_grades',
    'upload_file'
]
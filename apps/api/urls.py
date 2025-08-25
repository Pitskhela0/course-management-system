from django.urls import path, include
from rest_framework_simplejwt.views import TokenRefreshView
from rest_framework.decorators import permission_classes
from rest_framework import permissions
from .views import auth, course, submission, file


@permission_classes([permissions.AllowAny])
class CustomTokenRefreshView(TokenRefreshView):
    pass


auth_urlpatterns = [
    path('register/', auth.register_user, name='register'),
    path('login/', auth.CustomTokenObtainPairView.as_view(), name='login'),
    path('logout/', auth.logout_user, name='logout'),
    path('refresh/', CustomTokenRefreshView.as_view(), name='token_refresh'),
    path('profile/', auth.user_profile, name='user_profile'),
    path('profile/update/', auth.update_profile, name='update_profile'),

    path('test/teacher/', auth.teacher_only_view, name='teacher_test'),
    path('test/student/', auth.student_only_view, name='student_test'),
    path('test/all/', auth.all_users_view, name='all_users_test'),
]

course_urlpatterns = [
    path('', course.get_courses, name='get_courses'),
    path('create/', course.create_course, name='create_course'),
    path('<int:course_id>/update/', course.update_course, name='update_course'),
    path('<int:course_id>/delete/', course.delete_course, name='delete_course'),

    path('<int:course_id>/students/', course.get_course_students, name='get_course_students'),
    path('<int:course_id>/students/add/', course.add_student_to_course, name='add_student'),
    path('<int:course_id>/students/<int:student_id>/remove/', course.remove_student_from_course, name='remove_student'),

    path('<int:course_id>/teachers/', course.get_course_teachers, name='get_course_teachers'),
    path('<int:course_id>/teachers/add/', course.add_teacher_to_course, name='add_teacher'),
    path('<int:course_id>/teachers/<int:teacher_id>/remove/', course.remove_teacher_from_course, name='remove_teacher'),

    path('<int:course_id>/lectures/', course.get_lectures, name='get_lectures'),
    path('<int:course_id>/lectures/create/', course.create_lecture, name='create_lecture'),
    path('<int:course_id>/lectures/<int:lecture_id>/update/', course.update_lecture, name='update_lecture'),
    path('<int:course_id>/lectures/<int:lecture_id>/delete/', course.delete_lecture, name='delete_lecture'),

    path('<int:course_id>/lectures/<int:lecture_id>/homework/', course.get_homework, name='get_homework'),
    path('<int:course_id>/lectures/<int:lecture_id>/homework/create/', course.create_homework, name='create_homework'),
    path('<int:course_id>/lectures/<int:lecture_id>/homework/<int:homework_id>/update/', course.update_homework,
         name='update_homework'),
    path('<int:course_id>/lectures/<int:lecture_id>/homework/<int:homework_id>/delete/', course.delete_homework,
         name='delete_homework'),

    path('<int:course_id>/lectures/<int:lecture_id>/homework/<int:homework_id>/submit/', submission.submit_homework,
         name='submit_homework'),
    path('<int:course_id>/lectures/<int:lecture_id>/homework/<int:homework_id>/my-submissions/', submission.my_submissions,
         name='my_submissions'),
    path('<int:course_id>/lectures/<int:lecture_id>/homework/<int:homework_id>/submissions/',
         submission.homework_submissions, name='homework_submissions'),
]

file_urlpatterns = [
    path('upload/', file.upload_file, name='upload_file'),
]

submission_urlpatterns = [
    path('<int:submission_id>/', submission.submission_detail, name='submission_detail'),
    path('<int:submission_id>/grade/', submission.grade_submission, name='grade_submission'),
    path('<int:submission_id>/grade/update/', submission.update_grade, name='update_grade'),
    path('<int:submission_id>/grade/view/', submission.grade_detail, name='grade_detail'),

    path('<int:submission_id>/grade/comments/', submission.grade_comments, name='grade_comments'),
    path('<int:submission_id>/grade/comments/add/', submission.add_comment_to_grade, name='add_comment'),
]

student_urlpatterns = [
    path('my-grades/', submission.my_grades, name='my_grades'),
]

urlpatterns = [
    path('auth/', include(auth_urlpatterns)),
    path('courses/', include(course_urlpatterns)),
    path('files/', include(file_urlpatterns)),
    path('submissions/', include(submission_urlpatterns)),
    path('student/', include(student_urlpatterns)),
]
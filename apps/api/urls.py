from django.urls import path, include
from rest_framework_simplejwt.views import TokenRefreshView
from rest_framework.decorators import permission_classes
from rest_framework import permissions
from untracked_temp import views


@permission_classes([permissions.AllowAny])
class CustomTokenRefreshView(TokenRefreshView):
    """Allow anyone to refresh tokens."""
    pass


auth_urlpatterns = [
    path('register/', views.register_user, name='register'),
    path('login/', views.CustomTokenObtainPairView.as_view(), name='login'),
    path('logout/', views.logout_user, name='logout'),
    path('refresh/', CustomTokenRefreshView.as_view(), name='token_refresh'),
    path('profile/', views.user_profile, name='user_profile'),
    path('profile/update/', views.update_profile, name='update_profile'),
    path('test/teacher/', views.teacher_only_view, name='teacher_test'),
    path('test/student/', views.student_only_view, name='student_test'),
    path('test/all/', views.all_users_view, name='all_users_test'),
]

course_urlpatterns = [
    path('', views.get_courses, name='get_courses'),
    path('create/', views.create_course, name='create_course'),
    path('<int:course_id>/update/', views.update_course, name='update_course'),
    path('<int:course_id>/delete/', views.delete_course, name='delete_course'),
    path('<int:course_id>/students/', views.get_course_students, name='get_course_students'),
    path('<int:course_id>/students/add/', views.add_student_to_course, name='add_student'),
    path('<int:course_id>/students/<int:student_id>/remove/', views.remove_student_from_course, name='remove_student'),
    path('<int:course_id>/teachers/', views.get_course_teachers, name='get_course_teachers'),
    path('<int:course_id>/teachers/add/', views.add_teacher_to_course, name='add_teacher'),
    path('<int:course_id>/teachers/<int:teacher_id>/remove/', views.remove_teacher_from_course, name='remove_teacher'),
    path('<int:course_id>/lectures/', views.get_lectures, name='get_lectures'),
    path('<int:course_id>/lectures/create/', views.create_lecture, name='create_lecture'),
    path('<int:course_id>/lectures/<int:lecture_id>/update/', views.update_lecture, name='update_lecture'),
    path('<int:course_id>/lectures/<int:lecture_id>/delete/', views.delete_lecture, name='delete_lecture'),
    path('<int:course_id>/lectures/<int:lecture_id>/homework/', views.get_homework, name='get_homework'),
    path('<int:course_id>/lectures/<int:lecture_id>/homework/create/', views.create_homework, name='create_homework'),
    path('<int:course_id>/lectures/<int:lecture_id>/homework/<int:homework_id>/update/', views.update_homework, name='update_homework'),
    path('<int:course_id>/lectures/<int:lecture_id>/homework/<int:homework_id>/delete/', views.delete_homework, name='delete_homework'),
    path('<int:course_id>/lectures/<int:lecture_id>/homework/<int:homework_id>/submit/', views.submit_homework, name='submit_homework'),
    path('<int:course_id>/lectures/<int:lecture_id>/homework/<int:homework_id>/my-submissions/', views.my_submissions, name='my_submissions'),
    path('<int:course_id>/lectures/<int:lecture_id>/homework/<int:homework_id>/submissions/', views.homework_submissions, name='homework_submissions'),
]

file_urlpatterns = [
    path('upload/', views.upload_file, name='upload_file'),
]

submission_urlpatterns = [
    path('<int:submission_id>/', views.submission_detail, name='submission_detail'),
    path('<int:submission_id>/grade/', views.grade_submission, name='grade_submission'),
    path('<int:submission_id>/grade/update/', views.update_grade, name='update_grade'),
    path('<int:submission_id>/grade/view/', views.grade_detail, name='grade_detail'),
    path('<int:submission_id>/grade/comments/', views.grade_comments, name='grade_comments'),
    path('<int:submission_id>/grade/comments/add/', views.add_comment_to_grade, name='add_comment'),
]

student_urlpatterns = [
    path('my-grades/', views.my_grades, name='my_grades'),
]

urlpatterns = [
    path('auth/', include(auth_urlpatterns)),
    path('courses/', include(course_urlpatterns)),
    path('files/', include(file_urlpatterns)),
    path('submissions/', include(submission_urlpatterns)),
    path('student/', include(student_urlpatterns)),
]

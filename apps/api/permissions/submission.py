from rest_framework.permissions import BasePermission


class IsSubmissionOwnerOrTeacher(BasePermission):
    def has_object_permission(self, request, view, obj):
        if not (request.user and request.user.is_authenticated):
            return False

        if request.user.is_student():
            return obj.student == request.user

        if request.user.is_teacher():
            course = obj.homework.lecture.course
            return (
                    course.owner == request.user or
                    course.teachers.filter(id=request.user.id).exists()
            )

        return False


class CanGradeSubmission(BasePermission):
    def has_object_permission(self, request, view, obj):
        if not (request.user and request.user.is_authenticated and request.user.is_teacher()):
            return False

        course = obj.homework.lecture.course

        return (
                course.owner == request.user or
                course.teachers.filter(id=request.user.id).exists()
        )
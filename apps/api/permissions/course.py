from rest_framework.permissions import BasePermission


class IsCourseOwner(BasePermission):
    def has_object_permission(self, request, view, obj):
        if not (request.user and request.user.is_authenticated):
            return False

        return obj.owner == request.user


class IsCourseOwnerOrTeacher(BasePermission):
    def has_object_permission(self, request, view, obj):
        if not (request.user and request.user.is_authenticated and request.user.is_teacher()):
            return False

        if obj.owner == request.user:
            return True

        return obj.teachers.filter(id=request.user.id).exists()


class IsEnrolledStudentOrTeacher(BasePermission):
    def has_object_permission(self, request, view, obj):
        if not (request.user and request.user.is_authenticated):
            return False

        if request.user.is_teacher():
            course = getattr(obj, 'course', obj)
            return (
                    course.owner == request.user or
                    course.teachers.filter(id=request.user.id).exists()
            )

        if request.user.is_student():
            course = getattr(obj, 'course', obj)
            return course.students.filter(id=request.user.id).exists()

        return False
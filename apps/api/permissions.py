from rest_framework.permissions import BasePermission


class IsTeacher(BasePermission):
    """
    Permission to only allow teachers to access a view.
    """

    def has_permission(self, request, view):
        """
        Check if user is authenticated and has teacher role.
        """
        return (
                request.user and
                request.user.is_authenticated and
                request.user.is_teacher()
        )


class IsStudent(BasePermission):
    """
    Permission to only allow students to access a view.
    """

    def has_permission(self, request, view):
        """
        Check if user is authenticated and has student role.
        """
        return (
                request.user and
                request.user.is_authenticated and
                request.user.is_student()
        )


class IsTeacherOrReadOnly(BasePermission):
    """
    Permission to allow teachers full access, others read-only.
    """

    def has_permission(self, request, view):
        """
        Allow read permissions for any authenticated user.
        Write permissions only for teachers.
        """
        if not (request.user and request.user.is_authenticated):
            return False

        # Read permissions for any authenticated user
        if request.method in ['GET', 'HEAD', 'OPTIONS']:
            return True

        # Write permissions only for teachers
        return request.user.is_teacher()


class IsCourseOwner(BasePermission):
    """
    Permission to only allow course owners to modify their courses.
    """

    def has_object_permission(self, request, view, obj):
        """
        Check if user is the course owner.
        """
        # Ensure user is authenticated
        if not (request.user and request.user.is_authenticated):
            return False

        # Check if user is the course owner
        return obj.owner == request.user


class IsCourseOwnerOrTeacher(BasePermission):
    """
    Permission to allow course owner or assigned teachers to modify course.
    """

    def has_object_permission(self, request, view, obj):
        """
        Check if user is course owner or assigned teacher.
        """
        # Ensure user is authenticated and is a teacher
        if not (request.user and request.user.is_authenticated and request.user.is_teacher()):
            return False

        # Check if user is owner
        if obj.owner == request.user:
            return True

        # Check if user is assigned as teacher to this course
        return obj.teachers.filter(id=request.user.id).exists()


class IsEnrolledStudentOrTeacher(BasePermission):
    """
    Permission to allow enrolled students or course teachers to view content.
    """

    def has_object_permission(self, request, view, obj):
        """
        Check if user is enrolled student or course teacher.
        """
        if not (request.user and request.user.is_authenticated):
            return False

        # If user is a teacher, check if they teach this course
        if request.user.is_teacher():
            course = getattr(obj, 'course', obj)  # Handle both Course and Lecture objects
            return (
                    course.owner == request.user or
                    course.teachers.filter(id=request.user.id).exists()
            )

        # If user is a student, check if they're enrolled
        if request.user.is_student():
            course = getattr(obj, 'course', obj)
            return course.students.filter(id=request.user.id).exists()

        return False


class IsSubmissionOwnerOrTeacher(BasePermission):
    """
    Permission for homework submissions - students can only see their own,
    teachers can see all submissions for their courses.
    """

    def has_object_permission(self, request, view, obj):
        """
        Check submission access permissions.
        """
        if not (request.user and request.user.is_authenticated):
            return False

        # Students can only access their own submissions
        if request.user.is_student():
            return obj.student == request.user

        # Teachers can access submissions for courses they teach
        if request.user.is_teacher():
            course = obj.homework.lecture.course
            return (
                    course.owner == request.user or
                    course.teachers.filter(id=request.user.id).exists()
            )

        return False


class CanGradeSubmission(BasePermission):
    """
    Permission to grade homework submissions - only course teachers.
    """

    def has_object_permission(self, request, view, obj):
        """
        Check if user can grade this submission.
        """
        if not (request.user and request.user.is_authenticated and request.user.is_teacher()):
            return False

        # Get the course from submission
        course = obj.homework.lecture.course

        # Check if teacher is owner or assigned to course
        return (
                course.owner == request.user or
                course.teachers.filter(id=request.user.id).exists()
        )

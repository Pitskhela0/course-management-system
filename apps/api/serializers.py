from rest_framework import serializers
from rest_framework.validators import UniqueValidator
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth import get_user_model

from apps.courses.models import Course, Lecture, Homework, Enrollment, CourseTeacher

User = get_user_model()


class UserRegistrationSerializer(serializers.ModelSerializer):
    """
    Serializer for user registration.

    Handles creation of new users with proper validation.
    """
    email = serializers.EmailField(
        required=True,
        validators=[UniqueValidator(queryset=User.objects.all())],
        help_text="User's email address"
    )
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        help_text="User's password"
    )
    password_confirm = serializers.CharField(
        write_only=True,
        required=True,
        help_text="Confirm password"
    )

    class Meta:
        model = User
        fields = ('email', 'password', 'password_confirm', 'first_name',
                  'last_name', 'role', 'username')
        extra_kwargs = {
            'username': {'required': True, 'help_text': 'Username'},
            'first_name': {'required': True, 'help_text': 'First name'},
            'last_name': {'required': True, 'help_text': 'Last name'},
            'role': {'required': True, 'help_text': 'User role: Teacher or Student'}
        }

    def validate(self, attrs):
        """Validate that passwords match."""
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError(
                {"password": "Password fields didn't match."}
            )
        return attrs

    def create(self, validated_data):
        """Create new user with encrypted password."""
        # Remove password_confirm as it's not needed for user creation
        validated_data.pop('password_confirm', None)

        # Create user with encrypted password
        user = User.objects.create_user(**validated_data)
        return user


class UserSerializer(serializers.ModelSerializer):
    """
    Serializer for user data (used in responses).

    Returns user information without sensitive data.
    """
    full_name = serializers.ReadOnlyField()

    class Meta:
        model = User
        fields = ('id', 'email', 'username', 'first_name', 'last_name',
                  'role', 'full_name', 'date_joined')
        read_only_fields = ('id', 'date_joined')


class LoginSerializer(serializers.Serializer):
    """
    Serializer for user login.

    Validates email and password for authentication.
    """
    email = serializers.EmailField(required=True)
    password = serializers.CharField(required=True, write_only=True)

    def validate(self, attrs):
        """Validate user credentials."""
        email = attrs.get('email')
        password = attrs.get('password')

        if email and password:
            # Check if user exists
            try:
                user = User.objects.get(email=email)
            except User.DoesNotExist:
                raise serializers.ValidationError(
                    'Invalid email or password.'
                )

            # Check if password is correct
            if not user.check_password(password):
                raise serializers.ValidationError(
                    'Invalid email or password.'
                )

            # Check if user is active
            if not user.is_active:
                raise serializers.ValidationError(
                    'User account is disabled.'
                )

            attrs['user'] = user
            return attrs
        else:
            raise serializers.ValidationError(
                'Must include email and password.'
            )


# =============================================================================
# COURSE MANAGEMENT SERIALIZERS
# =============================================================================

class SimpleCourseSerializer(serializers.ModelSerializer):
    """Simple serializer for courses"""
    owner_name = serializers.CharField(source='owner.full_name', read_only=True)
    students_count = serializers.SerializerMethodField()
    lectures_count = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = ['id', 'name', 'description', 'owner_name', 'students_count',
                  'lectures_count', 'created_at']
        read_only_fields = ['id', 'owner_name', 'created_at']

    def get_students_count(self, obj):
        """Get number of enrolled students"""
        return obj.students.count()

    def get_lectures_count(self, obj):
        """Get number of lectures in course"""
        return obj.lectures.count()

    def create(self, validated_data):
        """Set the current user as the course owner"""
        validated_data['owner'] = self.context['request'].user
        course = Course.objects.create(**validated_data)

        # Automatically add owner as a teacher
        CourseTeacher.objects.create(
            course=course,
            teacher=course.owner,
            can_manage_teachers=True,
            added_by=course.owner
        )

        return course


class SimpleEnrollmentSerializer(serializers.ModelSerializer):
    """Simple serializer for enrollments"""
    student_email = serializers.EmailField(write_only=True)
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    student_id = serializers.IntegerField(source='student.id', read_only=True)

    class Meta:
        model = Enrollment
        fields = ['id', 'student_email', 'student_name', 'student_id', 'enrolled_at']
        read_only_fields = ['id', 'student_name', 'student_id', 'enrolled_at']

    def validate_student_email(self, value):
        """Validate that user exists and is a student"""
        try:
            student = User.objects.get(email=value)
            if not student.is_student():
                raise serializers.ValidationError("User must be a student")
            return value
        except User.DoesNotExist:
            raise serializers.ValidationError("Student not found with this email")

    def create(self, validated_data):
        """Create enrollment"""
        email = validated_data.pop('student_email')
        student = User.objects.get(email=email)

        validated_data['student'] = student
        validated_data['course'] = self.context['course']
        validated_data['enrolled_by'] = self.context['request'].user
        return Enrollment.objects.create(**validated_data)


class CourseTeacherSerializer(serializers.ModelSerializer):
    """Add teacher to course"""
    teacher_email = serializers.EmailField(write_only=True)
    teacher_name = serializers.CharField(source='teacher.full_name', read_only=True)
    teacher_id = serializers.IntegerField(source='teacher.id', read_only=True)
    added_by_name = serializers.CharField(source='added_by.full_name', read_only=True)

    class Meta:
        model = CourseTeacher
        fields = ['id', 'teacher_email', 'teacher_name', 'teacher_id',
                  'can_manage_teachers', 'added_by_name', 'added_at']
        read_only_fields = ['id', 'teacher_name', 'teacher_id', 'added_by_name', 'added_at']

    def validate_teacher_email(self, value):
        """Validate that user exists and is a teacher"""
        try:
            teacher = User.objects.get(email=value)
            if not teacher.is_teacher():
                raise serializers.ValidationError("User must be a teacher")
            return value
        except User.DoesNotExist:
            raise serializers.ValidationError("Teacher not found with this email")

    def create(self, validated_data):
        """Add teacher to course"""
        email = validated_data.pop('teacher_email')
        teacher = User.objects.get(email=email)

        validated_data['teacher'] = teacher
        validated_data['course'] = self.context['course']
        validated_data['added_by'] = self.context['request'].user
        return CourseTeacher.objects.create(**validated_data)


class LectureSerializer(serializers.ModelSerializer):
    """Simple lecture serializer"""
    homework_count = serializers.SerializerMethodField()
    course_name = serializers.CharField(source='course.name', read_only=True)

    class Meta:
        model = Lecture
        fields = ['id', 'topic', 'sequence_number', 'course_name',
                  'homework_count', 'created_at', 'updated_at']
        read_only_fields = ['id', 'course_name', 'created_at', 'updated_at']

    def get_homework_count(self, obj):
        """Get number of homework assignments for this lecture"""
        return obj.homework_assignments.count()

    def create(self, validated_data):
        """Create lecture with auto-sequence numbering"""
        course = self.context['course']
        validated_data['course'] = course

        # Auto-assign sequence number if not provided
        if not validated_data.get('sequence_number'):
            last_lecture = course.lectures.order_by('-sequence_number').first()
            validated_data['sequence_number'] = (last_lecture.sequence_number + 1) if last_lecture else 1

        return Lecture.objects.create(**validated_data)


class HomeworkSerializer(serializers.ModelSerializer):
    """Simple homework serializer"""
    lecture_topic = serializers.CharField(source='lecture.topic', read_only=True)
    course_name = serializers.CharField(source='lecture.course.name', read_only=True)
    submissions_count = serializers.SerializerMethodField()

    class Meta:
        model = Homework
        fields = ['id', 'title', 'description', 'due_date', 'lecture_topic',
                  'course_name', 'submissions_count', 'created_at', 'updated_at']
        read_only_fields = ['id', 'lecture_topic', 'course_name', 'created_at', 'updated_at']

    def get_submissions_count(self, obj):
        """Get number of submissions for this homework"""
        return obj.submissions.filter(is_latest=True).count()

    def create(self, validated_data):
        """Create homework assignment"""
        validated_data['lecture'] = self.context['lecture']
        return Homework.objects.create(**validated_data)


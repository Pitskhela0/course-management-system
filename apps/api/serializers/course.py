from rest_framework import serializers
from django.contrib.auth import get_user_model
from apps.courses.models import Course, Lecture, Homework, Enrollment, CourseTeacher

User = get_user_model()


class SimpleCourseSerializer(serializers.ModelSerializer):
    owner_name = serializers.CharField(source='owner.full_name', read_only=True)
    students_count = serializers.SerializerMethodField()
    lectures_count = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = ['id', 'name', 'description', 'owner_name', 'students_count',
                  'lectures_count', 'created_at']
        read_only_fields = ['id', 'owner_name', 'created_at']

    def get_students_count(self, obj):
        return obj.students.count()

    def get_lectures_count(self, obj):
        return obj.lectures.count()

    def create(self, validated_data):
        validated_data['owner'] = self.context['request'].user
        course = Course.objects.create(**validated_data)

        CourseTeacher.objects.create(
            course=course,
            teacher=course.owner,
            can_manage_teachers=True,
            added_by=course.owner
        )

        return course


class SimpleEnrollmentSerializer(serializers.ModelSerializer):
    student_email = serializers.EmailField(write_only=True)
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    student_id = serializers.IntegerField(source='student.id', read_only=True)

    class Meta:
        model = Enrollment
        fields = ['id', 'student_email', 'student_name', 'student_id', 'enrolled_at']
        read_only_fields = ['id', 'student_name', 'student_id', 'enrolled_at']

    def validate_student_email(self, value):
        try:
            student = User.objects.get(email=value)
            if not student.is_student():
                raise serializers.ValidationError("User must be a student")
            return value
        except User.DoesNotExist:
            raise serializers.ValidationError("Student not found with this email")

    def create(self, validated_data):
        email = validated_data.pop('student_email')
        student = User.objects.get(email=email)

        validated_data['student'] = student
        validated_data['course'] = self.context['course']
        validated_data['enrolled_by'] = self.context['request'].user
        return Enrollment.objects.create(**validated_data)


class CourseTeacherSerializer(serializers.ModelSerializer):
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
        try:
            teacher = User.objects.get(email=value)
            if not teacher.is_teacher():
                raise serializers.ValidationError("User must be a teacher")
            return value
        except User.DoesNotExist:
            raise serializers.ValidationError("Teacher not found with this email")

    def create(self, validated_data):
        email = validated_data.pop('teacher_email')
        teacher = User.objects.get(email=email)

        validated_data['teacher'] = teacher
        validated_data['course'] = self.context['course']
        validated_data['added_by'] = self.context['request'].user
        return CourseTeacher.objects.create(**validated_data)


class LectureSerializer(serializers.ModelSerializer):
    homework_count = serializers.SerializerMethodField()
    course_name = serializers.CharField(source='course.name', read_only=True)

    class Meta:
        model = Lecture
        fields = ['id', 'topic', 'sequence_number', 'course_name',
                  'homework_count', 'created_at', 'updated_at', 'starts_at', 'meeting_url']
        read_only_fields = ['id', 'course_name', 'created_at', 'updated_at', 'meeting_url']

    def get_homework_count(self, obj):
        return obj.homework_assignments.count()

    def create(self, validated_data):
        course = self.context['course']
        validated_data['course'] = course

        if not validated_data.get('sequence_number'):
            last_lecture = course.lectures.order_by('-sequence_number').first()
            validated_data['sequence_number'] = (last_lecture.sequence_number + 1) if last_lecture else 1

        return Lecture.objects.create(**validated_data)


class HomeworkSerializer(serializers.ModelSerializer):
    lecture_topic = serializers.CharField(source='lecture.topic', read_only=True)
    course_name = serializers.CharField(source='lecture.course.name', read_only=True)
    submissions_count = serializers.SerializerMethodField()

    class Meta:
        model = Homework
        fields = ['id', 'title', 'description', 'due_date', 'lecture_topic',
                  'course_name', 'submissions_count', 'created_at', 'updated_at']
        read_only_fields = ['id', 'lecture_topic', 'course_name', 'created_at', 'updated_at']

    def get_submissions_count(self, obj):
        return obj.submissions.filter(is_latest=True).count()

    def create(self, validated_data):
        validated_data['lecture'] = self.context['lecture']
        return Homework.objects.create(**validated_data)
from rest_framework import serializers
from apps.submissions.models import HomeworkSubmission, Grade, GradeComment
from apps.files.models import File
from .file import FileUploadSerializer


class HomeworkSubmissionSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    homework_title = serializers.CharField(source='homework.title', read_only=True)
    course_name = serializers.CharField(source='homework.lecture.course.name', read_only=True)

    submission_file = FileUploadSerializer(read_only=True)
    submission_file_id = serializers.IntegerField(write_only=True, required=False)

    has_grade = serializers.SerializerMethodField()
    grade_score = serializers.SerializerMethodField()

    class Meta:
        model = HomeworkSubmission
        fields = [
            'id', 'submission_text', 'submission_file', 'submission_file_id',
            'status', 'submitted_at', 'updated_at', 'student_name',
            'homework_title', 'course_name', 'has_grade', 'grade_score'
        ]
        read_only_fields = ['id', 'status', 'submitted_at', 'updated_at', 'student_name']

    def get_has_grade(self, obj):
        return hasattr(obj, 'grade')

    def get_grade_score(self, obj):
        if hasattr(obj, 'grade'):
            return obj.grade.grade
        return None

    def validate_submission_file_id(self, value):
        if value:
            try:
                file_obj = File.objects.get(id=value)
                if file_obj.uploaded_by != self.context['request'].user:
                    raise serializers.ValidationError("You can only use files you uploaded.")
                return value
            except File.DoesNotExist:
                raise serializers.ValidationError("File not found.")
        return value

    def validate(self, attrs):
        if not attrs.get('submission_text') and not attrs.get('submission_file_id'):
            raise serializers.ValidationError(
                "Please provide either submission text or upload a file."
            )
        return attrs

    def create(self, validated_data):
        file_id = validated_data.pop('submission_file_id', None)
        if file_id:
            validated_data['submission_file_id'] = file_id

        validated_data['homework'] = self.context['homework']
        validated_data['student'] = self.context['request'].user

        HomeworkSubmission.objects.filter(
            homework=validated_data['homework'],
            student=validated_data['student']
        ).update(is_latest=False)

        validated_data['is_latest'] = True
        return HomeworkSubmission.objects.create(**validated_data)


class SubmissionListSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    student_email = serializers.CharField(source='student.email', read_only=True)
    has_file = serializers.SerializerMethodField()
    is_graded = serializers.SerializerMethodField()

    class Meta:
        model = HomeworkSubmission
        fields = [
            'id', 'student_name', 'student_email', 'submission_text',
            'has_file', 'is_graded', 'submitted_at', 'status'
        ]

    def get_has_file(self, obj):
        return obj.submission_file is not None

    def get_is_graded(self, obj):
        return hasattr(obj, 'grade')


class GradeSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='submission.student.full_name', read_only=True)
    homework_title = serializers.CharField(source='submission.homework.title', read_only=True)
    submission_text = serializers.CharField(source='submission.submission_text', read_only=True)
    teacher_name = serializers.CharField(source='teacher.full_name', read_only=True)

    class Meta:
        model = Grade
        fields = [
            'id', 'grade', 'graded_at', 'updated_at',
            'student_name', 'homework_title', 'submission_text', 'teacher_name'
        ]
        read_only_fields = ['id', 'graded_at', 'updated_at', 'teacher_name']

    def validate_grade(self, value):
        if not (0 <= value <= 100):
            raise serializers.ValidationError("Grade must be between 0 and 100")
        return value

    def create(self, validated_data):
        validated_data['submission'] = self.context['submission']
        validated_data['teacher'] = self.context['request'].user
        return Grade.objects.create(**validated_data)


class GradeCommentSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source='author.full_name', read_only=True)
    author_role = serializers.CharField(source='author.role', read_only=True)

    class Meta:
        model = GradeComment
        fields = ['id', 'comment', 'created_at', 'author_name', 'author_role']
        read_only_fields = ['id', 'created_at', 'author_name', 'author_role']

    def create(self, validated_data):
        validated_data['grade'] = self.context['grade']
        validated_data['author'] = self.context['request'].user
        return GradeComment.objects.create(**validated_data)


class StudentGradeViewSerializer(serializers.ModelSerializer):
    homework_title = serializers.CharField(source='submission.homework.title', read_only=True)
    course_name = serializers.CharField(source='submission.homework.lecture.course.name', read_only=True)
    submission_date = serializers.DateTimeField(source='submission.submitted_at', read_only=True)
    teacher_name = serializers.CharField(source='teacher.full_name', read_only=True)
    comments = GradeCommentSerializer(many=True, read_only=True)

    class Meta:
        model = Grade
        fields = [
            'id', 'grade', 'graded_at', 'homework_title', 'course_name',
            'submission_date', 'teacher_name', 'comments'
        ]
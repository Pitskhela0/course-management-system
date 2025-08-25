from rest_framework import serializers
from rest_framework.validators import UniqueValidator
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth import get_user_model

User = get_user_model()


class UserRegistrationSerializer(serializers.ModelSerializer):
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
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError(
                {"password": "Password fields didn't match."}
            )
        return attrs

    def create(self, validated_data):
        validated_data.pop('password_confirm', None)
        user = User.objects.create_user(**validated_data)
        return user


class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.ReadOnlyField()

    class Meta:
        model = User
        fields = ('id', 'email', 'username', 'first_name', 'last_name',
                  'role', 'full_name', 'date_joined')
        read_only_fields = ('id', 'date_joined')


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(required=True, write_only=True)

    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')

        if email and password:
            try:
                user = User.objects.get(email=email)
            except User.DoesNotExist:
                raise serializers.ValidationError(
                    'Invalid email or password.'
                )

            if not user.check_password(password):
                raise serializers.ValidationError(
                    'Invalid email or password.'
                )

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
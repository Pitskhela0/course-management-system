from rest_framework import status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView
from django.contrib.auth import get_user_model
from drf_spectacular.utils import extend_schema

from ..serializers.auth import UserRegistrationSerializer, UserSerializer, LoginSerializer
from ..permissions.base import IsTeacher, IsStudent
from ...courses.tasks import send_email


User = get_user_model()


class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = LoginSerializer
    permission_classes = [permissions.AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data['user']

        refresh = RefreshToken.for_user(user)
        access = refresh.access_token

        return Response({
            'refresh': str(refresh),
            'access': str(access),
            'user': UserSerializer(user).data
        }, status=status.HTTP_200_OK)


@extend_schema(
    request=UserRegistrationSerializer,
    responses={201: UserSerializer},
    description="Register a new user with Teacher or Student role"
)
@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def register_user(request):
    serializer = UserRegistrationSerializer(data=request.data)

    if serializer.is_valid():
        user = serializer.save()

        refresh = RefreshToken.for_user(user)
        access = refresh.access_token

        send_email.delay(
            user.email,
            "Welcome to Course Management",
            "Your account has been created."
        )

        return Response({
            'message': 'User registered successfully',
            'refresh': str(refresh),
            'access': str(access),
            'user': UserSerializer(user).data
        }, status=status.HTTP_201_CREATED)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    request={
        'type': 'object',
        'properties': {
            'refresh': {'type': 'string', 'description': 'Refresh token to blacklist'}
        },
        'required': ['refresh']
    },
    responses={200: {
        'type': 'object',
        'properties': {
            'message': {'type': 'string'}
        }
    }},
    description="Logout user by blacklisting their refresh token"
)
@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def logout_user(request):
    try:
        refresh_token = request.data.get('refresh')

        if not refresh_token:
            return Response(
                {'error': 'Refresh token is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        token = RefreshToken(refresh_token)
        token.blacklist()

        return Response(
            {'message': 'Successfully logged out'},
            status=status.HTTP_200_OK
        )

    except Exception as e:
        return Response(
            {'error': 'Invalid token'},
            status=status.HTTP_400_BAD_REQUEST
        )


@extend_schema(
    responses={200: UserSerializer},
    description="Get current user's profile information"
)
@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def user_profile(request):
    serializer = UserSerializer(request.user)
    return Response(serializer.data)


@extend_schema(
    request=UserSerializer,
    responses={200: UserSerializer},
    description="Update current user's profile information"
)
@api_view(['PUT', 'PATCH'])
@permission_classes([permissions.IsAuthenticated])
def update_profile(request):
    serializer = UserSerializer(
        request.user,
        data=request.data,
        partial=request.method == 'PATCH'
    )

    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    responses={200: {
        'type': 'object',
        'properties': {
            'message': {'type': 'string'},
            'user': {'type': 'string'},
            'role': {'type': 'string'}
        }
    }},
    description="Test endpoint - only teachers can access this"
)
@api_view(['GET'])
@permission_classes([IsTeacher])
def teacher_only_view(request):
    return Response({
        'message': 'Hello Teacher!',
        'user': request.user.email,
        'role': request.user.role
    })


@extend_schema(
    responses={200: {
        'type': 'object',
        'properties': {
            'message': {'type': 'string'},
            'user': {'type': 'string'},
            'role': {'type': 'string'}
        }
    }},
    description="Test endpoint - only students can access this"
)
@api_view(['GET'])
@permission_classes([IsStudent])
def student_only_view(request):
    return Response({
        'message': 'Hello Student!',
        'user': request.user.email,
        'role': request.user.role
    })


@extend_schema(
    responses={200: {
        'type': 'object',
        'properties': {
            'message': {'type': 'string'},
            'user': {'type': 'string'},
            'role': {'type': 'string'},
            'is_teacher': {'type': 'boolean'},
            'is_student': {'type': 'boolean'}
        }
    }},
    description="Test endpoint - any authenticated user can access this"
)
@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def all_users_view(request):
    return Response({
        'message': f'Hello {request.user.role}!',
        'user': request.user.email,
        'role': request.user.role,
        'is_teacher': request.user.is_teacher(),
        'is_student': request.user.is_student()
    })

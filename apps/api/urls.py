from django.urls import path, include
from rest_framework_simplejwt.views import TokenRefreshView
from rest_framework.decorators import permission_classes
from rest_framework import permissions
from . import views


# Create a permission-decorated refresh view
@permission_classes([permissions.AllowAny])
class CustomTokenRefreshView(TokenRefreshView):
    """Allow anyone to refresh tokens"""
    pass


# Authentication URLs
auth_urlpatterns = [
    path('register/', views.register_user, name='register'),
    path('login/', views.CustomTokenObtainPairView.as_view(), name='login'),
    path('logout/', views.logout_user, name='logout'),
    path('refresh/', CustomTokenRefreshView.as_view(), name='token_refresh'),
    path('profile/', views.user_profile, name='user_profile'),
    path('profile/update/', views.update_profile, name='update_profile'),
]

# Main API URL patterns
urlpatterns = [
    path('auth/', include(auth_urlpatterns)),
    # Course URLs will be added tomorrow (Day 3)
    # Submission URLs will be added on Day 4
]

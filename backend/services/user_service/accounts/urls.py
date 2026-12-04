from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import (
    CustomLoginView,
    RegisterView,
    ProfileView,
    UserListView,
    AdminUserVerifyView,
    VerifyTokenView,
    AuthRootView
)

urlpatterns = [
    path('', AuthRootView.as_view(), name='auth_root'),
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', CustomLoginView.as_view(), name='login'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('profile/', ProfileView.as_view(), name='profile'),
    path('users/', UserListView.as_view(), name='user_list'),
    path('users/<int:pk>/verify/', AdminUserVerifyView.as_view(), name='admin_user_verify'),
    path('verify/', VerifyTokenView.as_view(), name='verify_token'),
]

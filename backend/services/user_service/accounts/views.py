import os
import requests
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView
from django.contrib.auth import get_user_model
from django.db.models import Q
from .serializers import (
    CustomTokenObtainPairSerializer,
    UserRegistrationSerializer,
    UserProfileSerializer
)

User = get_user_model()


def is_admin_user(user):
    return bool(
        user
        and user.is_authenticated
        and (getattr(user, 'role', None) == 'admin' or user.is_staff or user.is_superuser)
    )


class CustomLoginView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserRegistrationSerializer
    permission_classes = [permissions.AllowAny]


class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class UserListView(generics.ListAPIView):
    """Permet de lister les utilisateurs par rôle (les médecins non approuvés sont masqués aux patients/public)"""
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        queryset = User.objects.all()
        role = self.request.query_params.get('role', None)
        status_filter = self.request.query_params.get('verification_status', None)
        admin_caller = is_admin_user(self.request.user)

        if role:
            queryset = queryset.filter(role=role)

        if admin_caller:
            if status_filter:
                queryset = queryset.filter(verification_status=status_filter)
        else:
            # Ne jamais exposer les médecins pending ou rejected dans les listes publiques/patients
            if role == 'doctor':
                queryset = queryset.filter(verification_status='verified')
            else:
                queryset = queryset.filter(
                    Q(role='doctor', verification_status='verified') | ~Q(role='doctor')
                )

        return queryset


class AdminUserVerifyView(APIView):
    """Validation ou refus d'un compte médecin par l'administrateur"""
    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, pk):
        if not is_admin_user(request.user):
            return Response({'detail': 'Accès réservé aux administrateurs.'}, status=status.HTTP_403_FORBIDDEN)

        try:
            target_user = User.objects.get(pk=pk)
        except User.DoesNotExist:
            return Response({'error': 'Utilisateur introuvable.'}, status=status.HTTP_404_NOT_FOUND)

        new_status = request.data.get('verification_status')
        valid_statuses = dict(User.VERIFICATION_STATUS_CHOICES)
        if new_status not in valid_statuses:
            return Response(
                {'error': 'Statut invalide. Valeurs autorisées : pending, verified, rejected.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        target_user.verification_status = new_status
        target_user.save(update_fields=['verification_status', 'updated_at'])

        # Synchroniser avec doctor_service si configuré et joignable
        doctor_service_url = os.environ.get('DOCTOR_SERVICE_URL')
        if doctor_service_url and target_user.role == 'doctor' and request.META.get('HTTP_AUTHORIZATION'):
            try:
                requests.patch(
                    f"{doctor_service_url.rstrip('/')}/api/v1/doctors/by-user/{target_user.id}/verify/",
                    json={'verification_status': new_status},
                    headers={'Authorization': request.META['HTTP_AUTHORIZATION']},
                    timeout=1.5,
                )
            except Exception:
                pass

        return Response(UserProfileSerializer(target_user).data, status=status.HTTP_200_OK)


class VerifyTokenView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response({
            "valid": True,
            "user_id": request.user.id,
            "username": request.user.username,
            "role": request.user.role,
            "verification_status": request.user.verification_status,
        }, status=status.HTTP_200_OK)

class AuthRootView(APIView):
    """Index interactif de l'API User & Auth Service"""
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        return Response({
            "service": "MEDOC - User & Auth Service (Microservice 1)",
            "port": 8001,
            "status": "online",
            "description": "Gestion des utilisateurs, authentification JWT et comptes praticiens/patients",
            "endpoints": {
                "register": "/api/v1/auth/register/",
                "login": "/api/v1/auth/login/",
                "profile": "/api/v1/auth/profile/",
                "users": "/api/v1/auth/users/",
                "token_refresh": "/api/v1/auth/token/refresh/",
                "verify": "/api/v1/auth/verify/",
                "admin": "/django-admin/",
                "frontend_portal": "/"
            }
        })

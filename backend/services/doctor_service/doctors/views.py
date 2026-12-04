import os
import requests
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db import models
from django.utils import timezone
from .models import DoctorProfile
from .serializers import DoctorProfileSerializer


def is_admin_request(request):
    """Vérifie si la requête provient d'un administrateur authentifié."""
    if not request.user or not request.user.is_authenticated:
        return False
    token_payload = getattr(request.auth, 'payload', {}) or {}
    return (
        token_payload.get('role') == 'admin'
        or getattr(request.user, 'role', None) == 'admin'
        or getattr(request.user, 'is_staff', False)
        or getattr(request.user, 'is_superuser', False)
    )


class DoctorListView(generics.ListAPIView):
    """Recherche & annuaire public des praticiens approuvés pour les patients"""
    serializer_class = DoctorProfileSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        queryset = DoctorProfile.objects.filter(verification_status='verified').order_by('-rating')
        specialty = self.request.query_params.get('specialty', None)
        wilaya = self.request.query_params.get('wilaya', None)
        teleconsult = self.request.query_params.get('teleconsultation', None)
        q = self.request.query_params.get('q', None)

        if specialty:
            queryset = queryset.filter(specialty__icontains=specialty)
        if wilaya:
            queryset = queryset.filter(wilaya__icontains=wilaya)
        if teleconsult is not None and teleconsult.lower() == 'true':
            queryset = queryset.filter(teleconsultation_enabled=True)
        if q:
            queryset = queryset.filter(
                models.Q(first_name__icontains=q) |
                models.Q(last_name__icontains=q) |
                models.Q(specialty__icontains=q) |
                models.Q(cabinet_name__icontains=q) |
                models.Q(city__icontains=q)
            )
        return queryset


class DoctorDetailView(generics.RetrieveAPIView):
    queryset = DoctorProfile.objects.filter(verification_status='verified')
    serializer_class = DoctorProfileSerializer
    permission_classes = [permissions.AllowAny]


class DoctorProfileManageView(APIView):
    """Mise à jour ou création du profil praticien (authentifié)"""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user_id = getattr(request.user, 'id', None) or getattr(request.user, 'pk', None)
        token_payload = getattr(request.auth, 'payload', {}) or {}
        profile, _ = DoctorProfile.objects.get_or_create(
            user_id=user_id,
            defaults={
                'first_name': token_payload.get('first_name') or getattr(request.user, 'first_name', None) or '',
                'last_name': token_payload.get('last_name') or getattr(request.user, 'last_name', None) or '',
                'email': token_payload.get('email') or getattr(request.user, 'email', None) or '',
                'verification_status': 'pending',
            }
        )
        serializer = DoctorProfileSerializer(profile)
        return Response(serializer.data)

    def put(self, request):
        user_id = getattr(request.user, 'id', None) or getattr(request.user, 'pk', None)
        profile, _ = DoctorProfile.objects.get_or_create(
            user_id=user_id,
            defaults={'verification_status': 'pending'}
        )
        serializer = DoctorProfileSerializer(profile, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class AdminDoctorListView(generics.ListAPIView):
    """Liste complète des médecins (pending, verified, rejected) réservée à l'administrateur"""
    serializer_class = DoctorProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def list(self, request, *args, **kwargs):
        if not is_admin_request(request):
            return Response({'detail': 'Accès réservé aux administrateurs.'}, status=status.HTTP_403_FORBIDDEN)
        return super().list(request, *args, **kwargs)

    def get_queryset(self):
        queryset = DoctorProfile.objects.all().order_by('-created_at')
        status_filter = self.request.query_params.get('status', None)
        if status_filter and status_filter != 'all':
            queryset = queryset.filter(verification_status=status_filter)
        return queryset


class AdminDoctorVerifyView(APIView):
    """Validation ou refus d'un médecin par l'administrateur"""
    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, pk=None, user_id=None):
        if not is_admin_request(request):
            return Response({'detail': 'Accès réservé aux administrateurs.'}, status=status.HTTP_403_FORBIDDEN)

        new_status = request.data.get('verification_status')
        valid_statuses = dict(DoctorProfile.VERIFICATION_STATUS_CHOICES)
        if new_status not in valid_statuses:
            return Response(
                {'error': 'Statut invalide. Valeurs autorisées : pending, verified, rejected.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if user_id is not None:
            profile, _ = DoctorProfile.objects.get_or_create(
                user_id=user_id,
                defaults={'first_name': '', 'last_name': '', 'verification_status': new_status}
            )
        else:
            try:
                profile = DoctorProfile.objects.get(pk=pk)
            except DoctorProfile.DoesNotExist:
                return Response({'error': 'Praticien introuvable.'}, status=status.HTTP_404_NOT_FOUND)

        profile.verification_status = new_status
        profile.verified_at = timezone.now() if new_status == 'verified' else None
        profile.save(update_fields=['verification_status', 'verified_at', 'updated_at'])

        # Synchronisation optionnelle avec user_service si joignable
        user_service_url = os.environ.get('USER_SERVICE_URL')
        if user_service_url and request.META.get('HTTP_AUTHORIZATION'):
            try:
                requests.patch(
                    f"{user_service_url.rstrip('/')}/api/v1/auth/users/{profile.user_id}/verify/",
                    json={'verification_status': new_status},
                    headers={'Authorization': request.META['HTTP_AUTHORIZATION']},
                    timeout=1.5,
                )
            except Exception:
                pass

        return Response(DoctorProfileSerializer(profile).data, status=status.HTTP_200_OK)

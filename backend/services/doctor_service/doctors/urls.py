from django.urls import path
from .views import (
    DoctorListView,
    DoctorDetailView,
    DoctorProfileManageView,
    AdminDoctorListView,
    AdminDoctorVerifyView,
)

urlpatterns = [
    path('', DoctorListView.as_view(), name='doctor_list'),
    path('profile/', DoctorProfileManageView.as_view(), name='doctor_profile_manage'),
    path('admin/', AdminDoctorListView.as_view(), name='admin_doctor_list'),
    path('by-user/<int:user_id>/verify/', AdminDoctorVerifyView.as_view(), name='admin_doctor_verify_by_user'),
    path('<int:pk>/verify/', AdminDoctorVerifyView.as_view(), name='admin_doctor_verify'),
    path('<int:pk>/', DoctorDetailView.as_view(), name='doctor_detail'),
]

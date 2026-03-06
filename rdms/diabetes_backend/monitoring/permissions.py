from rest_framework.permissions import BasePermission


class IsDoctor(BasePermission):
    """Allow access only to users with role='doctor'."""

    message = 'Only doctors can access this resource.'

    def has_permission(self, request, view):
        return bool(
            request.user and
            request.user.is_authenticated and
            request.user.role == 'doctor'
        )


class IsPatient(BasePermission):
    """Allow access only to users with role='patient'."""

    message = 'Only patients can access this resource.'

    def has_permission(self, request, view):
        return bool(
            request.user and
            request.user.is_authenticated and
            request.user.role == 'patient'
        )


class IsPatientOrDoctor(BasePermission):
    """Allow access to both patients and doctors."""

    def has_permission(self, request, view):
        return bool(
            request.user and
            request.user.is_authenticated and
            request.user.role in ['patient', 'doctor']
        )

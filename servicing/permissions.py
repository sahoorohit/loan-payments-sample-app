from rest_framework.permissions import BasePermission


class IsStaffForCreate(BasePermission):

    def has_permission(self, request, view):
        if view.action == "create":
            return request.user.is_staff
        return True

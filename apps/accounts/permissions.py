"""Permission helpers for accounts."""

from rest_framework.permissions import BasePermission


class IsOwner(BasePermission):
    """Object-level permission: only the owner may access."""

    def has_object_permission(self, request, view, obj):
        owner = getattr(obj, "user", None) or obj
        return owner == request.user

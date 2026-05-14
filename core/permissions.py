import functools
from rest_framework.response import Response


def check_permission(user, element_name: str, permission_type: str) -> bool:
    """
    Return True if the user holds any role that grants
    <permission_type>_permission=True on the named business element.

    Valid permission_type values:
        read, read_all, create, update, update_all, delete, delete_all
    """
    from apps.access_control.models import AccessRoleRule, UserRole

    role_ids = UserRole.objects.filter(user=user).values_list("role_id", flat=True)
    field = f"{permission_type}_permission"
    return AccessRoleRule.objects.filter(
        role_id__in=role_ids,
        element__name=element_name,
        **{field: True},
    ).exists()


def require_auth(view_func):
    """Decorator: returns 401 if the request carries no valid token."""
    @functools.wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if request.user is None:
            return Response({"error": "Authentication required."}, status=401)
        return view_func(request, *args, **kwargs)
    return wrapper


def require_permission(element_name: str, permission_type: str):
    """
    Decorator factory: returns 401 when unauthenticated,
    403 when authenticated but lacking the required permission.
    """
    def decorator(view_func):
        @functools.wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if request.user is None:
                return Response({"error": "Authentication required."}, status=401)
            if not check_permission(request.user, element_name, permission_type):
                return Response(
                    {"error": "Forbidden. You do not have permission to perform this action."},
                    status=403,
                )
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def admin_required(view_func):
    """Decorator: restricts the view to users with the 'admin' role."""
    @functools.wraps(view_func)
    def wrapper(request, *args, **kwargs):
        from apps.access_control.models import UserRole

        if request.user is None:
            return Response({"error": "Authentication required."}, status=401)
        is_admin = UserRole.objects.filter(
            user=request.user, role__name="admin"
        ).exists()
        if not is_admin:
            return Response(
                {"error": "Forbidden. Admin role required."}, status=403
            )
        return view_func(request, *args, **kwargs)
    return wrapper

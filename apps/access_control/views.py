from rest_framework.decorators import api_view
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema

from apps.access_control.models import Role, BusinessElement, AccessRoleRule, UserRole
from apps.access_control.serializers import (
    RoleSerializer,
    BusinessElementSerializer,
    AccessRoleRuleSerializer,
    UserRoleSerializer,
)
from core.permissions import admin_required


# ─── Roles ────────────────────────────────────────────────────────────────────

@extend_schema(tags=["Access Control"], summary="List or create roles (admin only)")
@api_view(["GET", "POST"])
@admin_required
def roles_list(request):
    if request.method == "GET":
        return Response(RoleSerializer(Role.objects.all(), many=True).data)

    serializer = RoleSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=400)
    return Response(RoleSerializer(serializer.save()).data, status=201)


@extend_schema(tags=["Access Control"], summary="Retrieve, update or delete a role (admin only)")
@api_view(["GET", "PUT", "DELETE"])
@admin_required
def role_detail(request, pk):
    try:
        role = Role.objects.get(pk=pk)
    except Role.DoesNotExist:
        return Response({"error": "Role not found."}, status=404)

    if request.method == "GET":
        return Response(RoleSerializer(role).data)

    if request.method == "PUT":
        serializer = RoleSerializer(role, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)
        return Response(RoleSerializer(serializer.save()).data)

    role.delete()
    return Response(status=204)


# ─── Business Elements ────────────────────────────────────────────────────────

@extend_schema(tags=["Access Control"], summary="List or create business elements (admin only)")
@api_view(["GET", "POST"])
@admin_required
def elements_list(request):
    if request.method == "GET":
        return Response(
            BusinessElementSerializer(BusinessElement.objects.all(), many=True).data
        )
    serializer = BusinessElementSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=400)
    return Response(BusinessElementSerializer(serializer.save()).data, status=201)


@extend_schema(tags=["Access Control"], summary="Retrieve, update or delete a business element (admin only)")
@api_view(["GET", "PUT", "DELETE"])
@admin_required
def element_detail(request, pk):
    try:
        element = BusinessElement.objects.get(pk=pk)
    except BusinessElement.DoesNotExist:
        return Response({"error": "Business element not found."}, status=404)

    if request.method == "GET":
        return Response(BusinessElementSerializer(element).data)

    if request.method == "PUT":
        serializer = BusinessElementSerializer(element, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)
        return Response(BusinessElementSerializer(serializer.save()).data)

    element.delete()
    return Response(status=204)


# ─── Access Rules ─────────────────────────────────────────────────────────────

@extend_schema(tags=["Access Control"], summary="List or create access rules (admin only)", description="Each rule defines what a role can do with a business element. All permission fields are boolean.")
@api_view(["GET", "POST"])
@admin_required
def rules_list(request):
    if request.method == "GET":
        qs = AccessRoleRule.objects.select_related("role", "element").all()
        return Response(AccessRoleRuleSerializer(qs, many=True).data)

    serializer = AccessRoleRuleSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=400)
    return Response(AccessRoleRuleSerializer(serializer.save()).data, status=201)


@extend_schema(tags=["Access Control"], summary="Retrieve, update or delete an access rule (admin only)")
@api_view(["GET", "PUT", "DELETE"])
@admin_required
def rule_detail(request, pk):
    try:
        rule = AccessRoleRule.objects.select_related("role", "element").get(pk=pk)
    except AccessRoleRule.DoesNotExist:
        return Response({"error": "Access rule not found."}, status=404)

    if request.method == "GET":
        return Response(AccessRoleRuleSerializer(rule).data)

    if request.method == "PUT":
        serializer = AccessRoleRuleSerializer(rule, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)
        return Response(AccessRoleRuleSerializer(serializer.save()).data)

    rule.delete()
    return Response(status=204)


# ─── User ↔ Role Assignments ──────────────────────────────────────────────────

@extend_schema(tags=["Access Control"], summary="List or assign user roles (admin only)")
@api_view(["GET", "POST"])
@admin_required
def user_roles_list(request):
    if request.method == "GET":
        qs = UserRole.objects.select_related("user", "role").all()
        return Response(UserRoleSerializer(qs, many=True).data)

    serializer = UserRoleSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=400)
    return Response(UserRoleSerializer(serializer.save()).data, status=201)


@extend_schema(tags=["Access Control"], summary="Retrieve or revoke a user role assignment (admin only)")
@api_view(["GET", "DELETE"])
@admin_required
def user_role_detail(request, pk):
    try:
        user_role = UserRole.objects.select_related("user", "role").get(pk=pk)
    except UserRole.DoesNotExist:
        return Response({"error": "User role assignment not found."}, status=404)

    if request.method == "GET":
        return Response(UserRoleSerializer(user_role).data)

    user_role.delete()
    return Response(status=204)

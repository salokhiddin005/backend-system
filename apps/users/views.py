import jwt
import datetime
from django.conf import settings
from django.utils import timezone
from rest_framework.decorators import api_view
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, OpenApiExample

from apps.users.models import User
from apps.users.serializers import (
    RegisterSerializer,
    LoginSerializer,
    UserProfileSerializer,
    UpdateProfileSerializer,
)
from apps.access_control.models import TokenBlacklist, UserRole, Role
from core.permissions import require_auth


def _generate_token(user: User) -> str:
    payload = {
        "user_id": user.id,
        "email": user.email,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(
            hours=settings.JWT_EXPIRATION_HOURS
        ),
        "iat": datetime.datetime.utcnow(),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")


def _blacklist_token(user: User) -> None:
    token = getattr(user, "_jwt_token", None)
    if not token:
        return
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        exp = datetime.datetime.utcfromtimestamp(payload["exp"]).replace(
            tzinfo=timezone.utc
        )
        TokenBlacklist.objects.get_or_create(
            token=token, defaults={"expires_at": exp}
        )
    except jwt.InvalidTokenError:
        pass


@extend_schema(
    tags=["Authentication"],
    summary="Register a new user",
    description="Creates a new account. Returns a JWT token on success. The 'user' role is assigned automatically.",
    request=RegisterSerializer,
    examples=[
        OpenApiExample(
            "Example registration",
            value={
                "first_name": "John",
                "last_name": "Doe",
                "patronymic": "Johnovich",
                "email": "john@example.com",
                "password": "John1234!",
                "password_confirm": "John1234!",
            },
            request_only=True,
        )
    ],
)
@api_view(["POST"])
def register(request):
    serializer = RegisterSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=400)

    user = serializer.save()

    try:
        default_role = Role.objects.get(name="user")
        UserRole.objects.create(user=user, role=default_role)
    except Role.DoesNotExist:
        pass

    token = _generate_token(user)
    return Response(
        {
            "message": "Registration successful.",
            "token": token,
            "user": UserProfileSerializer(user).data,
        },
        status=201,
    )


@extend_schema(
    tags=["Authentication"],
    summary="Login",
    description="Authenticate with email and password. Returns a JWT token to use in the Authorization header as: `Bearer <token>`",
    request=LoginSerializer,
    examples=[
        OpenApiExample(
            "Admin login",
            value={"email": "admin@example.com", "password": "Admin1234!"},
            request_only=True,
        ),
        OpenApiExample(
            "Manager login",
            value={"email": "manager@example.com", "password": "Manager1234!"},
            request_only=True,
        ),
        OpenApiExample(
            "Regular user login",
            value={"email": "user@example.com", "password": "User1234!"},
            request_only=True,
        ),
        OpenApiExample(
            "Guest login",
            value={"email": "guest@example.com", "password": "Guest1234!"},
            request_only=True,
        ),
    ],
)
@api_view(["POST"])
def login(request):
    serializer = LoginSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=400)

    email = serializer.validated_data["email"].lower()
    password = serializer.validated_data["password"]

    try:
        user = User.objects.get(email=email)
    except User.DoesNotExist:
        return Response({"error": "Invalid credentials."}, status=401)

    if not user.is_active:
        return Response({"error": "This account has been deactivated."}, status=401)

    if not user.check_password(password):
        return Response({"error": "Invalid credentials."}, status=401)

    token = _generate_token(user)
    return Response(
        {
            "message": "Login successful.",
            "token": token,
            "user": UserProfileSerializer(user).data,
        }
    )


@extend_schema(
    tags=["Authentication"],
    summary="Logout",
    description="Invalidates the current JWT token by adding it to the blacklist. Requires Authorization header.",
)
@api_view(["POST"])
@require_auth
def logout(request):
    _blacklist_token(request.user)
    return Response({"message": "Logged out successfully."})


@extend_schema(
    tags=["Authentication"],
    summary="View or update profile",
    description="GET returns the current user's profile. PATCH updates name or password. Requires Authorization header.",
)
@api_view(["GET", "PATCH"])
@require_auth
def profile(request):
    if request.method == "GET":
        return Response(UserProfileSerializer(request.user).data)

    serializer = UpdateProfileSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=400)

    data = serializer.validated_data
    user = request.user

    for field in ("first_name", "last_name", "patronymic"):
        if field in data:
            setattr(user, field, data[field])

    if "password" in data:
        user.set_password(data["password"])

    user.save()
    return Response(
        {
            "message": "Profile updated successfully.",
            "user": UserProfileSerializer(user).data,
        }
    )


@extend_schema(
    tags=["Authentication"],
    summary="Delete account",
    description="Soft-deletes the account (sets is_active=False). The user is logged out and can no longer login. Data remains in the database.",
)
@api_view(["DELETE"])
@require_auth
def delete_account(request):
    user = request.user
    user.is_active = False
    user.save()
    _blacklist_token(user)
    return Response({"message": "Account deleted successfully."})

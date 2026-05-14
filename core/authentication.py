import jwt
import datetime
from django.conf import settings
from rest_framework.authentication import BaseAuthentication


class JWTAuthenticationMiddleware:
    """
    Django middleware that reads the Authorization: Bearer <token> header,
    validates the JWT, and sets request.user on every incoming request.
    Sets request.user = None when the token is absent, invalid, or blacklisted.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.user = None
        auth_header = request.META.get("HTTP_AUTHORIZATION", "")
        if auth_header.startswith("Bearer "):
            token = auth_header.split(" ", 1)[1].strip()
            request.user = self._authenticate(request, token)
        return self.get_response(request)

    def _authenticate(self, request, token):
        # Lazy imports avoid app-not-ready errors during startup
        from apps.users.models import User
        from apps.access_control.models import TokenBlacklist

        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None

        if TokenBlacklist.objects.filter(token=token).exists():
            return None

        try:
            user = User.objects.get(id=payload["user_id"], is_active=True)
            # Attach token to user so logout/delete can blacklist it
            user._jwt_token = token
            user._jwt_payload = payload
            return user
        except User.DoesNotExist:
            return None


class MiddlewareAuthentication(BaseAuthentication):
    """
    DRF authentication backend that reads the user already set by
    JWTAuthenticationMiddleware from the underlying Django request.
    This bridges our custom Django middleware with DRF's request.user.
    """

    def authenticate(self, request):
        user = getattr(request._request, "user", None)
        if user is not None:
            return (user, None)
        return None

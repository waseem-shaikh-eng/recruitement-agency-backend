from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.exceptions import PermissionDenied, NotAcceptable
from rest_framework_simplejwt.exceptions import AuthenticationFailed

from Authentication.models import BlacklistedToken, UserSession


class JwtCustomAuthentication(JWTAuthentication):

    def authenticate(self, request):
        user_auth_tuple = super().authenticate(request)
        if user_auth_tuple is None:
            return
        (user, token) = user_auth_tuple
        if not user.is_email_verified:
            raise PermissionDenied({'message': f'Email is not verified, verify it first', 'email': user.email})

        jti = token.get("jti")

        if not UserSession.objects.filter(current_jti=jti, user=user).exists():
            raise NotAcceptable("Access token has been revoked.")

        return user, token


class JwtDesktopAuthentication(JWTAuthentication):

    def authenticate(self, request):
        user_auth_tuple = super().authenticate(request)
        if user_auth_tuple is None:
            return
        (user, token) = user_auth_tuple
        if not user.is_email_verified:
            raise PermissionDenied({'message': f'Email is not verified, verify it first', 'email': user.email})

        return user, token

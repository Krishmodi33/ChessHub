from functools import wraps

import jwt
from django.conf import settings
from django.contrib.auth.models import User
from django.http import JsonResponse


def jwt_required(view_func):
    """
    Authenticates the request using a `Bearer <token>` Authorization
    header instead of the session cookie, and sets request.user to the
    token's owner. Tokens are issued by users.views.obtain_jwt_token.
    """

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        auth_header = request.headers.get('Authorization', '')

        if not auth_header.startswith('Bearer '):
            return JsonResponse(
                {'detail': 'Authentication credentials were not provided.'},
                status=401
            )

        token = auth_header[len('Bearer '):].strip()

        try:
            payload = jwt.decode(
                token,
                settings.JWT_SECRET_KEY,
                algorithms=[settings.JWT_ALGORITHM]
            )
        except jwt.ExpiredSignatureError:
            return JsonResponse({'detail': 'Token has expired.'}, status=401)
        except jwt.InvalidTokenError:
            return JsonResponse({'detail': 'Invalid token.'}, status=401)

        try:
            user = User.objects.get(id=payload.get('user_id'))
        except User.DoesNotExist:
            return JsonResponse({'detail': 'User not found.'}, status=401)

        request.user = user

        return view_func(request, *args, **kwargs)

    return wrapper

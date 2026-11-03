import jwt
from django.conf import settings
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from .models import User


class JWTAuthentication(BaseAuthentication):
    keyword = 'Bearer'

    def authenticate(self, request):
        auth_header = request.headers.get('Authorization')

        
        if not auth_header:
            return None

        
        parts = auth_header.split()
        if len(parts) != 2 or parts[0] != self.keyword:
            raise AuthenticationFailed(
                'Λανθασμένη μορφή. Αναμένεται: Authorization: Bearer <token>'
            )

        token = parts[1]

        
        try:
            payload = jwt.decode(
                token, settings.SECRET_KEY, algorithms=['HS256']
            )
        except jwt.ExpiredSignatureError:
            raise AuthenticationFailed('Το token έληξε. Κάνε ξανά login.')
        except jwt.InvalidTokenError:
            raise AuthenticationFailed('Μη έγκυρο token.')

        
        try:
            user = User.objects.get(id=payload['id'])
        except User.DoesNotExist:
            raise AuthenticationFailed('Ο χρήστης δεν υπάρχει.')

        
        return (user, token)
from rest_framework.permissions import BasePermission


class IsAdmin(BasePermission):
    message = 'Απαιτούνται δικαιώματα διαχειριστή.'

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'admin'


class IsTeacher(BasePermission):
    message = 'Μόνο καθηγητές έχουν πρόσβαση.'

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'teacher'


class IsStudent(BasePermission):
    message = 'Μόνο μαθητές έχουν πρόσβαση.'

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'student'
    
class IsOwner(BasePermission):
    message = 'Μπορείτε να διαχειριστείτε μόνο τις δικές σας ερωτήσεις.'

    def has_object_permission(self, request, view, obj):
        return obj.created_by == request.user
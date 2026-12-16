from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsStaffOrReadOnly(BasePermission):
    """Autenticado pode ler; apenas staff pode criar, editar ou excluir.

    - Sem token válido  -> 401 (NotAuthenticated)
    - Autenticado sem permissão de escrita -> 403
    """

    message = "Você não tem permissão para modificar este recurso."

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False
        if request.method in SAFE_METHODS:
            return True
        return bool(user.is_staff)

from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend


class EmailOuUsuarioBackend(ModelBackend):
    """Login com e-mail (padrão do sistema) ou com nome de usuário (usado no /admin)."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        Usuario = get_user_model()
        if username is None:
            username = kwargs.get(Usuario.USERNAME_FIELD)
        if not username or password is None:
            return None

        identificador = username.strip()
        usuario = Usuario.objects.filter(username__iexact=identificador).first()
        if usuario is None:
            candidatos = list(Usuario.objects.filter(email__iexact=identificador)[:2])
            usuario = candidatos[0] if len(candidatos) == 1 else None  # e-mail ambíguo: não arrisca

        if usuario is None:
            Usuario().set_password(password)  # gasta o mesmo tempo, para não revelar se o usuário existe
            return None
        if usuario.check_password(password) and self.user_can_authenticate(usuario):
            return usuario
        return None

# store/decorators.py
from django.shortcuts import redirect
from django.contrib import messages
from functools import wraps

def rol_requerido(*roles_permitidos):
    """
    Decorador para verificar que el usuario tenga uno de los roles permitidos
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.warning(request, 'Debes iniciar sesión para acceder a esta página.')
                return redirect('store:login')
            
            if request.user.rol not in roles_permitidos:
                messages.error(request, 'No tienes permiso para acceder a esta página.')
                return redirect('store:home')
            
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator
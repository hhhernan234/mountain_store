# store/context_processors.py
from .models import Carrito

def carrito_context(request):
    """
    Context processor para mostrar el carrito en todas las páginas
    """
    cantidad_items = 0
    
    if request.user.is_authenticated:
        # Usuario logueado: buscar su carrito
        try:
            carrito = Carrito.objects.get(usuario=request.user)
            cantidad_items = sum(item.cantidad for item in carrito.items.all())
        except Carrito.DoesNotExist:
            cantidad_items = 0
    elif 'carrito_session' in request.session:
        # Usuario anónimo: buscar carrito de sesión
        try:
            carrito = Carrito.objects.get(session_key=request.session['carrito_session'])
            cantidad_items = sum(item.cantidad for item in carrito.items.all())
        except Carrito.DoesNotExist:
            cantidad_items = 0
    
    return {
        'carrito_cantidad': cantidad_items
    }
# store/context_processors.py
from .models import Carrito, ItemCarrito

def carrito_context(request):
    """
    Context processor para mostrar el carrito en todas las páginas
    """
    carrito = None
    cantidad_items = 0
    
    if request.user.is_authenticated:
        carrito, created = Carrito.objects.get_or_create(usuario=request.user)
    elif 'carrito_session' in request.session:
        try:
            carrito = Carrito.objects.get(session_key=request.session['carrito_session'])
        except Carrito.DoesNotExist:
            pass
    
    if carrito:
        cantidad_items = sum(item.cantidad for item in carrito.items.all())
    
    return {
        'carrito_cantidad': cantidad_items
    }
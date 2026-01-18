# store/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum, Q
from django.utils import timezone
from decimal import Decimal
from .models import (
    Producto, Categoria, Carrito, ItemCarrito, OrdenPedido, 
    ItemOrden, OrdenCompra, OrdenDespacho, MovimientoFinanciero, Devolucion
)
from .forms import RegistroForm, LoginForm, CheckoutForm, OrdenDespachoForm
from .decorators import rol_requerido

# ============= VISTAS PÚBLICAS =============

def home(request):
    """Página principal con productos destacados"""
    productos_destacados = Producto.objects.filter(activo=True)[:6]
    categorias = Categoria.objects.all()
    return render(request, 'store/home.html', {
        'productos': productos_destacados,
        'categorias': categorias
    })

def producto_lista(request):
    """Lista de todos los productos"""
    productos = Producto.objects.filter(activo=True)
    categoria_id = request.GET.get('categoria')
    busqueda = request.GET.get('q')
    
    if categoria_id:
        productos = productos.filter(categoria_id=categoria_id)
    
    if busqueda:
        productos = productos.filter(
            Q(nombre__icontains=busqueda) | 
            Q(descripcion__icontains=busqueda)
        )
    
    categorias = Categoria.objects.all()
    return render(request, 'store/producto_lista.html', {
        'productos': productos,
        'categorias': categorias
    })

def producto_detalle(request, pk):
    """Detalle de un producto"""
    producto = get_object_or_404(Producto, pk=pk, activo=True)
    productos_relacionados = Producto.objects.filter(
        categoria=producto.categoria, 
        activo=True
    ).exclude(pk=pk)[:4]
    
    return render(request, 'store/producto_detalle.html', {
        'producto': producto,
        'productos_relacionados': productos_relacionados
    })

# ============= AUTENTICACIÓN =============

def login_view(request):
    """Login de usuarios"""
    if request.user.is_authenticated:
        return redirect('store:home')
    
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                
                # Transferir carrito de sesión a usuario
                if 'carrito_session' in request.session:
                    try:
                        carrito_temp = Carrito.objects.get(session_key=request.session['carrito_session'])
                        carrito_user, created = Carrito.objects.get_or_create(usuario=user)
                        
                        # Transferir items
                        for item in carrito_temp.items.all():
                            item_existente = carrito_user.items.filter(producto=item.producto).first()
                            if item_existente:
                                item_existente.cantidad += item.cantidad
                                item_existente.save()
                            else:
                                item.carrito = carrito_user
                                item.save()
                        
                        carrito_temp.delete()
                        del request.session['carrito_session']
                    except Carrito.DoesNotExist:
                        pass
                
                messages.success(request, f'¡Bienvenido {user.first_name or user.username}!')
                next_url = request.GET.get('next', 'store:home')
                return redirect(next_url)
    else:
        form = LoginForm()
    
    return render(request, 'store/login.html', {'form': form})

def logout_view(request):
    """Cerrar sesión"""
    logout(request)
    messages.success(request, 'Sesión cerrada exitosamente.')
    return redirect('store:home')

def registro(request):
    """Registro de nuevos usuarios"""
    if request.user.is_authenticated:
        return redirect('store:home')
    
    if request.method == 'POST':
        form = RegistroForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.rol = 'cliente'  # Por defecto es cliente
            user.save()
            login(request, user)
            messages.success(request, '¡Cuenta creada exitosamente!')
            return redirect('store:home')
    else:
        form = RegistroForm()
    
    return render(request, 'store/registro.html', {'form': form})

# ============= CARRITO =============

def get_carrito(request):
    """Obtener o crear carrito del usuario o sesión"""
    if request.user.is_authenticated:
        carrito, created = Carrito.objects.get_or_create(usuario=request.user)
    else:
        if 'carrito_session' not in request.session:
            carrito = Carrito.objects.create()
            request.session['carrito_session'] = carrito.session_key = str(carrito.id)
            carrito.save()
        else:
            carrito, created = Carrito.objects.get_or_create(
                session_key=request.session['carrito_session']
            )
    return carrito

def carrito_detalle(request):
    """Ver carrito de compras"""
    carrito = get_carrito(request)
    items = carrito.items.all()
    total = carrito.get_total()
    
    return render(request, 'store/carrito.html', {
        'items': items,
        'total': total
    })

def agregar_al_carrito(request, producto_id):
    """Agregar producto al carrito"""
    producto = get_object_or_404(Producto, id=producto_id, activo=True)
    carrito = get_carrito(request)
    
    cantidad = int(request.POST.get('cantidad', 1))
    
    if cantidad > producto.stock:
        messages.error(request, f'Solo hay {producto.stock} unidades disponibles.')
        return redirect('store:producto_detalle', pk=producto_id)
    
    item, created = ItemCarrito.objects.get_or_create(
        carrito=carrito,
        producto=producto,
        defaults={'cantidad': cantidad}
    )
    
    if not created:
        item.cantidad += cantidad
        if item.cantidad > producto.stock:
            item.cantidad = producto.stock
        item.save()
    
    messages.success(request, f'{producto.nombre} agregado al carrito.')
    return redirect('store:carrito_detalle')

def actualizar_carrito(request, item_id):
    """Actualizar cantidad de un item"""
    item = get_object_or_404(ItemCarrito, id=item_id)
    carrito = get_carrito(request)
    
    if item.carrito != carrito:
        messages.error(request, 'Item no encontrado en tu carrito.')
        return redirect('store:carrito_detalle')
    
    nueva_cantidad = int(request.POST.get('cantidad', 1))
    
    if nueva_cantidad > item.producto.stock:
        messages.error(request, f'Solo hay {item.producto.stock} unidades disponibles.')
    elif nueva_cantidad > 0:
        item.cantidad = nueva_cantidad
        item.save()
        messages.success(request, 'Carrito actualizado.')
    
    return redirect('store:carrito_detalle')

def eliminar_del_carrito(request, item_id):
    """Eliminar item del carrito"""
    item = get_object_or_404(ItemCarrito, id=item_id)
    carrito = get_carrito(request)
    
    if item.carrito == carrito:
        item.delete()
        messages.success(request, 'Producto eliminado del carrito.')
    
    return redirect('store:carrito_detalle')

# ============= CHECKOUT Y ÓRDENES =============

@login_required
def checkout(request):
    """Proceso de compra"""
    carrito = get_carrito(request)
    items = carrito.items.all()
    
    if not items:
        messages.warning(request, 'Tu carrito está vacío.')
        return redirect('store:carrito_detalle')
    
    # Verificar stock
    for item in items:
        if item.cantidad > item.producto.stock:
            messages.error(request, f'No hay suficiente stock de {item.producto.nombre}.')
            return redirect('store:carrito_detalle')
    
    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            # Crear orden
            total = carrito.get_total()
            orden = OrdenPedido.objects.create(
                usuario=request.user,
                total=total,
                direccion_envio=form.cleaned_data['direccion_envio'],
                notas=form.cleaned_data['notas'],
                estado='pendiente'
            )
            
            # Crear items de la orden
            for item in items:
                ItemOrden.objects.create(
                    orden=orden,
                    producto=item.producto,
                    cantidad=item.cantidad,
                    precio_unitario=item.producto.precio
                )
                
                # Reducir stock
                item.producto.stock -= item.cantidad
                item.producto.save()
            
            # Registrar ingreso financiero
            MovimientoFinanciero.objects.create(
                tipo='ingreso',
                monto=total,
                concepto=f'Venta - Orden #{orden.id}',
                orden_pedido=orden,
                registrado_por=request.user
            )
            
            # Limpiar carrito
            items.delete()
            
            messages.success(request, f'¡Orden #{orden.id} creada exitosamente!')
            return redirect('store:orden_detalle', orden_id=orden.id)
    else:
        form = CheckoutForm()
    
    total = carrito.get_total()
    return render(request, 'store/checkout.html', {
        'form': form,
        'items': items,
        'total': total
    })

@login_required
def mis_ordenes(request):
    """Listar órdenes del usuario"""
    ordenes = OrdenPedido.objects.filter(usuario=request.user).order_by('-fecha_orden')
    return render(request, 'store/mis_ordenes.html', {'ordenes': ordenes})

@login_required
def orden_detalle(request, orden_id):
    """Detalle de una orden"""
    orden = get_object_or_404(OrdenPedido, id=orden_id, usuario=request.user)
    return render(request, 'store/orden_detalle.html', {'orden': orden})

# ============= PANEL BODEGUERO =============

@login_required
@rol_requerido('bodeguero', 'admin_general')
def bodega_dashboard(request):
    """Dashboard del bodeguero"""
    ordenes_pendientes = OrdenPedido.objects.filter(
        estado__in=['confirmada', 'en_preparacion']
    ).count()
    
    despachos_pendientes = OrdenDespacho.objects.filter(
        estado='pendiente'
    ).count()
    
    productos_bajo_stock = Producto.objects.filter(stock__lt=10).count()
    
    return render(request, 'store/bodega_dashboard.html', {
        'ordenes_pendientes': ordenes_pendientes,
        'despachos_pendientes': despachos_pendientes,
        'productos_bajo_stock': productos_bajo_stock
    })

@login_required
@rol_requerido('bodeguero', 'admin_general')
def ordenes_compra(request):
    """Lista de órdenes de compra"""
    ordenes = OrdenCompra.objects.all().order_by('-fecha_creacion')
    return render(request, 'store/ordenes_compra.html', {'ordenes': ordenes})

@login_required
@rol_requerido('bodeguero', 'admin_general')
def orden_compra_detalle(request, orden_id):
    """Detalle de orden de compra"""
    orden = get_object_or_404(OrdenCompra, id=orden_id)
    return render(request, 'store/orden_compra_detalle.html', {'orden': orden})

@login_required
@rol_requerido('bodeguero', 'admin_general')
def despachos_lista(request):
    """Lista de órdenes de despacho"""
    despachos = OrdenDespacho.objects.all().order_by('-fecha_creacion')
    return render(request, 'store/despachos_lista.html', {'despachos': despachos})

@login_required
@rol_requerido('bodeguero', 'admin_general')
def despacho_detalle(request, despacho_id):
    """Detalle y actualización de despacho"""
    despacho = get_object_or_404(OrdenDespacho, id=despacho_id)
    
    if request.method == 'POST':
        form = OrdenDespachoForm(request.POST, instance=despacho)
        if form.is_valid():
            despacho = form.save(commit=False)
            if despacho.estado == 'despachada' and not despacho.fecha_despacho:
                despacho.fecha_despacho = timezone.now()
                despacho.orden_pedido.estado = 'despachada'
                despacho.orden_pedido.save()
            despacho.save()
            messages.success(request, 'Despacho actualizado exitosamente.')
            return redirect('store:despachos_lista')
    else:
        form = OrdenDespachoForm(instance=despacho)
    
    return render(request, 'store/despacho_detalle.html', {
        'despacho': despacho,
        'form': form
    })

# ============= PANEL FINANCIERO =============

@login_required
@rol_requerido('admin_financiero', 'admin_general')
def finanzas_dashboard(request):
    """Dashboard financiero"""
    total_ingresos = MovimientoFinanciero.objects.filter(
        tipo='ingreso'
    ).aggregate(Sum('monto'))['monto__sum'] or Decimal('0')
    
    total_egresos = MovimientoFinanciero.objects.filter(
        tipo='egreso'
    ).aggregate(Sum('monto'))['monto__sum'] or Decimal('0')
    
    balance = total_ingresos - total_egresos
    
    ordenes_totales = OrdenPedido.objects.count()
    devoluciones_pendientes = Devolucion.objects.filter(estado='solicitada').count()
    
    return render(request, 'store/finanzas_dashboard.html', {
        'total_ingresos': total_ingresos,
        'total_egresos': total_egresos,
        'balance': balance,
        'ordenes_totales': ordenes_totales,
        'devoluciones_pendientes': devoluciones_pendientes
    })

@login_required
@rol_requerido('admin_financiero', 'admin_general')
def movimientos_lista(request):
    """Lista de movimientos financieros"""
    movimientos = MovimientoFinanciero.objects.all().order_by('-fecha')
    return render(request, 'store/movimientos_lista.html', {'movimientos': movimientos})

@login_required
@rol_requerido('admin_financiero', 'admin_general')
def devoluciones_lista(request):
    """Lista de devoluciones"""
    devoluciones = Devolucion.objects.all().order_by('-fecha_solicitud')
    return render(request, 'store/devoluciones_lista.html', {'devoluciones': devoluciones})
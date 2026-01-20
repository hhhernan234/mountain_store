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
    ItemOrden, OrdenCompra, OrdenDespacho, MovimientoFinanciero, Devolucion, ItemDevolucion, Usuario, ItemOrdenCompra
)
from .forms import RegistroForm, LoginForm, CheckoutForm, OrdenDespachoForm
from .decorators import rol_requerido
from django.contrib.auth.forms import UserCreationForm
from django.db.models import Q, Count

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
    if request.method == 'POST':
        form = RegistroForm(request.POST)
        if form.is_valid():
            # 1. GUARDAR referencia al carrito de sesión ANTES de crear el usuario
            carrito_temp = None
            if 'carrito_session' in request.session:
                try:
                    carrito_temp = Carrito.objects.get(session_key=request.session['carrito_session'])
                except Carrito.DoesNotExist:
                    pass
            
            # 2. Crear el usuario
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password1'])
            user.save()
            
            # 3. TRANSFERIR carrito de sesión al usuario ANTES de hacer login
            if carrito_temp and carrito_temp.items.exists():
                # Crear carrito del usuario
                carrito_user, created = Carrito.objects.get_or_create(usuario=user)
                
                # Transferir items
                for item in carrito_temp.items.all():
                    item_existente = carrito_user.items.filter(producto=item.producto).first()
                    if item_existente:
                        # Si ya existe, sumar cantidades
                        item_existente.cantidad += item.cantidad
                        item_existente.save()
                    else:
                        # Crear nuevo item en el carrito del usuario
                        ItemCarrito.objects.create(
                            carrito=carrito_user,
                            producto=item.producto,
                            cantidad=item.cantidad
                        )
                
                # Eliminar carrito temporal
                carrito_temp.delete()
                del request.session['carrito_session']
            
            # 4. AHORA SÍ hacer login
            login(request, user)
            messages.success(request, f'¡Bienvenido {user.username}! Tu cuenta ha sido creada.')
            
            # Verificar si hay productos en el carrito
            carrito_user = Carrito.objects.filter(usuario=user).first()
            if carrito_user and carrito_user.items.exists():
                messages.info(request, f'Tienes {carrito_user.items.count()} productos en tu carrito.')
                return redirect('store:carrito_detalle')
            else:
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
    """Proceso de compra - YA NO QUEDA PENDIENTE, SE CONFIRMA DIRECTO"""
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
            with transaction.atomic():
                # Crear orden YA CONFIRMADA (el cliente ya pagó)
                total = carrito.get_total()
                orden = OrdenPedido.objects.create(
                    usuario=request.user,
                    total=total,
                    direccion_envio=form.cleaned_data['direccion_envio'],
                    notas=form.cleaned_data['notas'],
                    estado='confirmada'  # ← CAMBIADO: Ya confirmada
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
                    descripcion=f'Compra de {request.user.username}',
                    orden_pedido=orden,
                    registrado_por=request.user
                )
                
                # Limpiar carrito
                items.delete()
                
                messages.success(request, f'¡Compra realizada! Orden #{orden.id}. El bodeguero preparará tu pedido.')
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
    """
    Listar órdenes según el rol:
    - CLIENTE: Solo sus órdenes
    - VENDEDOR: TODAS las órdenes (solo lectura)
    - ADMIN GENERAL: TODAS las órdenes
    """
    if request.user.rol == 'cliente':
        ordenes = OrdenPedido.objects.filter(usuario=request.user).order_by('-fecha_orden')
    elif request.user.rol in ['vendedor', 'admin_general', 'admin_financiero']:
        ordenes = OrdenPedido.objects.all().order_by('-fecha_orden')
    else:
        ordenes = OrdenPedido.objects.filter(usuario=request.user).order_by('-fecha_orden')
    
    return render(request, 'store/mis_ordenes.html', {'ordenes': ordenes})


# ACTUALIZAR la vista orden_detalle para permitir solicitar devolución
# Reemplaza la función orden_detalle existente con esta:

@login_required
def orden_detalle(request, orden_id):
    """Detalle de una orden"""
    # Clientes solo ven sus órdenes
    if request.user.rol == 'cliente':
        orden = get_object_or_404(OrdenPedido, id=orden_id, usuario=request.user)
    else:
        orden = get_object_or_404(OrdenPedido, id=orden_id)
    
    # Solo puede devolver si está ENTREGADA y no tiene devoluciones pendientes
    puede_devolver = (
        request.user.rol == 'cliente' and 
        orden.usuario == request.user and
        orden.estado == 'entregada' and 
        not orden.devoluciones.filter(estado__in=['solicitada', 'aprobada', 'procesada']).exists()
    )
    
    return render(request, 'store/orden_detalle.html', {
        'orden': orden,
        'puede_devolver': puede_devolver
    })

# ============= PANEL BODEGUERO =============

@login_required
@rol_requerido('bodeguero', 'admin_general')
def bodega_dashboard(request):
    """Dashboard del bodeguero"""
    # Contar órdenes de CLIENTES que están esperando despacho
    ordenes_clientes_pendientes = OrdenPedido.objects.filter(
        estado='confirmada'  # Confirmadas pero sin despacho
    ).exclude(despacho__isnull=False).count()
    
    # Despachos que están en proceso
    despachos_en_proceso = OrdenDespacho.objects.filter(
        estado__in=['pendiente', 'en_preparacion', 'lista']
    ).count()
    
    # Productos que necesitan reabastecimiento
    productos_bajo_stock = Producto.objects.filter(stock__lt=10).count()
    
    # Órdenes de compra activas (para reabastecer)
    ordenes_compra_pendientes = OrdenCompra.objects.filter(
        estado__in=['borrador', 'enviada']
    ).count()
    
    return render(request, 'store/bodega_dashboard.html', {
        'ordenes_clientes_pendientes': ordenes_clientes_pendientes,
        'despachos_en_proceso': despachos_en_proceso,
        'productos_bajo_stock': productos_bajo_stock,
        'ordenes_compra_pendientes': ordenes_compra_pendientes
    })

@login_required
@rol_requerido('bodeguero', 'admin_general')
def ordenes_compra(request):
    """
    EXPLICACIÓN:
    Órdenes de Compra son para REABASTECER inventario.
    El bodeguero las crea cuando necesita comprar al proveedor.
    """
    ordenes = OrdenCompra.objects.all().order_by('-fecha_creacion')
    return render(request, 'store/ordenes_compra.html', {'ordenes': ordenes})

@login_required
@rol_requerido('bodeguero', 'admin_general')
def orden_compra_detalle(request, orden_id):
    """
    EXPLICACIÓN:
    Ver detalle de una orden de compra.
    Desde aquí se puede:
    - Enviar al proveedor (cambiar a 'enviada')
    - Procesar cuando llega (cambiar a 'recibida' y actualizar stock)
    """
    orden = get_object_or_404(OrdenCompra, id=orden_id)
    
    if request.method == 'POST':
        accion = request.POST.get('accion')
        
        if accion == 'enviar':
            orden.estado = 'enviada'
            orden.save()
            messages.success(request, f'Orden OC-{orden.numero_orden} enviada al proveedor.')
        
        elif accion == 'procesar':
            return redirect('store:procesar_orden_compra', orden_id=orden.id)
        
        return redirect('store:orden_compra_detalle', orden_id=orden.id)
    
    return render(request, 'store/orden_compra_detalle.html', {'orden': orden})

@login_required
@rol_requerido('bodeguero', 'admin_general')
def despachos_lista(request):
    """
    Lista de despachos y órdenes CONFIRMADAS esperando despacho
    """
    despachos = OrdenDespacho.objects.all().order_by('-fecha_creacion')
    
    # Órdenes CONFIRMADAS que NO tienen despacho
    ordenes_sin_despacho = OrdenPedido.objects.filter(
        estado='confirmada'
    ).exclude(despacho__isnull=False)
    
    return render(request, 'store/despachos_lista.html', {
        'despachos': despachos,
        'ordenes_sin_despacho': ordenes_sin_despacho
    })

@login_required
@rol_requerido('bodeguero', 'admin_general')
def despacho_detalle(request, despacho_id):
    """
    Gestionar despacho.
    Cuando se marca como 'despachada', la orden pasa a 'entregada'
    """
    despacho = get_object_or_404(OrdenDespacho, id=despacho_id)
    
    if request.method == 'POST':
        nuevo_estado = request.POST.get('estado')
        observaciones = request.POST.get('observaciones', '')
        
        with transaction.atomic():
            despacho.estado = nuevo_estado
            despacho.observaciones = observaciones
            
            # Si se marcó como despachada
            if nuevo_estado == 'despachada':
                if not despacho.fecha_despacho:
                    despacho.fecha_despacho = timezone.now()
                
                # La orden pasa automáticamente a ENTREGADA
                despacho.orden_pedido.estado = 'entregada'
                despacho.orden_pedido.save()
                
                messages.success(request, f'Despacho marcado como DESPACHADO. Orden #{despacho.orden_pedido.id} ahora está ENTREGADA.')
            else:
                messages.success(request, f'Despacho actualizado a: {despacho.get_estado_display()}')
            
            despacho.save()
        
        return redirect('store:despachos_lista')
    
    return render(request, 'store/despacho_detalle.html', {'despacho': despacho})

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

# AGREGAR ESTAS VISTAS AL FINAL DE store/views.py

from django.db import transaction

# ============= DEVOLUCIONES (CLIENTE) =============

@login_required
def solicitar_devolucion(request, orden_id):
    """
    Cliente solicita devolución SOLO si la orden está ENTREGADA
    """
    orden = get_object_or_404(OrdenPedido, id=orden_id, usuario=request.user)
    
    # Solo se puede devolver si está ENTREGADA
    if orden.estado != 'entregada':
        messages.error(request, 'Solo puedes solicitar devolución de órdenes ENTREGADAS.')
        return redirect('store:orden_detalle', orden_id=orden_id)
    
    # Verificar que no haya ya una devolución activa
    if orden.devoluciones.filter(estado__in=['solicitada', 'aprobada', 'procesada']).exists():
        messages.error(request, 'Ya existe una devolución para esta orden.')
        return redirect('store:orden_detalle', orden_id=orden_id)
    
    if request.method == 'POST':
        motivo = request.POST.get('motivo')
        items_a_devolver = request.POST.getlist('items')
        
        if not motivo or not items_a_devolver:
            messages.error(request, 'Debes seleccionar productos y escribir el motivo.')
            return redirect('store:solicitar_devolucion', orden_id=orden_id)
        
        with transaction.atomic():
            # Calcular monto de devolución
            monto_total = Decimal('0')
            items_devolucion = []
            
            for item_id in items_a_devolver:
                item = orden.items.filter(id=item_id).first()
                if item:
                    cantidad_devolver = int(request.POST.get(f'cantidad_{item_id}', 1))
                    if cantidad_devolver > item.cantidad:
                        cantidad_devolver = item.cantidad
                    
                    subtotal = item.precio_unitario * cantidad_devolver
                    monto_total += subtotal
                    items_devolucion.append({
                        'item': item,
                        'cantidad': cantidad_devolver
                    })
            
            # Crear devolución
            devolucion = Devolucion.objects.create(
                orden_pedido=orden,
                motivo=motivo,
                monto_devolucion=monto_total,
                estado='solicitada'
            )
            
            # Crear items de devolución
            for item_dev in items_devolucion:
                ItemDevolucion.objects.create(
                    devolucion=devolucion,
                    item_orden=item_dev['item'],
                    cantidad=item_dev['cantidad']
                )
        
        messages.success(request, f'Devolución #{devolucion.id} solicitada. El vendedor la revisará.')
        return redirect('store:mis_ordenes')
    
    return render(request, 'store/solicitar_devolucion.html', {'orden': orden})


# ============= DEVOLUCIONES (ADMIN FINANCIERO) =============

@login_required
@rol_requerido('admin_financiero', 'admin_general')
def devoluciones_lista(request):
    """Lista de devoluciones para admin financiero"""
    estado_filtro = request.GET.get('estado', 'todas')
    
    if estado_filtro == 'todas':
        devoluciones = Devolucion.objects.all()
    else:
        devoluciones = Devolucion.objects.filter(estado=estado_filtro)
    
    devoluciones = devoluciones.order_by('-fecha_solicitud')
    
    return render(request, 'store/devoluciones_lista.html', {
        'devoluciones': devoluciones,
        'estado_filtro': estado_filtro
    })


@login_required
@rol_requerido('admin_financiero', 'admin_general')
def devolucion_detalle(request, devolucion_id):
    """
    Admin Financiero procesa la devolución APROBADA por el vendedor
    Al procesar: Devuelve stock + Registra EGRESO
    """
    devolucion = get_object_or_404(Devolucion, id=devolucion_id)
    
    if request.method == 'POST':
        accion = request.POST.get('accion')
        
        if accion == 'procesar' and devolucion.estado == 'aprobada':
            with transaction.atomic():
                devolucion.estado = 'procesada'
                devolucion.procesado_por = request.user
                devolucion.fecha_procesamiento = timezone.now()
                
                # Actualizar IVA si se modificó
                nuevo_iva = request.POST.get('iva')
                if nuevo_iva:
                    devolucion.iva = Decimal(nuevo_iva)
                
                devolucion.save()
                
                # Devolver productos al stock
                for item_dev in devolucion.items.all():
                    producto = item_dev.item_orden.producto
                    producto.stock += item_dev.cantidad
                    producto.save()
                
                # Registrar movimiento financiero (EGRESO)
                monto_con_iva = devolucion.get_monto_con_iva()
                MovimientoFinanciero.objects.create(
                    tipo='egreso',
                    monto=monto_con_iva,
                    concepto=f'Devolución #{devolucion.id} - Orden #{devolucion.orden_pedido.id}',
                    descripcion=f'Reembolso a {devolucion.orden_pedido.usuario.username}. IVA: {devolucion.iva}%',
                    orden_pedido=devolucion.orden_pedido,
                    registrado_por=request.user
                )
                
                messages.success(request, f'Devolución procesada. Stock actualizado. Reembolso: ${monto_con_iva}')
        
        return redirect('store:devoluciones_lista')
    
    return render(request, 'store/devolucion_detalle.html', {'devolucion': devolucion})


# ============= PANEL ADMIN GENERAL - GESTIÓN DE USUARIOS =============

@login_required
@rol_requerido('admin_general')
def usuarios_lista(request):
    """Lista de usuarios para asignar roles"""
    usuarios = Usuario.objects.all().order_by('-date_joined')
    return render(request, 'store/usuarios_lista.html', {'usuarios': usuarios})

@login_required
@rol_requerido('admin_general')
def usuario_asignar_rol(request, user_id):
    """Asignar rol a un usuario"""
    usuario = get_object_or_404(Usuario, id=user_id)
    
    if request.method == 'POST':
        nuevo_rol = request.POST.get('rol')
        is_staff = request.POST.get('is_staff') == 'on'
        
        usuario.rol = nuevo_rol
        usuario.is_staff = is_staff
        usuario.save()
        
        messages.success(request, f'Rol de {usuario.username} actualizado a {usuario.get_rol_display()}')
        return redirect('store:usuarios_lista')
    
    return render(request, 'store/usuario_asignar_rol.html', {'usuario_obj': usuario})

@login_required
@rol_requerido('admin_general')
def usuario_crear(request):
    """Crear nuevo usuario"""
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        rol = request.POST.get('rol')
        is_staff = request.POST.get('is_staff') == 'on'
        
        if Usuario.objects.filter(username=username).exists():
            messages.error(request, 'El nombre de usuario ya existe.')
            return redirect('store:usuario_crear')
        
        usuario = Usuario.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            rol=rol,
            is_staff=is_staff
        )
        
        messages.success(request, f'Usuario {username} creado exitosamente con rol {usuario.get_rol_display()}')
        return redirect('store:usuarios_lista')
    
    return render(request, 'store/usuario_crear.html')


# ============= PANEL VENDEDOR - GESTIÓN DE PRODUCTOS =============

@login_required
@rol_requerido('vendedor', 'admin_general')
def vendedor_ver_stock(request):
    """
    Vendedor puede VER el stock pero NO modificarlo
    """
    productos = Producto.objects.all().order_by('stock')
    productos_criticos = productos.filter(stock__lt=5)
    productos_bajos = productos.filter(stock__gte=5, stock__lt=10)
    
    return render(request, 'store/vendedor_ver_stock.html', {
        'productos': productos,
        'productos_criticos': productos_criticos,
        'productos_bajos': productos_bajos
    })

@login_required
@rol_requerido('vendedor', 'admin_general')
def vendedor_ver_ordenes(request):
    """
    Vendedor ve TODAS las órdenes (SOLO LECTURA)
    Filtro: Solo las que están en 'preparando_envio'
    """
    estado_filtro = request.GET.get('estado', 'preparando_envio')
    
    if estado_filtro == 'todas':
        ordenes = OrdenPedido.objects.all()
    else:
        ordenes = OrdenPedido.objects.filter(estado=estado_filtro)
    
    ordenes = ordenes.order_by('-fecha_orden')
    
    return render(request, 'store/vendedor_ver_ordenes.html', {
        'ordenes': ordenes,
        'estado_filtro': estado_filtro
    })

@login_required
@rol_requerido('vendedor', 'admin_general')
def vendedor_dashboard(request):
    """Dashboard del vendedor"""
    total_productos = Producto.objects.count()
    productos_activos = Producto.objects.filter(activo=True).count()
    productos_bajo_stock = Producto.objects.filter(stock__lt=10).count()
    categorias_count = Categoria.objects.count()
    
    return render(request, 'store/vendedor_dashboard.html', {
        'total_productos': total_productos,
        'productos_activos': productos_activos,
        'productos_bajo_stock': productos_bajo_stock,
        'categorias_count': categorias_count
    })

@login_required
@rol_requerido('vendedor', 'admin_general')
def vendedor_productos(request):
    """Lista de productos para gestionar"""
    productos = Producto.objects.all().order_by('-fecha_creacion')
    return render(request, 'store/vendedor_productos.html', {'productos': productos})

@login_required
@rol_requerido('vendedor', 'admin_general')
def vendedor_producto_crear(request):
    """Crear nuevo producto"""
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        descripcion = request.POST.get('descripcion')
        categoria_id = request.POST.get('categoria')
        precio = request.POST.get('precio')
        stock = request.POST.get('stock')
        imagen = request.FILES.get('imagen')
        
        categoria = Categoria.objects.get(id=categoria_id)
        
        producto = Producto.objects.create(
            nombre=nombre,
            descripcion=descripcion,
            categoria=categoria,
            precio=precio,
            stock=stock,
            imagen=imagen,
            activo=True
        )
        
        messages.success(request, f'Producto "{nombre}" creado exitosamente.')
        return redirect('store:vendedor_productos')
    
    categorias = Categoria.objects.all()
    return render(request, 'store/vendedor_producto_crear.html', {'categorias': categorias})

@login_required
@rol_requerido('vendedor', 'admin_general')
def vendedor_producto_editar(request, producto_id):
    """Editar producto existente"""
    producto = get_object_or_404(Producto, id=producto_id)
    
    if request.method == 'POST':
        producto.nombre = request.POST.get('nombre')
        producto.descripcion = request.POST.get('descripcion')
        producto.categoria_id = request.POST.get('categoria')
        producto.precio = request.POST.get('precio')
        producto.stock = request.POST.get('stock')
        producto.activo = request.POST.get('activo') == 'on'
        
        if request.FILES.get('imagen'):
            producto.imagen = request.FILES.get('imagen')
        
        producto.save()
        messages.success(request, f'Producto "{producto.nombre}" actualizado.')
        return redirect('store:vendedor_productos')
    
    categorias = Categoria.objects.all()
    return render(request, 'store/vendedor_producto_editar.html', {
        'producto': producto,
        'categorias': categorias
    })

@login_required
@rol_requerido('vendedor', 'admin_general')
def vendedor_producto_eliminar(request, producto_id):
    """Eliminar producto"""
    producto = get_object_or_404(Producto, id=producto_id)
    nombre = producto.nombre
    producto.delete()
    messages.success(request, f'Producto "{nombre}" eliminado.')
    return redirect('store:vendedor_productos')

@login_required
@rol_requerido('vendedor', 'admin_general')
def vendedor_categorias(request):
    """Gestionar categorías"""
    categorias = Categoria.objects.all()
    return render(request, 'store/vendedor_categorias.html', {'categorias': categorias})

@login_required
@rol_requerido('vendedor', 'admin_general')
def vendedor_categoria_crear(request):
    """Crear nueva categoría"""
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        descripcion = request.POST.get('descripcion')
        
        Categoria.objects.create(nombre=nombre, descripcion=descripcion)
        messages.success(request, f'Categoría "{nombre}" creada.')
        return redirect('store:vendedor_categorias')
    
    return render(request, 'store/vendedor_categoria_crear.html')


# ============= PANEL BODEGUERO - LOGÍSTICA COMPLETA =============

@login_required
@rol_requerido('bodeguero', 'admin_general')
def crear_orden_compra(request):
    """Crear nueva orden de compra para reabastecer"""
    if request.method == 'POST':
        proveedor = request.POST.get('proveedor')
        productos_ids = request.POST.getlist('productos')
        cantidades = request.POST.getlist('cantidades')
        precios = request.POST.getlist('precios')
        
        # Generar número de orden
        ultimo_numero = OrdenCompra.objects.count() + 1
        numero_orden = f"{ultimo_numero:06d}"
        
        total = Decimal('0')
        items_data = []
        
        for i, prod_id in enumerate(productos_ids):
            if prod_id:
                producto = Producto.objects.get(id=prod_id)
                cantidad = int(cantidades[i])
                precio = Decimal(precios[i])
                subtotal = cantidad * precio
                total += subtotal
                items_data.append({
                    'producto': producto,
                    'cantidad': cantidad,
                    'precio': precio
                })
        
        # Crear orden de compra
        orden = OrdenCompra.objects.create(
            numero_orden=numero_orden,
            proveedor=proveedor,
            total=total,
            estado='borrador',
            creado_por=request.user
        )
        
        # Crear items
        for item_data in items_data:
            ItemOrdenCompra.objects.create(
                orden_compra=orden,
                producto=item_data['producto'],
                cantidad=item_data['cantidad'],
                precio_unitario=item_data['precio']
            )
        
        messages.success(request, f'Orden de compra OC-{numero_orden} creada.')
        return redirect('store:ordenes_compra')
    
    productos = Producto.objects.all()
    return render(request, 'store/crear_orden_compra.html', {'productos': productos})

@login_required
@rol_requerido('bodeguero', 'admin_general')
def procesar_orden_compra(request, orden_id):
    """Procesar recepción de orden de compra y actualizar stock"""
    orden = get_object_or_404(OrdenCompra, id=orden_id)
    
    if request.method == 'POST':
        with transaction.atomic():
            orden.estado = 'recibida'
            orden.fecha_recepcion = timezone.now()
            orden.save()
            
            # Actualizar stock de productos
            for item in orden.items.all():
                item.producto.stock += item.cantidad
                item.producto.save()
            
            # Registrar movimiento financiero (EGRESO)
            MovimientoFinanciero.objects.create(
                tipo='egreso',
                monto=orden.total,
                concepto=f'Orden de Compra OC-{orden.numero_orden}',
                descripcion=f'Compra a proveedor: {orden.proveedor}',
                orden_compra=orden,
                registrado_por=request.user
            )
            
            messages.success(request, f'Orden de compra procesada. Stock actualizado.')
        
        return redirect('store:ordenes_compra')
    
    return render(request, 'store/procesar_orden_compra.html', {'orden': orden})

@login_required
@rol_requerido('bodeguero', 'admin_general')
def crear_despacho(request, orden_id):
    """Crear orden de despacho para una orden de pedido"""
    orden = get_object_or_404(OrdenPedido, id=orden_id)
    
    # Verificar que no exista ya un despacho
    if hasattr(orden, 'despacho'):
        messages.warning(request, 'Esta orden ya tiene un despacho asignado.')
        return redirect('store:despachos_lista')
    
    OrdenDespacho.objects.create(
        orden_pedido=orden,
        bodeguero=request.user,
        estado='pendiente'
    )
    
    orden.estado = 'en_preparacion'
    orden.save()
    
    messages.success(request, f'Despacho creado para Orden #{orden.id}')
    return redirect('store:despachos_lista')


# ============= ACTUALIZAR DEVOLUCIONES PARA VENDEDOR =============

@login_required
@rol_requerido('vendedor', 'admin_general')
def vendedor_devoluciones(request):
    """Vendedor ve y gestiona devoluciones"""
    estado_filtro = request.GET.get('estado', 'todas')
    
    if estado_filtro == 'todas':
        devoluciones = Devolucion.objects.all()
    else:
        devoluciones = Devolucion.objects.filter(estado=estado_filtro)
    
    devoluciones = devoluciones.order_by('-fecha_solicitud')
    
    return render(request, 'store/vendedor_devoluciones.html', {
        'devoluciones': devoluciones,
        'estado_filtro': estado_filtro
    })

@login_required
@rol_requerido('vendedor', 'admin_general')
def vendedor_devolucion_gestionar(request, devolucion_id):
    """Vendedor aprueba/rechaza devolución"""
    devolucion = get_object_or_404(Devolucion, id=devolucion_id)
    
    if request.method == 'POST':
        accion = request.POST.get('accion')
        observaciones = request.POST.get('observaciones', '')
        
        if accion == 'aprobar':
            devolucion.estado = 'aprobada'
            devolucion.observaciones_admin = observaciones
            devolucion.save()
            messages.success(request, 'Devolución aprobada.')
        
        elif accion == 'rechazar':
            devolucion.estado = 'rechazada'
            devolucion.observaciones_admin = observaciones
            devolucion.save()
            messages.success(request, 'Devolución rechazada.')
        
        return redirect('store:vendedor_devoluciones')
    
    return render(request, 'store/vendedor_devolucion_detalle.html', {'devolucion': devolucion})


# ============= ADMIN FINANCIERO - IVA Y DESCUENTOS =============

@login_required
@rol_requerido('admin_financiero', 'admin_general')
def configurar_iva(request):
    """Configurar IVA global del sistema"""
    # Aquí puedes guardar la configuración en un modelo de configuración
    # Por ahora lo simplificamos
    
    if request.method == 'POST':
        iva_global = request.POST.get('iva')
        # Guardar en configuración (crear modelo Config si necesitas)
        messages.success(request, f'IVA configurado a {iva_global}%')
        return redirect('store:finanzas_dashboard')
    
    return render(request, 'store/configurar_iva.html')

# ============= PANEL ADMIN GENERAL - GESTIÓN DE USUARIOS =============

@login_required
@rol_requerido('admin_general')
def usuarios_lista(request):
    """Lista de usuarios para asignar roles"""
    usuarios = Usuario.objects.all().order_by('-date_joined')
    return render(request, 'store/usuarios_lista.html', {'usuarios': usuarios})

@login_required
@rol_requerido('admin_general')
def usuario_asignar_rol(request, user_id):
    """Asignar rol a un usuario"""
    usuario = get_object_or_404(Usuario, id=user_id)
    
    if request.method == 'POST':
        nuevo_rol = request.POST.get('rol')
        is_staff = request.POST.get('is_staff') == 'on'
        
        usuario.rol = nuevo_rol
        usuario.is_staff = is_staff
        usuario.save()
        
        messages.success(request, f'Rol de {usuario.username} actualizado a {usuario.get_rol_display()}')
        return redirect('store:usuarios_lista')
    
    return render(request, 'store/usuario_asignar_rol.html', {'usuario_obj': usuario})

@login_required
@rol_requerido('admin_general')
def usuario_crear(request):
    """Crear nuevo usuario"""
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        rol = request.POST.get('rol')
        is_staff = request.POST.get('is_staff') == 'on'
        
        if Usuario.objects.filter(username=username).exists():
            messages.error(request, 'El nombre de usuario ya existe.')
            return redirect('store:usuario_crear')
        
        usuario = Usuario.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            rol=rol,
            is_staff=is_staff
        )
        
        messages.success(request, f'Usuario {username} creado exitosamente con rol {usuario.get_rol_display()}')
        return redirect('store:usuarios_lista')
    
    return render(request, 'store/usuario_crear.html')


# ============= PANEL VENDEDOR - GESTIÓN DE PRODUCTOS =============

@login_required
@rol_requerido('vendedor', 'admin_general')
def vendedor_dashboard(request):
    """Dashboard del vendedor"""
    total_productos = Producto.objects.count()
    productos_activos = Producto.objects.filter(activo=True).count()
    productos_bajo_stock = Producto.objects.filter(stock__lt=10).count()
    categorias_count = Categoria.objects.count()
    
    # Ver TODAS las órdenes en estado 'preparando_envio'
    ordenes_en_preparacion = OrdenPedido.objects.filter(
        estado='preparando_envio'
    ).count()
    
    # Devoluciones pendientes
    devoluciones_pendientes = Devolucion.objects.filter(
        estado='solicitada'
    ).count()
    
    return render(request, 'store/vendedor_dashboard.html', {
        'total_productos': total_productos,
        'productos_activos': productos_activos,
        'productos_bajo_stock': productos_bajo_stock,
        'categorias_count': categorias_count,
        'ordenes_en_preparacion': ordenes_en_preparacion,
        'devoluciones_pendientes': devoluciones_pendientes
    })

@login_required
@rol_requerido('vendedor', 'admin_general')
def vendedor_productos(request):
    """Lista de productos para gestionar"""
    productos = Producto.objects.all().order_by('-fecha_creacion')
    return render(request, 'store/vendedor_productos.html', {'productos': productos})

@login_required
@rol_requerido('vendedor', 'admin_general')
def vendedor_producto_crear(request):
    """Crear nuevo producto"""
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        descripcion = request.POST.get('descripcion')
        categoria_id = request.POST.get('categoria')
        precio = request.POST.get('precio')
        stock = request.POST.get('stock')
        imagen = request.FILES.get('imagen')
        
        categoria = Categoria.objects.get(id=categoria_id)
        
        producto = Producto.objects.create(
            nombre=nombre,
            descripcion=descripcion,
            categoria=categoria,
            precio=precio,
            stock=stock,
            imagen=imagen,
            activo=True
        )
        
        messages.success(request, f'Producto "{nombre}" creado exitosamente.')
        return redirect('store:vendedor_productos')
    
    categorias = Categoria.objects.all()
    return render(request, 'store/vendedor_producto_crear.html', {'categorias': categorias})

@login_required
@rol_requerido('vendedor', 'admin_general')
def vendedor_producto_editar(request, producto_id):
    """Editar producto existente"""
    producto = get_object_or_404(Producto, id=producto_id)
    
    if request.method == 'POST':
        producto.nombre = request.POST.get('nombre')
        producto.descripcion = request.POST.get('descripcion')
        producto.categoria_id = request.POST.get('categoria')
        producto.precio = request.POST.get('precio')
        producto.stock = request.POST.get('stock')
        producto.activo = request.POST.get('activo') == 'on'
        
        if request.FILES.get('imagen'):
            producto.imagen = request.FILES.get('imagen')
        
        producto.save()
        messages.success(request, f'Producto "{producto.nombre}" actualizado.')
        return redirect('store:vendedor_productos')
    
    categorias = Categoria.objects.all()
    return render(request, 'store/vendedor_producto_editar.html', {
        'producto': producto,
        'categorias': categorias
    })

@login_required
@rol_requerido('vendedor', 'admin_general')
def vendedor_producto_eliminar(request, producto_id):
    """Eliminar producto"""
    producto = get_object_or_404(Producto, id=producto_id)
    nombre = producto.nombre
    producto.delete()
    messages.success(request, f'Producto "{nombre}" eliminado.')
    return redirect('store:vendedor_productos')

@login_required
@rol_requerido('vendedor', 'admin_general')
def vendedor_categorias(request):
    """Gestionar categorías"""
    categorias = Categoria.objects.all()
    return render(request, 'store/vendedor_categorias.html', {'categorias': categorias})

@login_required
@rol_requerido('vendedor', 'admin_general')
def vendedor_categoria_crear(request):
    """Crear nueva categoría"""
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        descripcion = request.POST.get('descripcion')
        
        Categoria.objects.create(nombre=nombre, descripcion=descripcion)
        messages.success(request, f'Categoría "{nombre}" creada.')
        return redirect('store:vendedor_categorias')
    
    return render(request, 'store/vendedor_categoria_crear.html')


# ============= PANEL BODEGUERO - LOGÍSTICA COMPLETA =============

@login_required
@rol_requerido('bodeguero', 'admin_general')
def crear_orden_compra(request):
    """
    EXPLICACIÓN:
    El bodeguero crea una orden para comprar productos al proveedor.
    Ejemplo: "Necesito comprar 50 carpas a Proveedor ABC"
    """
    if request.method == 'POST':
        proveedor = request.POST.get('proveedor')
        productos_ids = request.POST.getlist('productos')
        cantidades = request.POST.getlist('cantidades')
        precios = request.POST.getlist('precios')
        
        # Validar que haya productos
        if not any(productos_ids):
            messages.error(request, 'Debes agregar al menos un producto.')
            return redirect('store:crear_orden_compra')
        
        # Generar número de orden
        ultimo_numero = OrdenCompra.objects.count() + 1
        numero_orden = f"{ultimo_numero:06d}"
        
        total = Decimal('0')
        items_data = []
        
        for i, prod_id in enumerate(productos_ids):
            if prod_id:  # Solo si se seleccionó un producto
                producto = Producto.objects.get(id=prod_id)
                cantidad = int(cantidades[i])
                precio = Decimal(precios[i])
                subtotal = cantidad * precio
                total += subtotal
                items_data.append({
                    'producto': producto,
                    'cantidad': cantidad,
                    'precio': precio
                })
        
        # Crear orden de compra
        orden = OrdenCompra.objects.create(
            numero_orden=numero_orden,
            proveedor=proveedor,
            total=total,
            estado='borrador',
            creado_por=request.user
        )
        
        # Crear items
        for item_data in items_data:
            ItemOrdenCompra.objects.create(
                orden_compra=orden,
                producto=item_data['producto'],
                cantidad=item_data['cantidad'],
                precio_unitario=item_data['precio']
            )
        
        messages.success(request, f'Orden de compra OC-{numero_orden} creada. Estado: Borrador')
        return redirect('store:orden_compra_detalle', orden_id=orden.id)
    
    productos = Producto.objects.all().order_by('nombre')
    return render(request, 'store/crear_orden_compra.html', {'productos': productos})

@login_required
@rol_requerido('bodeguero', 'admin_general')
def procesar_orden_compra(request, orden_id):
    """
    EXPLICACIÓN:
    Cuando llega la mercancía del proveedor:
    1. Se marca la orden como 'recibida'
    2. Se actualiza el STOCK de los productos automáticamente
    3. Se registra el EGRESO financiero (se gastó dinero)
    """
    orden = get_object_or_404(OrdenCompra, id=orden_id)
    
    if orden.estado == 'recibida':
        messages.warning(request, 'Esta orden ya fue procesada.')
        return redirect('store:ordenes_compra')
    
    if request.method == 'POST':
        with transaction.atomic():
            orden.estado = 'recibida'
            orden.fecha_recepcion = timezone.now()
            orden.save()
            
            # Actualizar stock de productos
            for item in orden.items.all():
                item.producto.stock += item.cantidad
                item.producto.save()
            
            # Registrar movimiento financiero (EGRESO = gastamos dinero)
            MovimientoFinanciero.objects.create(
                tipo='egreso',
                monto=orden.total,
                concepto=f'Orden de Compra OC-{orden.numero_orden}',
                descripcion=f'Compra a proveedor: {orden.proveedor}',
                orden_compra=orden,
                registrado_por=request.user
            )
            
            messages.success(request, f'Orden procesada. Stock actualizado correctamente.')
        
        return redirect('store:ordenes_compra')
    
    return render(request, 'store/procesar_orden_compra.html', {'orden': orden})

@login_required
@rol_requerido('bodeguero', 'admin_general')
def crear_despacho(request, orden_id):
    """
    Crear despacho y cambiar orden a 'preparando_envio'
    """
    orden = get_object_or_404(OrdenPedido, id=orden_id)
    
    if hasattr(orden, 'despacho'):
        messages.warning(request, 'Esta orden ya tiene un despacho asignado.')
        return redirect('store:despachos_lista')
    
    with transaction.atomic():
        # Crear el despacho
        despacho = OrdenDespacho.objects.create(
            orden_pedido=orden,
            bodeguero=request.user,
            estado='pendiente'
        )
        
        # Cambiar estado de la orden a 'preparando_envio'
        orden.estado = 'preparando_envio'
        orden.save()
    
    messages.success(request, f'Despacho #{despacho.id} creado. Orden en preparación.')
    return redirect('store:despacho_detalle', despacho_id=despacho.id)


# ============= ACTUALIZAR DEVOLUCIONES PARA VENDEDOR =============

@login_required
@rol_requerido('vendedor', 'admin_general')
def vendedor_devoluciones(request):
    """Vendedor ve y gestiona devoluciones"""
    estado_filtro = request.GET.get('estado', 'todas')
    
    if estado_filtro == 'todas':
        devoluciones = Devolucion.objects.all()
    else:
        devoluciones = Devolucion.objects.filter(estado=estado_filtro)
    
    devoluciones = devoluciones.order_by('-fecha_solicitud')
    
    return render(request, 'store/vendedor_devoluciones.html', {
        'devoluciones': devoluciones,
        'estado_filtro': estado_filtro
    })

@login_required
@rol_requerido('vendedor', 'admin_general')
def vendedor_devolucion_gestionar(request, devolucion_id):
    """Vendedor aprueba/rechaza devolución"""
    devolucion = get_object_or_404(Devolucion, id=devolucion_id)
    
    if request.method == 'POST':
        accion = request.POST.get('accion')
        observaciones = request.POST.get('observaciones', '')
        
        if accion == 'aprobar':
            devolucion.estado = 'aprobada'
            devolucion.observaciones_admin = observaciones
            devolucion.save()
            messages.success(request, 'Devolución aprobada.')
        
        elif accion == 'rechazar':
            devolucion.estado = 'rechazada'
            devolucion.observaciones_admin = observaciones
            devolucion.save()
            messages.success(request, 'Devolución rechazada.')
        
        return redirect('store:vendedor_devoluciones')
    
    return render(request, 'store/vendedor_devolucion_detalle.html', {'devolucion': devolucion})

@login_required
@rol_requerido('bodeguero', 'admin_general')
def gestionar_stock(request):
    """
    EXPLICACIÓN:
    Lista de productos con su stock actual.
    El bodeguero puede ajustar stock manualmente si es necesario.
    """
    productos = Producto.objects.all().order_by('stock')
    productos_criticos = productos.filter(stock__lt=5)
    productos_bajos = productos.filter(stock__gte=5, stock__lt=10)
    
    return render(request, 'store/gestionar_stock.html', {
        'productos': productos,
        'productos_criticos': productos_criticos,
        'productos_bajos': productos_bajos
    })

@login_required
@rol_requerido('bodeguero', 'admin_general')
def ajustar_stock(request, producto_id):
    """
    EXPLICACIÓN:
    Ajustar manualmente el stock de un producto.
    Útil para correcciones o pérdidas.
    """
    producto = get_object_or_404(Producto, id=producto_id)
    
    if request.method == 'POST':
        nuevo_stock = int(request.POST.get('stock'))
        motivo = request.POST.get('motivo', '')
        
        stock_anterior = producto.stock
        producto.stock = nuevo_stock
        producto.save()
        
        messages.success(request, 
            f'Stock de {producto.nombre} actualizado de {stock_anterior} a {nuevo_stock}. '
            f'Motivo: {motivo if motivo else "No especificado"}'
        )
        return redirect('store:gestionar_stock')
    
    return render(request, 'store/ajustar_stock.html', {'producto': producto})

# ============= ADMIN FINANCIERO - IVA Y DESCUENTOS =============

@login_required
@rol_requerido('admin_financiero', 'admin_general')
def configurar_iva(request):
    """Configurar IVA global del sistema"""
    # Aquí puedes guardar la configuración en un modelo de configuración
    # Por ahora lo simplificamos
    
    if request.method == 'POST':
        iva_global = request.POST.get('iva')
        # Guardar en configuración (crear modelo Config si necesitas)
        messages.success(request, f'IVA configurado a {iva_global}%')
        return redirect('store:finanzas_dashboard')
    
    return render(request, 'store/configurar_iva.html')

# ============= ADMIN FINANCIERO - DESCUENTOS (AGREGAR A views.py) =============

@login_required
@rol_requerido('admin_financiero', 'admin_general')
def descuentos_lista(request):
    """Lista de descuentos"""
    from .models import Descuento
    descuentos = Descuento.objects.all().order_by('-fecha_creacion')
    return render(request, 'store/descuentos_lista.html', {'descuentos': descuentos})


@login_required
@rol_requerido('admin_financiero', 'admin_general')
def descuento_crear(request):
    """Crear nuevo descuento"""
    from .models import Descuento
    
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        descripcion = request.POST.get('descripcion', '')
        tipo = request.POST.get('tipo')
        valor = Decimal(request.POST.get('valor'))
        fecha_inicio = request.POST.get('fecha_inicio')
        fecha_fin = request.POST.get('fecha_fin')
        activo = request.POST.get('activo') == 'on'
        aplicar_a = request.POST.get('aplicar_a')
        
        # Crear descuento
        descuento = Descuento.objects.create(
            nombre=nombre,
            descripcion=descripcion,
            tipo=tipo,
            valor=valor,
            activo=activo,
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            creado_por=request.user
        )
        
        # Aplicar a productos o categorías
        if aplicar_a == 'productos':
            productos_ids = request.POST.getlist('productos_seleccionados')
            if productos_ids:
                descuento.productos.set(productos_ids)
        elif aplicar_a == 'categorias':
            categorias_ids = request.POST.getlist('categorias_seleccionadas')
            if categorias_ids:
                descuento.categorias.set(categorias_ids)
        # Si es 'todos', no se asigna nada (aplica a todo el catálogo)
        
        messages.success(request, f'Descuento "{nombre}" creado exitosamente.')
        return redirect('store:descuentos_lista')
    
    productos = Producto.objects.filter(activo=True)
    categorias = Categoria.objects.all()
    return render(request, 'store/descuento_crear.html', {
        'productos': productos,
        'categorias': categorias
    })




@login_required
@rol_requerido('admin_financiero', 'admin_general')
def descuento_eliminar(request, descuento_id):
    """Eliminar descuento"""
    from .models import Descuento
    descuento = get_object_or_404(Descuento, id=descuento_id)
    nombre = descuento.nombre
    descuento.delete()
    messages.success(request, f'Descuento "{nombre}" eliminado.')
    return redirect('store:descuentos_lista')


# ACTUALIZAR finanzas_dashboard para mostrar con 2 decimales
@login_required
@rol_requerido('admin_financiero', 'admin_general')
def finanzas_dashboard(request):
    """Dashboard financiero con 2 decimales"""
    from decimal import Decimal, ROUND_HALF_UP
    
    total_ingresos = MovimientoFinanciero.objects.filter(
        tipo='ingreso'
    ).aggregate(Sum('monto'))['monto__sum'] or Decimal('0.00')
    
    total_egresos = MovimientoFinanciero.objects.filter(
        tipo='egreso'
    ).aggregate(Sum('monto'))['monto__sum'] or Decimal('0.00')
    
    balance = total_ingresos - total_egresos
    
    # Redondear a 2 decimales
    total_ingresos = total_ingresos.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    total_egresos = total_egresos.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    balance = balance.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    
    ordenes_totales = OrdenPedido.objects.count()
    devoluciones_pendientes = Devolucion.objects.filter(estado='solicitada').count()
    
    return render(request, 'store/finanzas_dashboard.html', {
        'total_ingresos': total_ingresos,
        'total_egresos': total_egresos,
        'balance': balance,
        'ordenes_totales': ordenes_totales,
        'devoluciones_pendientes': devoluciones_pendientes
    })
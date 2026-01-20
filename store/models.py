from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
from django.db import models
from django.db.models import Q

class Usuario(AbstractUser):
    ROLES = (
        ('cliente', 'Cliente'),
        ('vendedor', 'Vendedor (Admin de Productos)'),
        ('bodeguero', 'Bodeguero'),
        ('admin_financiero', 'Administrador Financiero'),
        ('admin_general', 'Administrador General'),
    )
    rol = models.CharField(max_length=20, choices=ROLES, default='cliente')
    telefono = models.CharField(max_length=15, blank=True)
    direccion = models.TextField(blank=True)
    
    class Meta:
        verbose_name = 'Usuario'
        verbose_name_plural = 'Usuarios'
    
    def puede_crear_usuarios(self):
        """Solo admin_general puede crear usuarios"""
        return self.rol == 'admin_general' or self.is_superuser
    
    def puede_gestionar_productos(self):
        """Vendedor y admin_general pueden gestionar productos"""
        return self.rol in ['vendedor', 'admin_general']
    
    def puede_gestionar_despachos(self):
        """Bodeguero y admin_general pueden gestionar despachos"""
        return self.rol in ['bodeguero', 'admin_general']
    
    def puede_ver_finanzas(self):
        """Admin financiero y admin_general pueden ver finanzas"""
        return self.rol in ['admin_financiero', 'admin_general']

# Categorías de productos
class Categoria(models.Model):
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True)
    
    def __str__(self):
        return self.nombre
    
    class Meta:
        verbose_name = 'Categoría'
        verbose_name_plural = 'Categorías'

# Productos de montaña
class Producto(models.Model):
    nombre = models.CharField(max_length=200)
    descripcion = models.TextField()
    categoria = models.ForeignKey(Categoria, on_delete=models.CASCADE, related_name='productos')
    precio = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.IntegerField(default=0)
    imagen = models.ImageField(upload_to='productos/', blank=True, null=True)
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.nombre
    
    class Meta:
        verbose_name = 'Producto'
        verbose_name_plural = 'Productos'
        ordering = ['-fecha_creacion']

# Carrito de compras
class Carrito(models.Model):
    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, null=True, blank=True)
    session_key = models.CharField(max_length=40, null=True, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Carrito {self.id}"
    
    def get_total(self):
        return sum(item.get_subtotal() for item in self.items.all())

# Items del carrito
class ItemCarrito(models.Model):
    carrito = models.ForeignKey(Carrito, on_delete=models.CASCADE, related_name='items')
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE)
    cantidad = models.IntegerField(default=1)
    
    def get_subtotal(self):
        return self.producto.precio * self.cantidad
    
    def __str__(self):
        return f"{self.cantidad}x {self.producto.nombre}"

# Orden de pedido (cliente)
class OrdenPedido(models.Model):
    ESTADOS = (
        ('confirmada', 'Confirmada'),  # Cliente pagó
        ('preparando_envio', 'Preparando Envío'),  # Bodeguero creó despacho
        ('entregada', 'Entregada'),  # Cliente recibió el pedido
        ('cancelada', 'Cancelada'),
    )
    
    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name='ordenes')
    fecha_orden = models.DateTimeField(auto_now_add=True)
    estado = models.CharField(max_length=20, choices=ESTADOS, default='confirmada')
    total = models.DecimalField(max_digits=10, decimal_places=2)
    direccion_envio = models.TextField()
    notas = models.TextField(blank=True)
    
    def __str__(self):
        return f"Orden #{self.id} - {self.usuario.username}"
    
    class Meta:
        verbose_name = 'Orden de Pedido'
        verbose_name_plural = 'Órdenes de Pedido'
        ordering = ['-fecha_orden']

# Items de la orden
class ItemOrden(models.Model):
    orden = models.ForeignKey(OrdenPedido, on_delete=models.CASCADE, related_name='items')
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE)
    cantidad = models.IntegerField()
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    
    def get_subtotal(self):
        return self.precio_unitario * self.cantidad
    
    def __str__(self):
        return f"{self.cantidad}x {self.producto.nombre}"

# Orden de compra (para bodeguero - reabastecimiento)
class OrdenCompra(models.Model):
    ESTADOS = (
        ('borrador', 'Borrador'),
        ('enviada', 'Enviada'),
        ('recibida', 'Recibida'),
        ('cancelada', 'Cancelada'),
    )
    
    numero_orden = models.CharField(max_length=50, unique=True)
    proveedor = models.CharField(max_length=200)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_recepcion = models.DateTimeField(null=True, blank=True)
    estado = models.CharField(max_length=20, choices=ESTADOS, default='borrador')
    total = models.DecimalField(max_digits=10, decimal_places=2)
    creado_por = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name='ordenes_compra')
    
    def __str__(self):
        return f"OC-{self.numero_orden}"
    
    class Meta:
        verbose_name = 'Orden de Compra'
        verbose_name_plural = 'Órdenes de Compra'

# Items de orden de compra
class ItemOrdenCompra(models.Model):
    orden_compra = models.ForeignKey(OrdenCompra, on_delete=models.CASCADE, related_name='items')
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE)
    cantidad = models.IntegerField()
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    
    def get_subtotal(self):
        return self.precio_unitario * self.cantidad

# Orden de despacho (bodeguero)
class OrdenDespacho(models.Model):
    ESTADOS = (
        ('pendiente', 'Pendiente'),
        ('en_preparacion', 'En Preparación'),
        ('lista', 'Lista'),
        ('despachada', 'Despachada'),
    )
    
    orden_pedido = models.OneToOneField(OrdenPedido, on_delete=models.CASCADE, related_name='despacho')
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_despacho = models.DateTimeField(null=True, blank=True)
    estado = models.CharField(max_length=20, choices=ESTADOS, default='pendiente')
    bodeguero = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name='despachos')
    observaciones = models.TextField(blank=True)
    
    def __str__(self):
        return f"Despacho #{self.id} - Orden #{self.orden_pedido.id}"
    
    class Meta:
        verbose_name = 'Orden de Despacho'
        verbose_name_plural = 'Órdenes de Despacho'

# Movimientos financieros (ingresos/egresos)
class MovimientoFinanciero(models.Model):
    TIPOS = (
        ('ingreso', 'Ingreso'),
        ('egreso', 'Egreso'),
    )
    
    tipo = models.CharField(max_length=10, choices=TIPOS)
    monto = models.DecimalField(max_digits=10, decimal_places=2)
    concepto = models.CharField(max_length=200)
    descripcion = models.TextField(blank=True)
    fecha = models.DateTimeField(default=timezone.now)
    orden_pedido = models.ForeignKey(OrdenPedido, on_delete=models.SET_NULL, null=True, blank=True)
    orden_compra = models.ForeignKey(OrdenCompra, on_delete=models.SET_NULL, null=True, blank=True)
    registrado_por = models.ForeignKey(Usuario, on_delete=models.CASCADE)
    
    def __str__(self):
        return f"{self.tipo.upper()} - ${self.monto} - {self.concepto}"
    
    class Meta:
        verbose_name = 'Movimiento Financiero'
        verbose_name_plural = 'Movimientos Financieros'
        ordering = ['-fecha']

# Devoluciones
class Devolucion(models.Model):
    ESTADOS = (
        ('solicitada', 'Solicitada'),
        ('aprobada', 'Aprobada'),
        ('rechazada', 'Rechazada'),
        ('procesada', 'Procesada'),
    )
    
    orden_pedido = models.ForeignKey(OrdenPedido, on_delete=models.CASCADE, related_name='devoluciones')
    fecha_solicitud = models.DateTimeField(auto_now_add=True)
    motivo = models.TextField()
    estado = models.CharField(max_length=20, choices=ESTADOS, default='solicitada')
    monto_devolucion = models.DecimalField(max_digits=10, decimal_places=2)
    iva = models.DecimalField(max_digits=5, decimal_places=2, default=15.00, help_text="Porcentaje de IVA")
    observaciones_admin = models.TextField(blank=True, help_text="Observaciones del administrador")
    procesado_por = models.ForeignKey(Usuario, on_delete=models.SET_NULL, null=True, blank=True, related_name='devoluciones_procesadas')
    fecha_procesamiento = models.DateTimeField(null=True, blank=True)
    
    def get_monto_con_iva(self):
        """Calcula el monto total con IVA"""
        from decimal import Decimal
        iva_decimal = self.iva / Decimal('100')
        return self.monto_devolucion * (Decimal('1') + iva_decimal)
    
    def __str__(self):
        return f"Devolución #{self.id} - Orden #{self.orden_pedido.id}"
    
    class Meta:
        verbose_name = 'Devolución'
        verbose_name_plural = 'Devoluciones'
        ordering = ['-fecha_solicitud']

# Items de devolución
class ItemDevolucion(models.Model):
    devolucion = models.ForeignKey(Devolucion, on_delete=models.CASCADE, related_name='items')
    item_orden = models.ForeignKey(ItemOrden, on_delete=models.CASCADE)
    cantidad = models.IntegerField()
    
    def __str__(self):
        return f"{self.cantidad}x {self.item_orden.producto.nombre}"
    
# AGREGAR AL FINAL DE store/models.py (ANTES de ItemDevolucion)

class Descuento(models.Model):
    """
    Sistema de descuentos gestionado por Admin Financiero
    """
    TIPO_DESCUENTO = (
        ('porcentaje', 'Porcentaje'),
        ('monto_fijo', 'Monto Fijo'),
    )
    
    nombre = models.CharField(max_length=200, help_text="Ej: Descuento Black Friday")
    descripcion = models.TextField(blank=True)
    tipo = models.CharField(max_length=20, choices=TIPO_DESCUENTO, default='porcentaje')
    valor = models.DecimalField(max_digits=10, decimal_places=2, help_text="Porcentaje (15.00) o Monto Fijo (25.00)")
    activo = models.BooleanField(default=True)
    fecha_inicio = models.DateTimeField()
    fecha_fin = models.DateTimeField()
    productos = models.ManyToManyField(Producto, blank=True, related_name='descuentos', 
                                       help_text="Dejar vacío para aplicar a TODOS los productos")
    categorias = models.ManyToManyField(Categoria, blank=True, related_name='descuentos',
                                        help_text="Aplicar a productos de estas categorías")
    creado_por = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name='descuentos_creados')
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    
    def esta_vigente(self):
        """Verifica si el descuento está activo y en el rango de fechas"""
        from django.utils import timezone
        now = timezone.now()
        return self.activo and self.fecha_inicio <= now <= self.fecha_fin
    
    def calcular_precio_con_descuento(self, precio_original):
        """Calcula el precio con descuento aplicado"""
        from decimal import Decimal
        if self.tipo == 'porcentaje':
            descuento_monto = precio_original * (self.valor / Decimal('100'))
            return precio_original - descuento_monto
        else:  # monto_fijo
            precio_final = precio_original - self.valor
            return precio_final if precio_final > Decimal('0') else Decimal('0')
    
    def __str__(self):
        if self.tipo == 'porcentaje':
            return f"{self.nombre} - {self.valor}% OFF"
        else:
            return f"{self.nombre} - ${self.valor} OFF"
    
    class Meta:
        verbose_name = 'Descuento'
        verbose_name_plural = 'Descuentos'
        ordering = ['-fecha_creacion']


# ACTUALIZAR EL MODELO Producto para agregar método de precio con descuento
# Agregar este método a la clase Producto existente:

def get_precio_con_descuento(self):
    """
    Calcula el precio del producto con descuentos activos aplicados.
    Retorna: (precio_final, descuento_aplicado o None)
    """
    from django.utils import timezone
    from decimal import Decimal
    
    now = timezone.now()
    precio_original = self.precio
    mejor_precio = precio_original
    descuento_aplicado = None
    
    # Buscar descuentos activos que apliquen a este producto
    descuentos = Descuento.objects.filter(
        activo=True,
        fecha_inicio__lte=now,
        fecha_fin__gte=now
    ).filter(
        models.Q(productos=self) | 
        models.Q(categorias=self.categoria) | 
        (models.Q(productos__isnull=True) & models.Q(categorias__isnull=True))
    ).distinct()
    
    # Aplicar el mejor descuento
    for descuento in descuentos:
        precio_con_descuento = descuento.calcular_precio_con_descuento(precio_original)
        if precio_con_descuento < mejor_precio:
            mejor_precio = precio_con_descuento
            descuento_aplicado = descuento
    
    return (mejor_precio, descuento_aplicado)

def get_porcentaje_descuento(self):
    """Retorna el porcentaje de descuento aplicado"""
    from decimal import Decimal
    precio_final, descuento = self.get_precio_con_descuento()
    if descuento and descuento.tipo == 'porcentaje':
        return descuento.valor
    elif descuento and descuento.tipo == 'monto_fijo':
        ahorro = self.precio - precio_final
        return (ahorro / self.precio * Decimal('100')).quantize(Decimal('0.01'))
    return Decimal('0')
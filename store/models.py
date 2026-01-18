from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone

# Usuario personalizado con roles
class Usuario(AbstractUser):
    ROLES = (
        ('cliente', 'Cliente'),
        ('bodeguero', 'Bodeguero'),
        ('admin_productos', 'Administrador de Productos'),
        ('admin_financiero', 'Administrador Financiero'),
        ('admin_general', 'Administrador General'),
    )
    rol = models.CharField(max_length=20, choices=ROLES, default='cliente')
    telefono = models.CharField(max_length=15, blank=True)
    direccion = models.TextField(blank=True)
    
    class Meta:
        verbose_name = 'Usuario'
        verbose_name_plural = 'Usuarios'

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
        ('pendiente', 'Pendiente'),
        ('confirmada', 'Confirmada'),
        ('en_preparacion', 'En Preparación'),
        ('lista_despacho', 'Lista para Despacho'),
        ('despachada', 'Despachada'),
        ('entregada', 'Entregada'),
        ('cancelada', 'Cancelada'),
    )
    
    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name='ordenes')
    fecha_orden = models.DateTimeField(auto_now_add=True)
    estado = models.CharField(max_length=20, choices=ESTADOS, default='pendiente')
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
    procesado_por = models.ForeignKey(Usuario, on_delete=models.SET_NULL, null=True, blank=True)
    fecha_procesamiento = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return f"Devolución #{self.id} - Orden #{self.orden_pedido.id}"
    
    class Meta:
        verbose_name = 'Devolución'
        verbose_name_plural = 'Devoluciones'

# Items de devolución
class ItemDevolucion(models.Model):
    devolucion = models.ForeignKey(Devolucion, on_delete=models.CASCADE, related_name='items')
    item_orden = models.ForeignKey(ItemOrden, on_delete=models.CASCADE)
    cantidad = models.IntegerField()
    
    def __str__(self):
        return f"{self.cantidad}x {self.item_orden.producto.nombre}"
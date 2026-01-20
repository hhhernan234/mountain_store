from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import (
    Usuario, Categoria, Producto, Carrito, ItemCarrito,
    OrdenPedido, ItemOrden, OrdenCompra, ItemOrdenCompra,
    OrdenDespacho, MovimientoFinanciero, Devolucion, ItemDevolucion
)

# Admin de Usuario
@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    list_display = ('username', 'email', 'rol', 'first_name', 'last_name', 'is_staff')
    list_filter = ('rol', 'is_staff', 'is_active')
    fieldsets = UserAdmin.fieldsets + (
        ('Información Adicional', {'fields': ('rol', 'telefono', 'direccion')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Información Adicional', {'fields': ('rol', 'telefono', 'direccion', 'email')}),
    )
    search_fields = ('username', 'email', 'first_name', 'last_name')
    
    def has_add_permission(self, request):
        """Solo admin_general puede crear usuarios"""
        return request.user.rol == 'admin_general' or request.user.is_superuser
    
    def has_change_permission(self, request, obj=None):
        """Solo admin_general puede editar usuarios"""
        return request.user.rol == 'admin_general' or request.user.is_superuser
    
    def has_delete_permission(self, request, obj=None):
        """Solo admin_general puede eliminar usuarios"""
        return request.user.rol == 'admin_general' or request.user.is_superuser

# Admin de Categoría
@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'descripcion')
    search_fields = ('nombre',)

# Admin de Producto
@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'categoria', 'precio', 'stock', 'activo', 'fecha_creacion')
    list_filter = ('categoria', 'activo', 'fecha_creacion')
    search_fields = ('nombre', 'descripcion')
    list_editable = ('precio', 'stock', 'activo')
    
    def has_add_permission(self, request):
        return request.user.rol in ['vendedor', 'admin_general'] or request.user.is_superuser
    
    def has_change_permission(self, request, obj=None):
        return request.user.rol in ['vendedor', 'admin_general'] or request.user.is_superuser
    
    def has_delete_permission(self, request, obj=None):
        return request.user.rol in ['vendedor', 'admin_general'] or request.user.is_superuser

# Inline para items del carrito
class ItemCarritoInline(admin.TabularInline):
    model = ItemCarrito
    extra = 0

# Admin de Carrito
@admin.register(Carrito)
class CarritoAdmin(admin.ModelAdmin):
    list_display = ('id', 'usuario', 'session_key', 'fecha_creacion', 'get_total')
    inlines = [ItemCarritoInline]

# Inline para items de orden
class ItemOrdenInline(admin.TabularInline):
    model = ItemOrden
    extra = 0
    readonly_fields = ('producto', 'cantidad', 'precio_unitario')

# Admin de Orden de Pedido
@admin.register(OrdenPedido)
class OrdenPedidoAdmin(admin.ModelAdmin):
    list_display = ('id', 'usuario', 'fecha_orden', 'estado', 'total')
    list_filter = ('estado', 'fecha_orden')
    search_fields = ('usuario__username', 'id')
    inlines = [ItemOrdenInline]
    readonly_fields = ('fecha_orden', 'total')

# Inline para items de orden de compra
class ItemOrdenCompraInline(admin.TabularInline):
    model = ItemOrdenCompra
    extra = 1

# Admin de Orden de Compra
@admin.register(OrdenCompra)
class OrdenCompraAdmin(admin.ModelAdmin):
    list_display = ('numero_orden', 'proveedor', 'fecha_creacion', 'estado', 'total')
    list_filter = ('estado', 'fecha_creacion')
    search_fields = ('numero_orden', 'proveedor')
    inlines = [ItemOrdenCompraInline]
    
    def has_view_permission(self, request, obj=None):
        return request.user.rol in ['bodeguero', 'admin_general', 'admin_financiero']
    
    def has_add_permission(self, request):
        return request.user.rol in ['bodeguero', 'admin_general']
    
    def has_change_permission(self, request, obj=None):
        return request.user.rol in ['bodeguero', 'admin_general']

# Admin de Orden de Despacho
@admin.register(OrdenDespacho)
class OrdenDespachoAdmin(admin.ModelAdmin):
    list_display = ('id', 'orden_pedido', 'bodeguero', 'estado', 'fecha_creacion', 'fecha_despacho')
    list_filter = ('estado', 'fecha_creacion')
    search_fields = ('orden_pedido__id',)
    
    def has_view_permission(self, request, obj=None):
        return request.user.rol in ['bodeguero', 'admin_general']
    
    def has_add_permission(self, request):
        return request.user.rol in ['bodeguero', 'admin_general']
    
    def has_change_permission(self, request, obj=None):
        return request.user.rol in ['bodeguero', 'admin_general']

# Admin de Movimiento Financiero
@admin.register(MovimientoFinanciero)
class MovimientoFinancieroAdmin(admin.ModelAdmin):
    list_display = ('tipo', 'monto', 'concepto', 'fecha', 'registrado_por')
    list_filter = ('tipo', 'fecha')
    search_fields = ('concepto', 'descripcion')
    date_hierarchy = 'fecha'
    
    def has_view_permission(self, request, obj=None):
        return request.user.rol in ['admin_financiero', 'admin_general']
    
    def has_add_permission(self, request):
        return request.user.rol in ['admin_financiero', 'admin_general']

# Inline para items de devolución
class ItemDevolucionInline(admin.TabularInline):
    model = ItemDevolucion
    extra = 0

# Admin de Devolución
@admin.register(Devolucion)
class DevolucionAdmin(admin.ModelAdmin):
    list_display = ('id', 'orden_pedido', 'fecha_solicitud', 'estado', 'monto_devolucion')
    list_filter = ('estado', 'fecha_solicitud')
    search_fields = ('orden_pedido__id',)
    inlines = [ItemDevolucionInline]
    readonly_fields = ('fecha_solicitud',)
    
    def has_view_permission(self, request, obj=None):
        return request.user.rol in ['admin_financiero', 'admin_general', 'vendedor'] or request.user.is_superuser
    
    def has_change_permission(self, request, obj=None):
        return request.user.rol in ['admin_financiero', 'admin_general', 'vendedor'] or request.user.is_superuser
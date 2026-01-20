# mountain_store/urls.py
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('store.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# Para configurar el admin
admin.site.site_header = "Mountain Store - Administración"
admin.site.site_title = "Mountain Store Admin"
admin.site.index_title = "Panel de Administración"


# store/urls.py
from django.urls import path
from . import views

app_name = 'store'

urlpatterns = [
    # Páginas públicas
    path('', views.home, name='home'),
    path('productos/', views.producto_lista, name='producto_lista'),
    path('productos/<int:pk>/', views.producto_detalle, name='producto_detalle'),
    
    # Autenticación
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('registro/', views.registro, name='registro'),
    
    # Carrito
    path('carrito/', views.carrito_detalle, name='carrito_detalle'),
    path('carrito/agregar/<int:producto_id>/', views.agregar_al_carrito, name='agregar_al_carrito'),
    path('carrito/actualizar/<int:item_id>/', views.actualizar_carrito, name='actualizar_carrito'),
    path('carrito/eliminar/<int:item_id>/', views.eliminar_del_carrito, name='eliminar_del_carrito'),
    
    # Checkout y órdenes
    path('checkout/', views.checkout, name='checkout'),
    path('mis-ordenes/', views.mis_ordenes, name='mis_ordenes'),
    path('orden/<int:orden_id>/', views.orden_detalle, name='orden_detalle'),
    
    # Panel de bodeguero
    path('bodega/', views.bodega_dashboard, name='bodega_dashboard'),
    path('bodega/ordenes-compra/', views.ordenes_compra, name='ordenes_compra'),
    path('bodega/orden-compra/<int:orden_id>/', views.orden_compra_detalle, name='orden_compra_detalle'),
    path('bodega/orden-compra/crear/', views.crear_orden_compra, name='crear_orden_compra'),
    path('bodega/orden-compra/<int:orden_id>/procesar/', views.procesar_orden_compra, name='procesar_orden_compra'),
    path('bodega/despachos/', views.despachos_lista, name='despachos_lista'),
    path('bodega/despacho/<int:despacho_id>/', views.despacho_detalle, name='despacho_detalle'),
    path('bodega/despacho/crear/<int:orden_id>/', views.crear_despacho, name='crear_despacho'),
    path('bodega/stock/', views.gestionar_stock, name='gestionar_stock'),
    path('bodega/stock/<int:producto_id>/ajustar/', views.ajustar_stock, name='ajustar_stock'),
    
    # Panel financiero
    path('finanzas/', views.finanzas_dashboard, name='finanzas_dashboard'),
    path('finanzas/movimientos/', views.movimientos_lista, name='movimientos_lista'),
    path('finanzas/devoluciones/', views.devoluciones_lista, name='devoluciones_lista'),
    path('finanzas/devolucion/<int:devolucion_id>/', views.devolucion_detalle, name='devolucion_detalle'),
    path('finanzas/descuentos/', views.descuentos_lista, name='descuentos_lista'),
    path('finanzas/descuento/crear/', views.descuento_crear, name='descuento_crear'),
    path('finanzas/descuento/<int:descuento_id>/eliminar/', views.descuento_eliminar, name='descuento_eliminar'),
    
    # Panel vendedor
    path('vendedor/', views.vendedor_dashboard, name='vendedor_dashboard'),
    path('vendedor/productos/', views.vendedor_productos, name='vendedor_productos'),
    path('vendedor/producto/crear/', views.vendedor_producto_crear, name='vendedor_producto_crear'),
    path('vendedor/producto/<int:producto_id>/editar/', views.vendedor_producto_editar, name='vendedor_producto_editar'),
    path('vendedor/producto/<int:producto_id>/eliminar/', views.vendedor_producto_eliminar, name='vendedor_producto_eliminar'),
    path('vendedor/categorias/', views.vendedor_categorias, name='vendedor_categorias'),
    path('vendedor/categoria/crear/', views.vendedor_categoria_crear, name='vendedor_categoria_crear'),
    path('vendedor/ordenes/', views.vendedor_ver_ordenes, name='vendedor_ver_ordenes'),
    path('vendedor/stock/', views.vendedor_ver_stock, name='vendedor_ver_stock'),
    path('vendedor/devoluciones/', views.vendedor_devoluciones, name='vendedor_devoluciones'),
    path('vendedor/devolucion/<int:devolucion_id>/', views.vendedor_devolucion_gestionar, name='vendedor_devolucion_gestionar'),
    
    # Panel admin general
    path('admin-panel/usuarios/', views.usuarios_lista, name='usuarios_lista'),
    path('admin-panel/usuario/<int:user_id>/asignar-rol/', views.usuario_asignar_rol, name='usuario_asignar_rol'),
    path('admin-panel/usuario/crear/', views.usuario_crear, name='usuario_crear'),
    
    # Devoluciones (cliente)
    path('orden/<int:orden_id>/devolucion/', views.solicitar_devolucion, name='solicitar_devolucion'),
]
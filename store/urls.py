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
    path('bodega/despachos/', views.despachos_lista, name='despachos_lista'),
    path('bodega/despacho/<int:despacho_id>/', views.despacho_detalle, name='despacho_detalle'),
    
    # Panel financiero
    path('finanzas/', views.finanzas_dashboard, name='finanzas_dashboard'),
    path('finanzas/movimientos/', views.movimientos_lista, name='movimientos_lista'),
    path('finanzas/devoluciones/', views.devoluciones_lista, name='devoluciones_lista'),
]
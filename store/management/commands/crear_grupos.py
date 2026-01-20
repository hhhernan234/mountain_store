# store/management/commands/crear_grupos.py
from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from store.models import Producto, Categoria, OrdenPedido, OrdenCompra, OrdenDespacho, MovimientoFinanciero, Devolucion

class Command(BaseCommand):
    help = 'Crea grupos de usuarios con sus permisos correspondientes'

    def handle(self, *args, **kwargs):
        self.stdout.write('Creando grupos y asignando permisos...')
        
        # GRUPO: VENDEDOR (Admin de Productos)
        vendedor_group, created = Group.objects.get_or_create(name='Vendedor')
        if created:
            # Permisos para gestionar productos y categorías
            producto_ct = ContentType.objects.get_for_model(Producto)
            categoria_ct = ContentType.objects.get_for_model(Categoria)
            
            permisos_vendedor = Permission.objects.filter(
                content_type__in=[producto_ct, categoria_ct]
            )
            vendedor_group.permissions.set(permisos_vendedor)
            self.stdout.write(self.style.SUCCESS('✓ Grupo Vendedor creado'))
        
        # GRUPO: BODEGUERO
        bodeguero_group, created = Group.objects.get_or_create(name='Bodeguero')
        if created:
            # Permisos para despachos y órdenes de compra
            despacho_ct = ContentType.objects.get_for_model(OrdenDespacho)
            orden_compra_ct = ContentType.objects.get_for_model(OrdenCompra)
            
            permisos_bodeguero = Permission.objects.filter(
                content_type__in=[despacho_ct, orden_compra_ct]
            )
            # Agregar permiso de ver productos (para actualizar stock)
            permisos_bodeguero |= Permission.objects.filter(
                content_type=ContentType.objects.get_for_model(Producto),
                codename='view_producto'
            )
            bodeguero_group.permissions.set(permisos_bodeguero)
            self.stdout.write(self.style.SUCCESS('✓ Grupo Bodeguero creado'))
        
        # GRUPO: ADMIN FINANCIERO
        admin_fin_group, created = Group.objects.get_or_create(name='Admin Financiero')
        if created:
            # Permisos para finanzas y devoluciones
            movimiento_ct = ContentType.objects.get_for_model(MovimientoFinanciero)
            devolucion_ct = ContentType.objects.get_for_model(Devolucion)
            orden_ct = ContentType.objects.get_for_model(OrdenPedido)
            
            permisos_admin_fin = Permission.objects.filter(
                content_type__in=[movimiento_ct, devolucion_ct]
            )
            # Agregar permisos de ver órdenes
            permisos_admin_fin |= Permission.objects.filter(
                content_type=orden_ct,
                codename='view_ordenpedido'
            )
            admin_fin_group.permissions.set(permisos_admin_fin)
            self.stdout.write(self.style.SUCCESS('✓ Grupo Admin Financiero creado'))
        
        # GRUPO: CLIENTE (sin permisos de admin)
        cliente_group, created = Group.objects.get_or_create(name='Cliente')
        if created:
            # Los clientes no tienen permisos de admin, solo usan la web
            self.stdout.write(self.style.SUCCESS('✓ Grupo Cliente creado (sin permisos de admin)'))
        
        self.stdout.write(self.style.SUCCESS('\n¡Grupos creados exitosamente!'))
        self.stdout.write('\nResumen de permisos:')
        self.stdout.write('- Cliente: Sin acceso al admin')
        self.stdout.write('- Vendedor: Gestiona productos y categorías')
        self.stdout.write('- Bodeguero: Gestiona despachos y órdenes de compra')
        self.stdout.write('- Admin Financiero: Gestiona finanzas y devoluciones')
        self.stdout.write('- Admin General: Acceso total (superusuario)')
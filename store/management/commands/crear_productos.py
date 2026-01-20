# store/management/commands/crear_productos.py
from django.core.management.base import BaseCommand
from store.models import Categoria, Producto

class Command(BaseCommand):
    help = 'Crea categorías y productos de ejemplo para la tienda'

    def handle(self, *args, **kwargs):
        self.stdout.write('Creando categorías y productos...')
        
        # Limpiar datos existentes (opcional)
        # Producto.objects.all().delete()
        # Categoria.objects.all().delete()
        
        # Crear Categorías
        categorias_data = [
            {
                'nombre': 'Ropa Técnica',
                'descripcion': 'Ropa especializada para alta montaña'
            },
            {
                'nombre': 'Calzado',
                'descripcion': 'Botas y zapatos para trekking'
            },
            {
                'nombre': 'Equipamiento',
                'descripcion': 'Equipos para montañismo'
            },
            {
                'nombre': 'Camping',
                'descripcion': 'Todo para acampar'
            },
        ]
        
        categorias = {}
        for cat_data in categorias_data:
            cat, created = Categoria.objects.get_or_create(
                nombre=cat_data['nombre'],
                defaults={'descripcion': cat_data['descripcion']}
            )
            categorias[cat_data['nombre']] = cat
            if created:
                self.stdout.write(f'✓ Categoría: {cat.nombre}')
        
        # Crear Productos (16 productos, 4 por categoría)
        productos_data = [
            # ROPA TÉCNICA (4 productos)
            {
                'nombre': 'Chaqueta Impermeable The North Face',
                'descripcion': 'Chaqueta técnica con Gore-Tex, ideal para alta montaña. Resistente al viento y agua.',
                'categoria': 'Ropa Técnica',
                'precio': 289.99,
                'stock': 15
            },
            {
                'nombre': 'Pantalón Softshell Columbia',
                'descripcion': 'Pantalón softshell resistente al viento. Perfecto para trekking y escalada.',
                'categoria': 'Ropa Técnica',
                'precio': 149.99,
                'stock': 20
            },
            {
                'nombre': 'Guantes Térmicos Black Diamond',
                'descripcion': 'Guantes impermeables para temperaturas extremas. Aislamiento térmico Primaloft.',
                'categoria': 'Ropa Técnica',
                'precio': 79.99,
                'stock': 30
            },
            {
                'nombre': 'Gorro de Lana Patagonia',
                'descripcion': 'Gorro térmico de lana merino. Ligero y cálido para alta montaña.',
                'categoria': 'Ropa Técnica',
                'precio': 34.99,
                'stock': 40
            },
            
            # CALZADO (4 productos)
            {
                'nombre': 'Botas Montaña Salomon Quest 4D',
                'descripcion': 'Botas impermeables con membrana Gore-Tex. Soporte de tobillo y suela Contagrip.',
                'categoria': 'Calzado',
                'precio': 249.99,
                'stock': 12
            },
            {
                'nombre': 'Botas Escalada La Sportiva Nepal',
                'descripcion': 'Botas técnicas para alta montaña. Compatibles con crampones automáticos.',
                'categoria': 'Calzado',
                'precio': 499.99,
                'stock': 8
            },
            {
                'nombre': 'Zapatillas Trekking Merrell Moab',
                'descripcion': 'Zapatillas ligeras para trekking. Suela Vibram y membrana impermeable.',
                'categoria': 'Calzado',
                'precio': 139.99,
                'stock': 25
            },
            {
                'nombre': 'Crampones Petzl Vasak',
                'descripcion': 'Crampones de acero para glaciar y nieve dura. Sistema de fijación universal.',
                'categoria': 'Calzado',
                'precio': 189.99,
                'stock': 10
            },
            
            # EQUIPAMIENTO (4 productos)
            {
                'nombre': 'Piolet Black Diamond Raven',
                'descripcion': 'Piolet clásico de acero. Longitud 60cm, ideal para trekking en glaciares.',
                'categoria': 'Equipamiento',
                'precio': 129.99,
                'stock': 18
            },
            {
                'nombre': 'Mochila 65L Osprey Atmos',
                'descripcion': 'Mochila de trekking con sistema Anti-Gravity. Ventilación y comodidad superiores.',
                'categoria': 'Equipamiento',
                'precio': 279.99,
                'stock': 10
            },
            {
                'nombre': 'Bastones Trekking Leki Makalu',
                'descripcion': 'Bastones ajustables de aluminio. Sistema anti-shock y empuñadura ergonómica.',
                'categoria': 'Equipamiento',
                'precio': 89.99,
                'stock': 22
            },
            {
                'nombre': 'Lámpara Frontal Petzl Actik',
                'descripcion': 'Lámpara frontal LED 450 lúmenes. Recargable USB, resistente al agua.',
                'categoria': 'Equipamiento',
                'precio': 59.99,
                'stock': 35
            },
            
            # CAMPING (4 productos)
            {
                'nombre': 'Carpa 3 Personas MSR Hubba',
                'descripcion': 'Carpa ultraligera 3 estaciones. Fácil montaje y excelente ventilación.',
                'categoria': 'Camping',
                'precio': 449.99,
                'stock': 8
            },
            {
                'nombre': 'Saco Dormir Mountain Hardwear',
                'descripcion': 'Saco de dormir -15°C. Relleno sintético, compacto y ligero.',
                'categoria': 'Camping',
                'precio': 199.99,
                'stock': 15
            },
            {
                'nombre': 'Colchoneta Therm-a-Rest',
                'descripcion': 'Colchoneta inflable autoinflable. R-Value 5.7 para temperaturas bajas.',
                'categoria': 'Camping',
                'precio': 169.99,
                'stock': 20
            },
            {
                'nombre': 'Cuerda Dinámica 60m Mammut',
                'descripcion': 'Cuerda dinámica profesional para escalada. Certificación UIAA, diámetro 9.5mm, resistente y duradera.',
                'categoria': 'Camping',
                'precio': 179.99,
                'stock': 12
            },
        ]
        
        for prod_data in productos_data:
            cat = categorias[prod_data['categoria']]
            producto, created = Producto.objects.get_or_create(
                nombre=prod_data['nombre'],
                defaults={
                    'descripcion': prod_data['descripcion'],
                    'categoria': cat,
                    'precio': prod_data['precio'],
                    'stock': prod_data['stock'],
                    'activo': True
                }
            )
            if created:
                self.stdout.write(f'  ✓ Producto: {producto.nombre}')
        
        self.stdout.write(self.style.SUCCESS('\n¡Productos creados exitosamente!'))
        self.stdout.write(f'Total categorías: {Categoria.objects.count()}')
        self.stdout.write(f'Total productos: {Producto.objects.count()}')
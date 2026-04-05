from decimal import Decimal
from django.test import TestCase
from django.core.exceptions import ValidationError
from tienda.models import Cliente, Pelicula, Categoria

class ClienteModelTest(TestCase):
    def test_dni_exactamente_8_caracteres(self):
        # DNI corto falla MinLengthValidator
        cliente_corto = Cliente(nombre="Test Corto", dni="1234567", email="corto@test.com")
        with self.assertRaises(ValidationError):
            cliente_corto.full_clean()
        
        # DNI largo falla max_length en la base de datos o en full_clean
        cliente_largo = Cliente(nombre="Test Largo", dni="123456789", email="largo@test.com")
        with self.assertRaises(ValidationError):
            cliente_largo.full_clean()

        # DNI correcto pasa
        cliente_ok = Cliente(nombre="Test OK", dni="87654321", email="ok@test.com")
        cliente_ok.full_clean()  # No debería arrojar excepción

    def test_dni_unico(self):
        Cliente.objects.create(nombre="Original", dni="11111111", email="original@test.com")
        cliente_duplicado = Cliente(nombre="Duplicado", dni="11111111", email="duplicado@test.com")
        with self.assertRaises(ValidationError):
            cliente_duplicado.full_clean()

class PeliculaModelTest(TestCase):
    def setUp(self):
        self.categoria = Categoria.objects.create(nombre="Acción", descripcion="Test")

    def test_anio_valido(self):
        # Fallo por ser anterior a 1900
        pelicula_antigua = Pelicula(titulo="Peli Antigua", anio=1899, precio_alquiler=Decimal("5.00"), categoria=self.categoria)
        with self.assertRaises(ValidationError):
            pelicula_antigua.full_clean()

        # Pasa validación por año correcto
        pelicula_ok = Pelicula(titulo="Peli Fina", anio=1900, precio_alquiler=Decimal("5.00"), categoria=self.categoria)
        pelicula_ok.full_clean()

    def test_precio_positivo(self):
        pelicula_gratis = Pelicula(titulo="Peli Barata", anio=2020, precio_alquiler=Decimal("-1.00"), categoria=self.categoria)
        with self.assertRaises(ValidationError):
            pelicula_gratis.full_clean()

        pelicula_cero = Pelicula(titulo="Gratis de verdad", anio=2021, precio_alquiler=Decimal("0.00"), categoria=self.categoria)
        pelicula_cero.full_clean() # No debe arrojar error (Decimal("0") es válido, la validación es >=0)

    def test_titulo_anio_unicos(self):
        Pelicula.objects.create(titulo="Inception", anio=2010, precio_alquiler=Decimal("10.00"), categoria=self.categoria)
        pelicula_duplicada = Pelicula(titulo="Inception", anio=2010, precio_alquiler=Decimal("5.00"), categoria=self.categoria)
        with self.assertRaises(ValidationError):
            pelicula_duplicada.full_clean()


from django.test import Client
from django.urls import reverse

class ViewTest(TestCase):
    def test_index_view(self):
        client = Client()
        response = client.get(reverse('index'))
        self.assertEqual(response.status_code, 200)

class CsvExportTest(TestCase):
    def test_exportar_clientes_csv(self):
        client = Client()
        Cliente.objects.create(nombre="Juan", dni="77777777", email="juan@test.com", telefono="123456")
        
        response = client.get(reverse("cliente_export_csv"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv")
        
        content = response.content.decode("utf-8")
        # Verificar el encabezado esperado
        self.assertIn("Nombre,DNI,Email,Telefono", content)
        # Verificar que el dato esté en el CSV
        self.assertIn("Juan,77777777,juan@test.com,123456", content)


    def test_categoria_list_view(self):
        client = Client()
        response = client.get(reverse('categoria_list'))
        self.assertEqual(response.status_code, 200)

from decimal import Decimal
from datetime import timedelta
from django.core.validators import MinValueValidator, MinLengthValidator
from django.db import models
from django.utils import timezone
from django.utils.text import slugify


class Categoria(models.Model):
    nombre = models.CharField(max_length=80, unique=True)
    descripcion = models.TextField(blank=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self) -> str:
        return self.nombre


class MetodoPago(models.Model):
    nombre = models.CharField(max_length=50, unique=True)
    descripcion = models.TextField(blank=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self) -> str:
        return self.nombre


class Cliente(models.Model):
    nombre = models.CharField(max_length=120)
    dni = models.CharField(max_length=8, unique=True, validators=[MinLengthValidator(8)])
    email = models.EmailField(blank=True, null=True, unique=True)
    telefono = models.CharField(max_length=30, blank=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self) -> str:
        return self.nombre


class Pelicula(models.Model):
    titulo = models.CharField(max_length=200)
    anio = models.PositiveIntegerField(validators=[MinValueValidator(1900)], verbose_name="Año")
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, related_name="peliculas")
    precio_alquiler = models.DecimalField(max_digits=8, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    stock = models.IntegerField(default=0, verbose_name="Stock disponible")
    slug = models.SlugField(unique=True, blank=True)
    duracion_minutos = models.PositiveIntegerField(validators=[MinValueValidator(1)], null=True, blank=True, verbose_name="Duración (min)")
    director = models.CharField(max_length=150, blank=True)
    pais_origen = models.CharField(max_length=100, blank=True, verbose_name="País de origen")
    is_active = models.BooleanField(default=True, verbose_name="Activo")

    class Meta:
        ordering = ["titulo", "anio"]
        unique_together = [("titulo", "anio")]

    def __str__(self) -> str:
        return f"{self.titulo} ({self.anio})"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = f"jordan-21-{slugify(self.titulo)}"
        if self.pk:
            try:
                old_pelicula = Pelicula.objects.get(pk=self.pk)
                if old_pelicula.precio_alquiler != self.precio_alquiler:
                    HistorialPrecioPelicula.objects.create(
                        pelicula=self,
                        precio_anterior=old_pelicula.precio_alquiler,
                        precio_nuevo=self.precio_alquiler
                    )
            except Pelicula.DoesNotExist:
                pass
        super().save(*args, **kwargs)


class HistorialPrecioPelicula(models.Model):
    pelicula = models.ForeignKey(Pelicula, on_delete=models.CASCADE, related_name="historial_precios")
    precio_anterior = models.DecimalField(max_digits=8, decimal_places=2)
    precio_nuevo = models.DecimalField(max_digits=8, decimal_places=2)
    fecha_cambio = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha_cambio"]

    def __str__(self) -> str:
        return f"Historial {self.pelicula.titulo}: {self.precio_anterior} -> {self.precio_nuevo}"



class AlquilerManager(models.Manager):
    def vencidos(self):
        """
        Retorna los alquileres vencidos (pendientes y con fecha pasada).
        Se considera fecha pasada si supera los 3 días de máximo retraso.
        """
        limite_fecha = timezone.localdate() - timedelta(days=3)
        return self.filter(pagado=False, fecha_alquiler__lt=limite_fecha)


class Alquiler(models.Model):
    ESTADO_CHOICES = [
        ("pendiente", "Pendiente"),
        ("pagado", "Pagado"),
        ("anulado", "Anulado"),
    ]

    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE, related_name="alquileres")
    pelicula = models.ForeignKey(Pelicula, on_delete=models.PROTECT, related_name="alquileres")
    metodo_pago = models.ForeignKey(MetodoPago, on_delete=models.SET_NULL, null=True, blank=True, related_name="alquileres")

    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default="pendiente")
    fecha_pago = models.DateTimeField(blank=True, null=True, verbose_name="Fecha de pago")

    # Usamos default para que la simulación pueda fijar fechas explícitas.
    fecha_alquiler = models.DateField(default=timezone.localdate)
    fecha_devolucion = models.DateField(blank=True, null=True)
    pagado = models.BooleanField(default=False)

    # Guardamos el precio en el momento del alquiler para que no cambie si cambia la película.
    precio = models.DecimalField(max_digits=8, decimal_places=2, blank=True, null=True)

    objects = AlquilerManager()

    class Meta:
        ordering = ["-fecha_alquiler", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(fecha_devolucion__isnull=True) | models.Q(fecha_devolucion__gte=models.F("fecha_alquiler")),
                name="check_fecha_devolucion_valida"
            ),
            models.UniqueConstraint(
                fields=["cliente", "pelicula", "fecha_alquiler"],
                name="unique_alquiler"
            )
        ]

    def __str__(self) -> str:
        return f"Alquiler: {self.pelicula} - {self.cliente}"

    def marcar_pagado(self, fecha_devolucion=None) -> None:
        """
        Marca el alquiler como pagado y (opcionalmente) registra la devolución.
        """
        if self.pagado or self.estado == "pagado":
            return

        if fecha_devolucion is None:
            fecha_devolucion = timezone.localdate()

        self.pagado = True
        self.estado = "pagado"
        self.fecha_pago = timezone.now()
        self.fecha_devolucion = fecha_devolucion
        self.save(update_fields=["pagado", "estado", "fecha_pago", "fecha_devolucion"])

    def save(self, *args, **kwargs):
        if self.precio is None:
            self.precio = self.pelicula.precio_alquiler
        super().save(*args, **kwargs)


class CajaDiaria(models.Model):
    fecha = models.DateField(unique=True, default=timezone.localdate)
    monto_total = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    cerrada = models.BooleanField(default=False)
    fecha_cierre = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-fecha"]

    def __str__(self) -> str:
        return f"Caja del {self.fecha} - {'Cerrada' if self.cerrada else 'Abierta'}"


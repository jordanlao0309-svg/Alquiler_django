from django.contrib import admin
from django import forms
from django.core.exceptions import ValidationError
from .models import Alquiler, Categoria, Cliente, Pelicula, HistorialPrecioPelicula, MetodoPago


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ["nombre", "descripcion"]
    search_fields = ["nombre", "descripcion"]
    list_filter = ["nombre"]


@admin.register(MetodoPago)
class MetodoPagoAdmin(admin.ModelAdmin):
    list_display = ["nombre", "descripcion"]
    search_fields = ["nombre", "descripcion"]


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ["nombre", "dni", "email", "telefono"]
    search_fields = ["nombre", "dni", "email"]
    list_filter = ["nombre"]


@admin.register(Pelicula)
class PeliculaAdmin(admin.ModelAdmin):
    list_display = ["titulo", "anio", "categoria", "precio_alquiler", "duracion_minutos", "director", "pais_origen"]
    list_filter = ["categoria", "anio", "pais_origen"]
    search_fields = ["titulo", "anio", "categoria__nombre", "director", "pais_origen"]


class AlquilerAdminForm(forms.ModelForm):
    class Meta:
        model = Alquiler
        fields = "__all__"

    def clean(self):
        cleaned_data = super().clean()
        fecha_alquiler = cleaned_data.get("fecha_alquiler")
        fecha_devolucion = cleaned_data.get("fecha_devolucion")
        pagado = cleaned_data.get("pagado")
        pelicula = cleaned_data.get("pelicula")

        if not self.instance.pk and pelicula and pelicula.stock <= 0:
            raise ValidationError(f"La película '{pelicula.titulo}' no tiene stock disponible.")

        if fecha_devolucion and fecha_alquiler:
            if fecha_devolucion < fecha_alquiler:
                raise ValidationError("La fecha de devolución no puede ser anterior a la fecha de alquiler.")
        
        if pagado and not fecha_devolucion:
            raise ValidationError("Debe especificar una fecha de devolución si el alquiler se marca como pagado.")

        return cleaned_data


@admin.register(Alquiler)
class AlquilerAdmin(admin.ModelAdmin):
    form = AlquilerAdminForm
    list_display = ["fecha_alquiler", "cliente", "pelicula", "metodo_pago", "estado", "fecha_pago", "precio", "fecha_devolucion", "pagado"]
    list_filter = ["estado", "pagado", "metodo_pago", "fecha_alquiler", "fecha_pago", "pelicula__categoria"]
    search_fields = ["cliente__nombre", "cliente__dni", "pelicula__titulo"]

    def get_readonly_fields(self, request, obj=None):
        if obj and obj.pagado:
            return ["cliente", "pelicula", "metodo_pago", "fecha_alquiler", "fecha_devolucion", "pagado", "precio", "estado", "fecha_pago"]
        return super().get_readonly_fields(request, obj)

@admin.register(HistorialPrecioPelicula)
class HistorialPrecioPeliculaAdmin(admin.ModelAdmin):
    list_display = ["pelicula", "precio_anterior", "precio_nuevo", "fecha_cambio"]
    list_filter = ["fecha_cambio", "pelicula__categoria"]
    search_fields = ["pelicula__titulo"]
    readonly_fields = ["pelicula", "precio_anterior", "precio_nuevo", "fecha_cambio"]


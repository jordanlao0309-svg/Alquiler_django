from __future__ import annotations

import datetime

from django import forms
from django.conf import settings

from .models import Alquiler, Categoria, Cliente, Pelicula


class CategoriaForm(forms.ModelForm):
    class Meta:
        model = Categoria
        fields = ["nombre", "descripcion"]
        help_texts = {
            "nombre": "Nombre corto e identificativo.",
            "descripcion": "Descripción opcional.",
        }


class ClienteForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ["nombre", "email", "telefono"]
        help_texts = {
            "email": "Debe ser único y válido.",
            "telefono": "Opcional.",
        }


class PeliculaForm(forms.ModelForm):
    class Meta:
        model = Pelicula
        fields = ["titulo", "anio", "categoria", "precio_alquiler"]
        help_texts = {
            "precio_alquiler": "No puede ser menor al sistema.",
            "anio": "No puede ser un año futuro.",
        }

    def clean_titulo(self):
        titulo = self.cleaned_data.get("titulo", "")
        if titulo:
            titulo = titulo.strip()
        if not titulo:
            raise forms.ValidationError("El título no puede estar vacío.")
        return titulo

    def clean_precio_alquiler(self):
        precio = self.cleaned_data.get("precio_alquiler")
        minimo = getattr(settings, "PRECIO_MINIMO_ALQUILER", 0.0)
        if precio is not None and float(precio) < minimo:
            raise forms.ValidationError(f"El precio no puede ser menor a {minimo}.")
        return precio

    def clean_anio(self):
        anio = self.cleaned_data.get("anio")
        current_year = datetime.date.today().year
        if anio and anio > current_year:
            raise forms.ValidationError(f"El año no puede ser mayor al actual ({current_year}).")
        return anio


class AlquilerCreateForm(forms.ModelForm):
    class Meta:
        model = Alquiler
        fields = ["cliente", "pelicula"]
        help_texts = {
            "cliente": "Seleccione el cliente.",
            "pelicula": "Se restará 1 unidad de stock.",
        }

    def clean(self):
        cleaned_data = super().clean()
        pelicula = cleaned_data.get("pelicula")
        if pelicula and pelicula.stock <= 0:
            raise forms.ValidationError(f"La película '{pelicula.titulo}' no tiene stock disponible (es <= 0).")
        return cleaned_data


class MarcarPagadoForm(forms.Form):
    fecha_devolucion = forms.DateField(
        required=False,
        label="Fecha de devolución (opcional)",
        widget=forms.DateInput(attrs={"type": "date"}),
    )

    def __init__(self, *args, **kwargs):
        self.alquiler = kwargs.pop("alquiler", None)
        super().__init__(*args, **kwargs)

    def clean_fecha_devolucion(self):
        fecha_devolucion = self.cleaned_data.get("fecha_devolucion")
        if fecha_devolucion and self.alquiler:
            if fecha_devolucion < self.alquiler.fecha_alquiler.date():
                raise forms.ValidationError("La devolución no puede ser anterior al alquiler original.")
        return fecha_devolucion


class SimularVentasForm(forms.Form):
    numero_ventas = forms.IntegerField(min_value=1, max_value=200, label="Cantidad de ventas a simular")
    desde = forms.DateField(required=False, label="Desde (opcional)", widget=forms.DateInput(attrs={"type": "date"}))
    hasta = forms.DateField(required=False, label="Hasta (opcional)", widget=forms.DateInput(attrs={"type": "date"}))

    def clean(self):
        cleaned = super().clean()
        desde = cleaned.get("desde")
        hasta = cleaned.get("hasta")

        if desde and hasta and desde > hasta:
            raise forms.ValidationError("La fecha 'Desde' no puede ser posterior a 'Hasta'.")

        if not desde and not hasta:
            today = datetime.date.today()
            cleaned["desde"] = today
            cleaned["hasta"] = today

        return cleaned

class RangoFechasForm(forms.Form):
    desde = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    hasta = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))

class AlquilerSearchForm(forms.Form):
    cliente = forms.ModelChoiceField(queryset=Cliente.objects.all(), required=False, label="Cliente")
    pagado = forms.ChoiceField(choices=[('', 'Todos'), ('1', 'Pagados'), ('0', 'Pendientes')], required=False, label="Estado de pago")

class CobroMasivoForm(forms.Form):
    ids = forms.CharField(label="IDs de Alquileres", help_text="Ingrese los IDs separados por comas (ej. 1,2,3).")

class ImportarClientesCSVForm(forms.Form):
    archivo_csv = forms.FileField(label="Archivo CSV de Clientes", help_text="Formato: nombre,email,telefono")

class ActualizarPreciosLoteForm(forms.Form):
    categoria = forms.ModelChoiceField(queryset=Categoria.objects.all(), label="Categoría", required=False, empty_label="Todas las categorías")
    porcentaje = forms.FloatField(label="Aumento (%)", help_text="Ingrese el porcentaje a aumentar (ej. 10.5). Usar negativos para descuento.")

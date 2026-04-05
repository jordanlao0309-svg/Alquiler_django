import csv
import datetime
import random

from django.db.models import Sum, Count, Avg
from django.db.models.functions import TruncDate
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django.contrib.admin.models import LogEntry
from django.contrib import messages
from django.views import View
from django.contrib.auth.mixins import AccessMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.views.generic import CreateView, DeleteView, ListView, UpdateView, DetailView, FormView, TemplateView
from .models import CajaDiaria

from .forms import AlquilerCreateForm, MarcarPagadoForm, SimularVentasForm, RangoFechasForm
from .models import Alquiler, Categoria, Cliente, Pelicula




class AuthRequiredMixin(AccessMixin):
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        return super().dispatch(request, *args, **kwargs)

class PaginacionOrdenamientoMixin:
    paginate_by = 10
    def get_ordering(self):
        ordering = self.request.GET.get('sort')
        if ordering:
            return ordering
        return super().get_ordering()


class AuthRequiredMixin(AccessMixin):
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        return super().dispatch(request, *args, **kwargs)

class PaginacionOrdenamientoMixin:
    paginate_by = 10
    def get_ordering(self):
        ordering = self.request.GET.get('sort')
        if ordering:
            return ordering
        return super().get_ordering()

class ModelCRUDMixin(SuccessMessageMixin):
    def get_success_url(self):
        next_url = self.request.GET.get('next')
        if next_url: return next_url
        return super().get_success_url()

class BreadcrumbMixin:
    custom_breadcrumbs = []
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if hasattr(super(), "get_context_data"):
            # Ensure custom_breadcrumbs is passed directly if needed.
            context["breadcrumbs"] = self.custom_breadcrumbs
        return context



@method_decorator(cache_page(60), name="dispatch")
class DashboardTemplateView(BreadcrumbMixin, TemplateView):
    template_name = "tienda/index.html"
    custom_breadcrumbs = [("Inicio", "")]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["total_peliculas"] = Pelicula.objects.filter(is_active=True).count()
        context["total_clientes"] = Cliente.objects.count()
        context["alquileres_pendientes"] = Alquiler.objects.filter(pagado=False).count()
        context["ingresos"] = Alquiler.objects.filter(pagado=True).aggregate(total=Sum("precio")).get("total") or 0
        context["ingresos_por_categoria"] = Alquiler.objects.filter(pagado=True).values("pelicula__categoria__nombre").annotate(total=Sum("precio")).order_by("-total")
        context["clientes_sin_alquileres"] = Cliente.objects.annotate(num_alquileres=Count("alquileres")).filter(num_alquileres=0)
        context["ticket_promedio"] = Alquiler.objects.filter(pagado=True).aggregate(promedio=Avg("precio")).get("promedio") or 0
        return context

class CategoriaListView(BreadcrumbMixin, ListView):
    custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Categorías', '')]
    model = Categoria
    template_name = "tienda/categoria_list.html"
    context_object_name = "categorias"


class CategoriaCreateView(ModelCRUDMixin, BreadcrumbMixin, CreateView):
    success_message = "Categoría creada correctamente."
    custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Categorías', reverse_lazy('tienda:categoria_list')), ('Nuevo(a)', '')]
    model = Categoria
    form_class = None  # se usa el form del modelo con campos del template
    fields = ["nombre", "descripcion"]
    template_name = "tienda/categoria_form.html"
    success_url = reverse_lazy("tienda:categoria_list")


class CategoriaUpdateView(ModelCRUDMixin, BreadcrumbMixin, UpdateView):
    success_message = "Categoría actualizada."
    custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Categorías', reverse_lazy('tienda:categoria_list')), ('Editar', '')]
    model = Categoria
    form_class = None
    fields = ["nombre", "descripcion"]
    template_name = "tienda/categoria_form.html"
    success_url = reverse_lazy("tienda:categoria_list")


class CategoriaDeleteView(BreadcrumbMixin, DeleteView):
    custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Categorías', reverse_lazy('tienda:categoria_list')), ('Eliminar', '')]
    model = Categoria
    template_name = "tienda/categoria_confirm_delete.html"
    success_url = reverse_lazy("tienda:categoria_list")


class ClienteListView(BreadcrumbMixin, ListView):
    custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Clientes', '')]
    model = Cliente
    template_name = "tienda/cliente_list.html"
    context_object_name = "clientes"


class ClienteCreateView(ModelCRUDMixin, BreadcrumbMixin, CreateView):
    success_message = "Cliente registrado."
    custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Clientes', reverse_lazy('tienda:cliente_list')), ('Nuevo(a)', '')]
    model = Cliente
    fields = ["nombre", "email", "telefono"]
    template_name = "tienda/cliente_form.html"
    success_url = reverse_lazy("tienda:cliente_list")


class ClienteUpdateView(ModelCRUDMixin, BreadcrumbMixin, UpdateView):
    success_message = "Cliente editado."
    custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Clientes', reverse_lazy('tienda:cliente_list')), ('Editar', '')]
    model = Cliente
    fields = ["nombre", "email", "telefono"]
    template_name = "tienda/cliente_form.html"
    success_url = reverse_lazy("tienda:cliente_list")


class ClienteDeleteView(BreadcrumbMixin, DeleteView):
    custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Clientes', reverse_lazy('tienda:cliente_list')), ('Eliminar', '')]
    model = Cliente
    template_name = "tienda/cliente_confirm_delete.html"
    success_url = reverse_lazy("tienda:cliente_list")


class PeliculaListView(BreadcrumbMixin, PaginacionOrdenamientoMixin, ListView):
    custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Películas', '')]
    model = Pelicula
    template_name = "tienda/pelicula_list.html"
    context_object_name = "peliculas"

    def get_queryset(self):
        qs = super().get_queryset().select_related("categoria").filter(is_active=True).filter(is_active=True)
        
        anio = self.request.GET.get('anio')
        categoria_id = self.request.GET.get('categoria')
        precio_min = self.request.GET.get('precio_min')
        precio_max = self.request.GET.get('precio_max')
        
        if anio:
            qs = qs.filter(anio=anio)
        if categoria_id:
            qs = qs.filter(categoria_id=categoria_id)
        if precio_min:
            qs = qs.filter(precio_alquiler__gte=precio_min)
        if precio_max:
            qs = qs.filter(precio_alquiler__lte=precio_max)
            
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["categorias_all"] = Categoria.objects.all()
        context["filtro_anio"] = self.request.GET.get('anio', '')
        context["filtro_categoria"] = self.request.GET.get('categoria', '')
        context["filtro_precio_min"] = self.request.GET.get('precio_min', '')
        context["filtro_precio_max"] = self.request.GET.get('precio_max', '')
        return context


class PeliculaCreateView(ModelCRUDMixin, BreadcrumbMixin, CreateView):
    success_message = "Película creada exitosamente."
    custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Películas', reverse_lazy('tienda:pelicula_list')), ('Nuevo(a)', '')]
    model = Pelicula
    fields = ["titulo", "anio", "categoria", "precio_alquiler"]
    template_name = "tienda/pelicula_form.html"
    success_url = reverse_lazy("tienda:pelicula_list")

def form_valid(self, form):
        success_url = self.request.GET.get('next', self.get_success_url())
        self.object.is_active = False
        self.object.save()
        messages.warning(self.request, "Película enviada a la papelera (Borrado lógico).")
        return redirect(success_url)

def form_valid(self, form):
        success_url = self.request.GET.get('next', self.get_success_url())
        self.object.is_active = False
        self.object.save()
        messages.warning(self.request, "Película enviada a la papelera (Borrado lógico).")
        return redirect(success_url)


class PeliculaUpdateView(ModelCRUDMixin, BreadcrumbMixin, UpdateView):
    success_message = "Película actualizada."
    custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Películas', reverse_lazy('tienda:pelicula_list')), ('Editar', '')]
    model = Pelicula
    fields = ["titulo", "anio", "categoria", "precio_alquiler"]
    template_name = "tienda/pelicula_form.html"
    success_url = reverse_lazy("tienda:pelicula_list")

def form_valid(self, form):
        success_url = self.request.GET.get('next', self.get_success_url())
        self.object.is_active = False
        self.object.save()
        messages.warning(self.request, "Película enviada a la papelera (Borrado lógico).")
        return redirect(success_url)

def form_valid(self, form):
        success_url = self.request.GET.get('next', self.get_success_url())
        self.object.is_active = False
        self.object.save()
        messages.warning(self.request, "Película enviada a la papelera (Borrado lógico).")
        return redirect(success_url)


class PeliculaDeleteView(BreadcrumbMixin, DeleteView):
    custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Películas', reverse_lazy('tienda:pelicula_list')), ('Eliminar', '')]
    model = Pelicula
    template_name = "tienda/pelicula_confirm_delete.html"
    success_url = reverse_lazy("tienda:pelicula_list")

def form_valid(self, form):
        success_url = self.request.GET.get('next', self.get_success_url())
        self.object.is_active = False
        self.object.save()
        messages.warning(self.request, "Película enviada a la papelera (Borrado lógico).")
        return redirect(success_url)

def form_valid(self, form):
        success_url = self.request.GET.get('next', self.get_success_url())
        self.object.is_active = False
        self.object.save()
        messages.warning(self.request, "Película enviada a la papelera (Borrado lógico).")
        return redirect(success_url)


class AlquilerCreateView(ModelCRUDMixin, BreadcrumbMixin, CreateView):
    success_message = "Alquiler registrado."
    custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Alquileres', reverse_lazy('tienda:alquiler_list')), ('Nuevo(a)', '')]
    model = Alquiler
    form_class = AlquilerCreateForm
    template_name = "tienda/alquiler_form.html"
    success_url = reverse_lazy("tienda:alquiler_list")

    def form_valid(self, form):
        fecha_hoy = timezone.localdate()
        caja = CajaDiaria.objects.filter(fecha=fecha_hoy, cerrada=True).first()
        if caja:
            form.add_error(None, "La caja del día está cerrada. No se pueden registrar más ventas.")
            return self.form_invalid(form)
        return super().form_valid(form)


    def form_valid(self, form):
        fecha_hoy = timezone.localdate()
        caja = CajaDiaria.objects.filter(fecha=fecha_hoy, cerrada=True).first()
        if caja:
            form.add_error(None, "La caja del día está cerrada. No se pueden registrar más ventas.")
            return self.form_invalid(form)
        return super().form_valid(form)



class AlquilerListView(BreadcrumbMixin, ListView):
    custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Alquileres', '')]
    model = Alquiler
    template_name = "tienda/alquiler_list.html"
    context_object_name = "alquileres"
    paginate_by = 20

    def get_queryset(self):
        qs = super().get_queryset().select_related("cliente", "pelicula", "pelicula__categoria")
        from .forms import AlquilerSearchForm
        form = AlquilerSearchForm(self.request.GET)
        if form.is_valid():
            pagado = form.cleaned_data.get('pagado')
            if pagado == '1':
                qs = qs.filter(pagado=True)
            elif pagado == '0':
                qs = qs.filter(pagado=False)
                
            cliente = form.cleaned_data.get('cliente')
            if cliente:
                qs = qs.filter(cliente=cliente)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        from .forms import AlquilerSearchForm
        context['search_form'] = AlquilerSearchForm(self.request.GET)
        return context


class MarcarPagadoView(View):
    template_name = "tienda/marcar_pagado.html"

    def get(self, request: HttpRequest, pk: int) -> HttpResponse:
        alquiler = get_object_or_404(Alquiler, pk=pk)
        form = MarcarPagadoForm(alquiler=alquiler)
        return render(request, self.template_name, {"alquiler": alquiler, "form": form, "breadcrumbs": [("Inicio", reverse_lazy("tienda:index")), ("Alquileres", reverse_lazy("tienda:alquiler_list")), ("Marcar Pagado", "")]})

    def post(self, request: HttpRequest, pk: int) -> HttpResponse:
        alquiler = get_object_or_404(Alquiler, pk=pk)
        form = MarcarPagadoForm(request.POST, alquiler=alquiler)
        if form.is_valid():
            alquiler.marcar_pagado(fecha_devolucion=form.cleaned_data.get("fecha_devolucion"))
            return redirect("tienda:alquiler_list")
        return render(request, self.template_name, {"alquiler": alquiler, "form": form, "breadcrumbs": [("Inicio", reverse_lazy("tienda:index")), ("Alquileres", reverse_lazy("tienda:alquiler_list")), ("Marcar Pagado", "")]})


class VentasListView(BreadcrumbMixin, ListView):
    custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Ventas', '')]
    model = Alquiler
    template_name = "tienda/ventas_list.html"
    context_object_name = "ventas"

    def get_queryset(self):
        return (
            Alquiler.objects.filter(pagado=True)
            .select_related("cliente", "pelicula", "pelicula__categoria")
            .order_by("-fecha_alquiler")
        )

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["total_ingresos"] = self.get_queryset().aggregate(total=Sum("precio")).get("total") or 0
        return ctx


class SimularVentasFormView(BreadcrumbMixin, FormView):
    template_name = "tienda/simular_ventas.html"
    form_class = SimularVentasForm
    success_url = reverse_lazy("tienda:ventas_list")
    custom_breadcrumbs = [("Inicio", reverse_lazy("tienda:index")), ("Ventas", reverse_lazy("tienda:ventas_list")), ("Simular Ventas", "")]

    def get_initial(self):
        return {
            "numero_ventas": 10,
            "desde": timezone.localdate(),
            "hasta": timezone.localdate(),
        }

    def form_valid(self, form):
        numero = form.cleaned_data["numero_ventas"]
        desde = form.cleaned_data["desde"]
        hasta = form.cleaned_data["hasta"]
        clientes = list(Cliente.objects.all())
        peliculas = list(Pelicula.objects.filter(is_active=True))
        if not clientes or not peliculas:
            form.add_error(None, "Necesitas al menos 1 cliente y 1 película activa para simular.")
            return self.form_invalid(form)

        delta_dias = (hasta - desde).days if hasta >= desde else 0
        import random
        import datetime
        for _ in range(numero):
            cliente = random.choice(clientes)
            pelicula = random.choice(peliculas)
            offset = random.randint(0, max(delta_dias, 0))
            fecha_alquiler = desde + datetime.timedelta(days=offset)
            fecha_devolucion = fecha_alquiler + datetime.timedelta(days=random.randint(0, 7))
            Alquiler.objects.create(
                cliente=cliente,
                pelicula=pelicula,
                fecha_alquiler=fecha_alquiler,
                pagado=True,
                fecha_devolucion=fecha_devolucion,
            )
        return super().form_valid(form)

def exportar_clientes_csv(request: HttpRequest) -> HttpResponse:
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="clientes.csv"'

    writer = csv.writer(response)
    writer.writerow(["Nombre", "DNI", "Email", "Telefono"])

    for cliente in Cliente.objects.all():
        writer.writerow([cliente.nombre, cliente.dni, cliente.email, cliente.telefono])

    return response

class TopPeliculasListView(BreadcrumbMixin, ListView):
    custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Top 10 Películas', '')]
    model = Pelicula
    template_name = "tienda/top_peliculas_list.html"
    context_object_name = "peliculas"

    def get_queryset(self):
        return Pelicula.objects.annotate(num_alquileres=Count('alquileres')).order_by('-num_alquileres')[:10]

class RankingClientesView(BreadcrumbMixin, ListView):
    custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Ranking de Clientes', '')]
    template_name = "tienda/ranking_clientes.html"
    context_object_name = "clientes"

    def get_queryset(self):
        mes_actual = timezone.now().month
        anio_actual = timezone.now().year
        qs = Cliente.objects.filter(
            alquileres__pagado=True,
            alquileres__fecha_pago__month=mes_actual,
            alquileres__fecha_pago__year=anio_actual
        ).annotate(
            gasto_total=Sum('alquileres__precio')
        ).order_by('-gasto_total')
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["mes_actual"] = timezone.now().month
        context["anio_actual"] = timezone.now().year
        return context

class ReporteVentasPorDiaView(BreadcrumbMixin, View):
    custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Ventas por Día', '')]
    
    def get(self, request):
        form = RangoFechasForm(request.GET or None)
        if form.is_valid():
            desde = form.cleaned_data['desde']
            hasta = form.cleaned_data['hasta']
        else:
            hasta = timezone.localdate()
            desde = hasta - datetime.timedelta(days=30)
            form = RangoFechasForm(initial={'desde': desde, 'hasta': hasta})

        ventas_por_dia = list(
            Alquiler.objects.filter(pagado=True, fecha_pago__date__range=[desde, hasta])
            .annotate(dia=TruncDate('fecha_pago'))
            .values('dia')
            .annotate(total=Sum('precio'))
            .order_by('-dia')
        )

        return render(request, "tienda/ventas_por_dia.html", {
            "form": form,
            "ventas_por_dia": ventas_por_dia,
            "desde": desde,
            "hasta": hasta,
            "breadcrumbs": self.custom_breadcrumbs
        })

from .forms import CobroMasivoForm, ImportarClientesCSVForm, ActualizarPreciosLoteForm

class CobroMasivoView(BreadcrumbMixin, View):
    custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Alquileres', reverse_lazy('tienda:alquiler_list')), ('Cobro Masivo', '')]

    def get(self, request):
        form = CobroMasivoForm()
        return render(request, "tienda/alquiler_cobro_masivo.html", {"form": form, "breadcrumbs": self.custom_breadcrumbs})

    def post(self, request):
        form = CobroMasivoForm(request.POST)
        if form.is_valid():
            ids_str = form.cleaned_data.get('ids', '')
            try:
                ids = [int(i.strip()) for i in ids_str.split(',') if i.strip()]
                Alquiler.objects.filter(id__in=ids, pagado=False).update(pagado=True)
                return redirect('tienda:alquiler_list')
            except ValueError:
                form.add_error('ids', "Formato inválido. Use números separados por comas.")
        return render(request, "tienda/alquiler_cobro_masivo.html", {"form": form, "breadcrumbs": self.custom_breadcrumbs})

class ImportarClientesCSVView(BreadcrumbMixin, View):
    custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Clientes', reverse_lazy('tienda:cliente_list')), ('Importar CSV', '')]

    def get(self, request):
        form = ImportarClientesCSVForm()
        return render(request, "tienda/cliente_importar.html", {"form": form, "breadcrumbs": self.custom_breadcrumbs})

    def post(self, request):
        form = ImportarClientesCSVForm(request.POST, request.FILES)
        import csv
        from io import TextIOWrapper
        if form.is_valid():
            file = request.FILES['archivo_csv']
            try:
                csv_file = TextIOWrapper(file.file, encoding='utf-8')
                reader = csv.reader(csv_file)
                # Next skips header if exists, actually let's assume raw or skip 1
                clientes_to_create = []
                for row in reader:
                    if len(row) >= 3:
                        nombre, email, telefono = row[0].strip(), row[1].strip(), row[2].strip()
                        if not Cliente.objects.filter(email=email).exists():
                            clientes_to_create.append(Cliente(nombre=nombre, email=email, telefono=telefono))
                if clientes_to_create:
                    Cliente.objects.bulk_create(clientes_to_create, ignore_conflicts=True)
                return redirect('tienda:cliente_list')
            except Exception as e:
                form.add_error('archivo_csv', f"Error procesando CSV: {str(e)}")
        return render(request, "tienda/cliente_importar.html", {"form": form, "breadcrumbs": self.custom_breadcrumbs})

class ActualizarPreciosLoteView(BreadcrumbMixin, View):
    custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Películas', reverse_lazy('tienda:pelicula_list')), ('Actualizar Precios Lote', '')]

    def get(self, request):
        form = ActualizarPreciosLoteForm()
        return render(request, "tienda/pelicula_actualizar_precios.html", {"form": form, "breadcrumbs": self.custom_breadcrumbs})

    def post(self, request):
        form = ActualizarPreciosLoteForm(request.POST)
        if form.is_valid():
            from django.db.models import F
            categoria = form.cleaned_data.get('categoria')
            porcentaje = form.cleaned_data.get('porcentaje')
            qs = Pelicula.objects.all()
            if categoria:
                qs = qs.filter(categoria=categoria)
            
            multiplicador = 1 + (porcentaje / 100.0)
            qs.update(precio_alquiler=F('precio_alquiler') * multiplicador)
            return redirect('tienda:pelicula_list')
        return render(request, "tienda/pelicula_actualizar_precios.html", {"form": form, "breadcrumbs": self.custom_breadcrumbs})

class ClienteDetailView(BreadcrumbMixin, DetailView):
    model = Cliente
    template_name = "tienda/cliente_detail.html"
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        self.custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Clientes', reverse_lazy('tienda:cliente_list')), (self.object.nombre, '')]
        context['breadcrumbs'] = self.custom_breadcrumbs
        context['historial_alquileres'] = self.object.alquileres.all().order_by('-fecha_alquiler')
        return context

class PeliculaDetailView(BreadcrumbMixin, DetailView):
    model = Pelicula
    template_name = "tienda/pelicula_detail.html"
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        self.custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Películas', reverse_lazy('tienda:pelicula_list')), (self.object.titulo, '')]
        context['breadcrumbs'] = self.custom_breadcrumbs
        context['veces_alquilada'] = self.object.alquileres.count()
        context['ingresos_generados'] = self.object.alquileres.filter(pagado=True).aggregate(total=Sum('precio')).get('total') or 0
        return context

class RestaurarPeliculaView(BreadcrumbMixin, View):
    custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Películas Inactivas', '')]
    def get(self, request, pk=None):
        if pk:
            pelicula = get_object_or_404(Pelicula, pk=pk)
            pelicula.is_active = True
            pelicula.save()
            return redirect('tienda:pelicula_list')
        
        peliculas = Pelicula.objects.filter(is_active=False)
        return render(request, "tienda/pelicula_restaurar_list.html", {"peliculas": peliculas, "breadcrumbs": self.custom_breadcrumbs})

class CerrarCajaView(BreadcrumbMixin, View):
    custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Cerrar Caja Diaria', '')]
    
    def get(self, request):
        fecha_hoy = timezone.localdate()
        caja, created = CajaDiaria.objects.get_or_create(fecha=fecha_hoy)
        ventas_hoy = Alquiler.objects.filter(pagado=True, fecha_pago__date=fecha_hoy).aggregate(total=Sum('precio')).get('total') or 0
        return render(request, "tienda/cerrar_caja.html", {"caja": caja, "ventas_hoy": ventas_hoy, "breadcrumbs": self.custom_breadcrumbs})

    def post(self, request):
        fecha_hoy = timezone.localdate()
        caja = get_object_or_404(CajaDiaria, fecha=fecha_hoy)
        if not caja.cerrada:
            ventas_hoy = Alquiler.objects.filter(pagado=True, fecha_pago__date=fecha_hoy).aggregate(total=Sum('precio')).get('total') or 0
            caja.monto_total = ventas_hoy
            caja.cerrada = True
            caja.fecha_cierre = timezone.now()
            caja.save()
        return redirect('tienda:index')
@method_decorator(cache_page(60), name="dispatch")
class DashboardTemplateView(BreadcrumbMixin, TemplateView):
    template_name = "tienda/index.html"
    custom_breadcrumbs = [("Inicio", "")]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["total_peliculas"] = Pelicula.objects.filter(is_active=True).count()
        context["total_clientes"] = Cliente.objects.count()
        context["alquileres_pendientes"] = Alquiler.objects.filter(pagado=False).count()
        context["ingresos"] = Alquiler.objects.filter(pagado=True).aggregate(total=Sum("precio")).get("total") or 0
        context["ingresos_por_categoria"] = Alquiler.objects.filter(pagado=True).values("pelicula__categoria__nombre").annotate(total=Sum("precio")).order_by("-total")
        context["clientes_sin_alquileres"] = Cliente.objects.annotate(num_alquileres=Count("alquileres")).filter(num_alquileres=0)
        context["ticket_promedio"] = Alquiler.objects.filter(pagado=True).aggregate(promedio=Avg("precio")).get("promedio") or 0
        return context

class SimularVentasFormView(BreadcrumbMixin, FormView):
    template_name = "tienda/simular_ventas.html"
    form_class = SimularVentasForm
    success_url = reverse_lazy("tienda:ventas_list")
    custom_breadcrumbs = [("Inicio", reverse_lazy("tienda:index")), ("Ventas", reverse_lazy("tienda:ventas_list")), ("Simular Ventas", "")]

    def get_initial(self):
        return {
            "numero_ventas": 10,
            "desde": timezone.localdate(),
            "hasta": timezone.localdate(),
        }

    def form_valid(self, form):
        numero = form.cleaned_data["numero_ventas"]
        desde = form.cleaned_data["desde"]
        hasta = form.cleaned_data["hasta"]
        clientes = list(Cliente.objects.all())
        peliculas = list(Pelicula.objects.filter(is_active=True))
        if not clientes or not peliculas:
            form.add_error(None, "Necesitas al menos 1 cliente y 1 película activa para simular.")
            return self.form_invalid(form)

        delta_dias = (hasta - desde).days if hasta >= desde else 0
        import random
        import datetime
        for _ in range(numero):
            cliente = random.choice(clientes)
            pelicula = random.choice(peliculas)
            offset = random.randint(0, max(delta_dias, 0))
            fecha_alquiler = desde + datetime.timedelta(days=offset)
            fecha_devolucion = fecha_alquiler + datetime.timedelta(days=random.randint(0, 7))
            Alquiler.objects.create(
                cliente=cliente,
                pelicula=pelicula,
                fecha_alquiler=fecha_alquiler,
                pagado=True,
                fecha_devolucion=fecha_devolucion,
            )
        return super().form_valid(form)



class ClienteDetailView(BreadcrumbMixin, DetailView):
    model = Cliente
    template_name = "tienda/cliente_detail.html"
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        self.custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Clientes', reverse_lazy('tienda:cliente_list')), (self.object.nombre, '')]
        context['breadcrumbs'] = self.custom_breadcrumbs
        context['historial_alquileres'] = self.object.alquileres.all().order_by('-fecha_alquiler')
        return context

class PeliculaDetailView(BreadcrumbMixin, DetailView):
    model = Pelicula
    template_name = "tienda/pelicula_detail.html"
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        self.custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Películas', reverse_lazy('tienda:pelicula_list')), (self.object.titulo, '')]
        context['breadcrumbs'] = self.custom_breadcrumbs
        context['veces_alquilada'] = self.object.alquileres.count()
        context['ingresos_generados'] = self.object.alquileres.filter(pagado=True).aggregate(total=Sum('precio')).get('total') or 0
        return context

class RestaurarPeliculaView(BreadcrumbMixin, View):
    custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Películas Inactivas', '')]
    def get(self, request, pk=None):
        if pk:
            pelicula = get_object_or_404(Pelicula, pk=pk)
            pelicula.is_active = True
            pelicula.save()
            return redirect('tienda:pelicula_list')
        
        peliculas = Pelicula.objects.filter(is_active=False)
        return render(request, "tienda/pelicula_restaurar_list.html", {"peliculas": peliculas, "breadcrumbs": self.custom_breadcrumbs})

class CerrarCajaView(AuthRequiredMixin, BreadcrumbMixin, View):
    custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Cerrar Caja Diaria', '')]
    
    def get(self, request):
        fecha_hoy = timezone.localdate()
        caja, created = CajaDiaria.objects.get_or_create(fecha=fecha_hoy)
        ventas_hoy = Alquiler.objects.filter(pagado=True, fecha_pago__date=fecha_hoy).aggregate(total=Sum('precio')).get('total') or 0
        return render(request, "tienda/cerrar_caja.html", {"caja": caja, "ventas_hoy": ventas_hoy, "breadcrumbs": self.custom_breadcrumbs})

    def post(self, request):
        fecha_hoy = timezone.localdate()
        caja = get_object_or_404(CajaDiaria, fecha=fecha_hoy)
        if not caja.cerrada:
            ventas_hoy = Alquiler.objects.filter(pagado=True, fecha_pago__date=fecha_hoy).aggregate(total=Sum('precio')).get('total') or 0
            caja.monto_total = ventas_hoy
            caja.cerrada = True
            caja.fecha_cierre = timezone.now()
            caja.save()
        return redirect('tienda:index')

class AuditoriaListView(AuthRequiredMixin, BreadcrumbMixin, ListView):
    custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Auditoría', '')]
    model = LogEntry
    template_name = "tienda/auditoria_list.html"
    context_object_name = "logs"
    paginate_by = 30
    def get_queryset(self):
        return LogEntry.objects.all()

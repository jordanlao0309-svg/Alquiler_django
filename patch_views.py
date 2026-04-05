import re

with open('tienda/views.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Add imports
content = content.replace('from django.views.generic import CreateView, DeleteView, ListView, UpdateView',
                          'from django.contrib.auth.mixins import AccessMixin\nfrom django.views.generic import CreateView, DeleteView, ListView, UpdateView, DetailView, FormView, TemplateView\nfrom .models import CajaDiaria')

# Reto 32, 33 Mixins
mixins_code = """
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
"""
content = content.replace('class BreadcrumbMixin:', mixins_code + '\nclass BreadcrumbMixin:')

# Reto 37 replace index
index_code = """
def index(request: HttpRequest) -> HttpResponse:
"""
end_index = content.find('def index')
end_index_end = content.find('class CategoriaListView', end_index)
dashboard_class = """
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

"""
content = content[:end_index] + dashboard_class + content[end_index_end:]

# Update PeliculaListView filter is_active
content = content.replace('qs = super().get_queryset().select_related("categoria")', 'qs = super().get_queryset().select_related("categoria").filter(is_active=True)')

# PeliculaDeleteView borrado logico
pelicula_delete = """    def form_valid(self, form):
        success_url = self.get_success_url()
        self.object.is_active = False
        self.object.save()
        return redirect(success_url)"""
content = content.replace('    success_url = reverse_lazy("pelicula_list")', '    success_url = reverse_lazy("pelicula_list")\n\n' + pelicula_delete)

# AlquilerCreateView validation
alquiler_create = """
    def form_valid(self, form):
        fecha_hoy = timezone.localdate()
        caja = CajaDiaria.objects.filter(fecha=fecha_hoy, cerrada=True).first()
        if caja:
            form.add_error(None, "La caja del día está cerrada. No se pueden registrar más ventas.")
            return self.form_invalid(form)
        return super().form_valid(form)
"""
content = content.replace('    success_url = reverse_lazy("alquiler_list")', '    success_url = reverse_lazy("alquiler_list")\n' + alquiler_create)

# Replace simular_ventas
simular_code = """class SimularVentasFormView(BreadcrumbMixin, FormView):
    template_name = "tienda/simular_ventas.html"
    form_class = SimularVentasForm
    success_url = reverse_lazy("ventas_list")
    custom_breadcrumbs = [("Inicio", reverse_lazy("index")), ("Ventas", reverse_lazy("ventas_list")), ("Simular Ventas", "")]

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
"""
start_simular = content.find('def simular_ventas')
end_simular = content.find('def exportar_clientes_csv', start_simular)
content = content[:start_simular] + simular_code + '\n' + content[end_simular:]

# Add Detail Views and Custom Views at the end
additional_views = """
class ClienteDetailView(BreadcrumbMixin, DetailView):
    model = Cliente
    template_name = "tienda/cliente_detail.html"
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        self.custom_breadcrumbs = [('Inicio', reverse_lazy('index')), ('Clientes', reverse_lazy('cliente_list')), (self.object.nombre, '')]
        context['breadcrumbs'] = self.custom_breadcrumbs
        context['historial_alquileres'] = self.object.alquileres.all().order_by('-fecha_alquiler')
        return context

class PeliculaDetailView(BreadcrumbMixin, DetailView):
    model = Pelicula
    template_name = "tienda/pelicula_detail.html"
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        self.custom_breadcrumbs = [('Inicio', reverse_lazy('index')), ('Películas', reverse_lazy('pelicula_list')), (self.object.titulo, '')]
        context['breadcrumbs'] = self.custom_breadcrumbs
        context['veces_alquilada'] = self.object.alquileres.count()
        context['ingresos_generados'] = self.object.alquileres.filter(pagado=True).aggregate(total=Sum('precio')).get('total') or 0
        return context

class RestaurarPeliculaView(BreadcrumbMixin, View):
    custom_breadcrumbs = [('Inicio', reverse_lazy('index')), ('Películas Inactivas', '')]
    def get(self, request, pk=None):
        if pk:
            pelicula = get_object_or_404(Pelicula, pk=pk)
            pelicula.is_active = True
            pelicula.save()
            return redirect('pelicula_list')
        
        peliculas = Pelicula.objects.filter(is_active=False)
        return render(request, "tienda/pelicula_restaurar_list.html", {"peliculas": peliculas, "breadcrumbs": self.custom_breadcrumbs})

class CerrarCajaView(BreadcrumbMixin, View):
    custom_breadcrumbs = [('Inicio', reverse_lazy('index')), ('Cerrar Caja Diaria', '')]
    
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
        return redirect('index')
"""
content += additional_views

with open('tienda/views.py', 'w', encoding='utf-8') as f:
    f.write(content)

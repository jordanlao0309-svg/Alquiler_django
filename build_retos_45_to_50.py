import os
import re

def write_templates():
    os.makedirs('templates', exist_ok=True)
    
    # 404
    t404 = """{% extends "base.html" %}
{% block title %}Página no encontrada{% endblock %}
{% block content %}
<div style="text-align:center; margin-top:50px;">
    <h1>404 - Not Found</h1>
    <p>Lo sentimos, no pudimos encontrar esa página.</p>
    <a href="{% url 'tienda:index' %}" class="btn">Ir al Inicio</a>
</div>
{% endblock %}"""
    with open('templates/404.html', 'w', encoding='utf-8') as f: f.write(t404)

    # 500
    t500 = """{% extends "base.html" %}
{% block title %}Error de Sistema{% endblock %}
{% block content %}
<div style="text-align:center; margin-top:50px;">
    <h1>500 - Server Error</h1>
    <p>Ocurrió un error inesperado. Nuestro equipo ha sido notificado.</p>
    <a href="{% url 'tienda:index' %}" class="btn">Ir al Inicio</a>
</div>
{% endblock %}"""
    with open('templates/500.html', 'w', encoding='utf-8') as f: f.write(t500)

    # Auditoria Template (Reto 49)
    auditoria = """{% extends "base.html" %}
{% block title %}Auditoría{% endblock %}
{% block content %}
<h2>Auditoría de Acciones</h2>
<div class="card">
    <table>
        <thead>
            <tr>
                <th>Fecha</th>
                <th>Usuario</th>
                <th>Acción</th>
                <th>Objeto</th>
            </tr>
        </thead>
        <tbody>
            {% for log in logs %}
            <tr>
                <td>{{ log.action_time|date:"d/m/Y H:i" }}</td>
                <td>{{ log.user.username }}</td>
                <td>
                    {% if log.action_flag == 1 %}Añadido{% elif log.action_flag == 2 %}Modificado{% else %}Eliminado{% endif %}
                </td>
                <td>{{ log.object_repr }}</td>
            </tr>
            {% empty %}
            <tr><td colspan="4">No hay acciones recientes.</td></tr>
            {% endfor %}
        </tbody>
    </table>
</div>
{% endblock %}"""
    with open('templates/tienda/auditoria_list.html', 'w', encoding='utf-8') as f: f.write(auditoria)

def patch_views():
    with open('tienda/views.py', 'r', encoding='utf-8') as f: c = f.read()

    # Add SuccessMessageMixin to views imports
    if 'SuccessMessageMixin' not in c:
        c = c.replace('from django.views.generic import ', 'from django.contrib.messages.views import SuccessMessageMixin\nfrom django.views.generic import ')
    
    # Cache and models for Auditoria
    if 'cache_page' not in c:
        c = c.replace('from django.utils import timezone', 'from django.utils import timezone\nfrom django.utils.decorators import method_decorator\nfrom django.views.decorators.cache import cache_page\nfrom django.contrib.admin.models import LogEntry\nfrom django.contrib import messages')

    # Add SuccessMessageMixin to PeliculaCreateView and update success_url logic for "next"
    # Actually let's just make a base class for CRUD that handles messages and next.
    # We can inject this easily:
    crud_base = """class ModelCRUDMixin(SuccessMessageMixin):
    def get_success_url(self):
        next_url = self.request.GET.get('next')
        if next_url: return next_url
        return super().get_success_url()
"""
    if 'ModelCRUDMixin' not in c:
        c = c.replace('class BreadcrumbMixin:', crud_base + '\nclass BreadcrumbMixin:')
        
    c = c.replace('class CategoriaCreateView(BreadcrumbMixin, CreateView):', 'class CategoriaCreateView(ModelCRUDMixin, BreadcrumbMixin, CreateView):\n    success_message = "Categoría creada correctamente."')
    c = c.replace('class PeliculaCreateView(BreadcrumbMixin, CreateView):', 'class PeliculaCreateView(ModelCRUDMixin, BreadcrumbMixin, CreateView):\n    success_message = "Película creada exitosamente."')
    c = c.replace('class ClienteCreateView(BreadcrumbMixin, CreateView):', 'class ClienteCreateView(ModelCRUDMixin, BreadcrumbMixin, CreateView):\n    success_message = "Cliente registrado."')
    c = c.replace('class AlquilerCreateView(BreadcrumbMixin, CreateView):', 'class AlquilerCreateView(ModelCRUDMixin, BreadcrumbMixin, CreateView):\n    success_message = "Alquiler registrado."')

    c = c.replace('class CategoriaUpdateView(BreadcrumbMixin, UpdateView):', 'class CategoriaUpdateView(ModelCRUDMixin, BreadcrumbMixin, UpdateView):\n    success_message = "Categoría actualizada."')
    c = c.replace('class PeliculaUpdateView(BreadcrumbMixin, UpdateView):', 'class PeliculaUpdateView(ModelCRUDMixin, BreadcrumbMixin, UpdateView):\n    success_message = "Película actualizada."')
    c = c.replace('class ClienteUpdateView(BreadcrumbMixin, UpdateView):', 'class ClienteUpdateView(ModelCRUDMixin, BreadcrumbMixin, UpdateView):\n    success_message = "Cliente editado."')

    # Delete Views handle success messages differently
    del_msg = """
    def form_valid(self, form):
        messages.success(self.request, "Registro eliminado o inactivado correctamente.")
        next_url = self.request.GET.get('next')
        if next_url: self.success_url = next_url
        return super().form_valid(form)
"""
    # For PeliculaDeleteView we already overrode form_valid
    p_del_msg = """
    def form_valid(self, form):
        success_url = self.request.GET.get('next', self.get_success_url())
        self.object.is_active = False
        self.object.save()
        messages.warning(self.request, "Película enviada a la papelera (Borrado lógico).")
        return redirect(success_url)
"""
    # replace pelicula_delete
    old_p_del = """    def form_valid(self, form):
        success_url = self.get_success_url()
        self.object.is_active = False
        self.object.save()
        return redirect(success_url)"""
    c = c.replace(old_p_del, p_del_msg.strip())

    # Reto 48: cache index
    if '@method_decorator(cache_page(60), name="dispatch")' not in c:
        c = c.replace('class DashboardTemplateView', '@method_decorator(cache_page(60), name="dispatch")\nclass DashboardTemplateView')
        
    # Reto 49: Auditoria
    auditoria_view = """
class AuditoriaListView(AuthRequiredMixin, BreadcrumbMixin, ListView):
    custom_breadcrumbs = [('Inicio', reverse_lazy('tienda:index')), ('Auditoría', '')]
    model = LogEntry
    template_name = "tienda/auditoria_list.html"
    context_object_name = "logs"
    paginate_by = 30
    def get_queryset(self):
        return LogEntry.objects.all()
"""
    if 'AuditoriaListView' not in c:
        c += auditoria_view

    with open('tienda/views.py', 'w', encoding='utf-8') as f: f.write(c)

def patch_urls():
    with open('tienda/urls.py', 'r', encoding='utf-8') as f: c = f.read()
    if 'auditoria' not in c:
        c = c.replace(']', '    path("auditoria/", views.AuditoriaListView.as_view(), name="auditoria"),\n]')
    with open('tienda/urls.py', 'w', encoding='utf-8') as f: f.write(c)

def patch_base_html():
    with open('templates/base.html', 'r', encoding='utf-8') as f: c = f.read()
    messages_block = """
        {% if messages %}
        <div class="messages" style="margin-top:20px;">
            {% for message in messages %}
            <div class="alert alert-{{ message.tags }}" style="padding:10px; margin-bottom:10px; border-radius:5px; background:#e0e7ff;">
                {{ message }}
            </div>
            {% endfor %}
        </div>
        {% endif %}
"""
    if 'messages' not in c:
        c = c.replace('<div class="container main-content">', '<div class="container main-content">' + messages_block)
    
    # Conditional logic in navigation (Reto 50)
    # the sidebar uses raw links currently? 
    # Usually in base.html there is a nav. Let's try to find it.
    if '{% if user.is_staff %}' not in c:
        # Just append it to actions in the header or sidebar.
        nav_extra = """
                {% if user.is_staff %}
                    <a href="{% url 'tienda:cerrar_caja' %}" class="btn" style="background:#dc2626; color:white; margin-left:10px;">🔴 Cerrar Caja</a>
                    <a href="{% url 'tienda:auditoria' %}" style="margin-left:10px;">📜 Auditoría</a>
                {% endif %}
"""
        # If there's a header actions section:
        if '<div class="actions">' in c:
            c = c.replace('<div class="actions">', '<div class="actions">' + nav_extra)
        else:
            c = c.replace('</header>', nav_extra + '</header>')
            
    with open('templates/base.html', 'w', encoding='utf-8') as f: f.write(c)

    # Patch pelicula_list to have '?next=' on Edit/Delete buttons (Reto 47)
    with open('templates/tienda/pelicula_list.html', 'r', encoding='utf-8') as f: p = f.read()
    p = p.replace("{% url 'tienda:pelicula_update' pelicula.pk %}", "{% url 'tienda:pelicula_update' pelicula.pk %}?next={{ request.get_full_path|urlencode }}")
    p = p.replace("{% url 'tienda:pelicula_delete' pelicula.pk %}", "{% url 'tienda:pelicula_delete' pelicula.pk %}?next={{ request.get_full_path|urlencode }}")
    with open('templates/tienda/pelicula_list.html', 'w', encoding='utf-8') as f: f.write(p)

    # Same for client filter? Yes, anytime there's a list.

if __name__ == '__main__':
    write_templates()
    patch_views()
    patch_urls()
    patch_base_html()
    print("Retos 45,46,47,48,49,50 patched.")

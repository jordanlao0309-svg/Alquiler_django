import os
import re

def main():
    # 1. Crear el templatetag
    os.makedirs('tienda/templatetags', exist_ok=True)
    with open('tienda/templatetags/__init__.py', 'w') as f:
        pass
        
    tt_code = """from django import template

register = template.Library()

@register.simple_tag(takes_context=True)
def query_transform(context, **kwargs):
    query = context['request'].GET.copy()
    for k, v in kwargs.items():
        if v is not None:
            query[k] = str(v)
        elif k in query:
            query.pop(k)
    return query.urlencode()
"""
    with open('tienda/templatetags/query_transform.py', 'w', encoding='utf-8') as f:
        f.write(tt_code)
        
    # 2. Agregar paginación a pelicula_list.html
    pag_code = """
        {% if is_paginated %}
        <div class="pagination" style="margin-top: 20px; text-align: center;">
            <span class="step-links">
                {% if page_obj.has_previous %}
                    <a href="?{% query_transform page=1 %}" class="btn secondary">&laquo; primera</a>
                    <a href="?{% query_transform page=page_obj.previous_page_number %}" class="btn secondary">anterior</a>
                {% endif %}

                <span class="current">
                    Página {{ page_obj.number }} de {{ page_obj.paginator.num_pages }}.
                </span>

                {% if page_obj.has_next %}
                    <a href="?{% query_transform page=page_obj.next_page_number %}" class="btn secondary">siguiente</a>
                    <a href="?{% query_transform page=page_obj.paginator.num_pages %}" class="btn secondary">última &raquo;</a>
                {% endif %}
            </span>
        </div>
        {% endif %}
"""
    # Patch pelicula_list.html
    with open('templates/tienda/pelicula_list.html', 'r', encoding='utf-8') as f:
        c = f.read()
    if "{% load query_transform %}" not in c:
        c = c.replace("{% load soles %}", "{% load soles %}\n{% load query_transform %}")
    if "pagination" not in c:
        c = c.replace("</div>\n    </div>\n{% endblock %}", "</div>\n" + pag_code + "\n    </div>\n{% endblock %}")
    with open('templates/tienda/pelicula_list.html', 'w', encoding='utf-8') as f:
        f.write(c)
        
    # Patch alquiler_list.html
    with open('templates/tienda/alquiler_list.html', 'r', encoding='utf-8') as f:
        c = f.read()
    if "{% load query_transform %}" not in c:
        c = c.replace("{% load soles %}", "{% load soles %}\n{% load query_transform %}")
    # find where to inject pagination: inside card or after table.
    if "pagination" not in c:
        c = c.replace("</div>\n    </div>\n{% endblock %}", "</div>\n" + pag_code + "\n    </div>\n{% endblock %}")
    with open('templates/tienda/alquiler_list.html', 'w', encoding='utf-8') as f:
        f.write(c)

if __name__ == '__main__':
    main()

import glob, os

snippet = '''{% if form.non_field_errors %}
    <div style="background:#fef2f2; border:1px solid #f87171; padding:12px; margin-bottom:16px;">
        {{ form.non_field_errors }}
    </div>
{% endif %}
'''

for file in glob.glob('templates/tienda/*_form.html') + ['templates/tienda/marcar_pagado.html', 'templates/tienda/simular_ventas.html']:
    if os.path.exists(file):
        with open(file, 'r', encoding='utf-8') as f:
            content = f.read()
        if '{{ form.non_field_errors }}' not in content:
            content = content.replace('{{ form.as_p }}', snippet + '            {{ form.as_p }}')
            with open(file, 'w', encoding='utf-8') as f:
                f.write(content)

print("Done forms patching!")

import re
import glob

URL_NAMES = [
    "index",
    "categoria_list", "categoria_create", "categoria_update", "categoria_delete",
    "pelicula_list", "pelicula_restaurar_list", "pelicula_restaurar", "pelicula_detail",
    "pelicula_top_list", "pelicula_create", "pelicula_update", "pelicula_delete", "pelicula_actualizar_precios",
    "cliente_list", "cliente_detail", "cliente_ranking", "cliente_export_csv", "cliente_importar_csv",
    "cliente_create", "cliente_update", "cliente_delete",
    "alquiler_list", "alquiler_create", "alquiler_cobro_masivo", "alquiler_marcar_pagado",
    "ventas_list", "ventas_por_dia", "ventas_simular", "cerrar_caja"
]

def patch_views():
    with open('tienda/views.py', 'r', encoding='utf-8') as f:
        content = f.read()

    for name in URL_NAMES:
        # Match reverse('name') or reverse_lazy('name')
        content = re.sub(rf'(reverse_lazy\([\'"]){name}([\'"])', rf'\g<1>tienda:{name}\g<2>', content)
        content = re.sub(rf'(reverse\([\'"]){name}([\'"])', rf'\g<1>tienda:{name}\g<2>', content)
        # also match redirect('name')
        content = re.sub(rf'(redirect\([\'"]){name}([\'"])', rf'\g<1>tienda:{name}\g<2>', content)

    with open('tienda/views.py', 'w', encoding='utf-8') as f:
        f.write(content)

def patch_templates():
    template_files = glob.glob('templates/**/*.html', recursive=True)
    for tfile in template_files:
        with open(tfile, 'r', encoding='utf-8') as f:
            content = f.read()
        for name in URL_NAMES:
            # Match {% url 'name' ... %}
            content = re.sub(rf'({{\%\s*url\s+[\'"]){name}([\'"])', rf'\g<1>tienda:{name}\g<2>', content)
        with open(tfile, 'w', encoding='utf-8') as f:
            f.write(content)

if __name__ == '__main__':
    patch_views()
    patch_templates()
    print("Namespaces patched.")

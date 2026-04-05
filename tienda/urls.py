from django.urls import path

from . import views

app_name = "tienda"

urlpatterns = [
    path("", views.DashboardTemplateView.as_view(), name="index"),
    # Categorias
    path("categorias/", views.CategoriaListView.as_view(), name="categoria_list"),
    path("categorias/crear/", views.CategoriaCreateView.as_view(), name="categoria_create"),
    path("categorias/<int:pk>/editar/", views.CategoriaUpdateView.as_view(), name="categoria_update"),
    path("categorias/<int:pk>/eliminar/", views.CategoriaDeleteView.as_view(), name="categoria_delete"),
    # Peliculas
    path("peliculas/", views.PeliculaListView.as_view(), name="pelicula_list"),
    path("peliculas/restaurar/", views.RestaurarPeliculaView.as_view(), name="pelicula_restaurar_list"),
    path("peliculas/<int:pk>/restaurar/", views.RestaurarPeliculaView.as_view(), name="pelicula_restaurar"),
    path("peliculas/<int:pk>/", views.PeliculaDetailView.as_view(), name="pelicula_detail"),
    path("peliculas/top/", views.TopPeliculasListView.as_view(), name="pelicula_top_list"),
    path("peliculas/crear/", views.PeliculaCreateView.as_view(), name="pelicula_create"),
    path("peliculas/<int:pk>/editar/", views.PeliculaUpdateView.as_view(), name="pelicula_update"),
    path("peliculas/<int:pk>/eliminar/", views.PeliculaDeleteView.as_view(), name="pelicula_delete"),
    path("peliculas/actualizar-precios/", views.ActualizarPreciosLoteView.as_view(), name="pelicula_actualizar_precios"),
    # Clientes
    path("clientes/", views.ClienteListView.as_view(), name="cliente_list"),
    path("clientes/<int:pk>/", views.ClienteDetailView.as_view(), name="cliente_detail"),
    path("clientes/ranking/", views.RankingClientesView.as_view(), name="cliente_ranking"),
    path("clientes/exportar/csv/", views.exportar_clientes_csv, name="cliente_export_csv"),
    path("clientes/importar/csv/", views.ImportarClientesCSVView.as_view(), name="cliente_importar_csv"),
    path("clientes/crear/", views.ClienteCreateView.as_view(), name="cliente_create"),
    path("clientes/<int:pk>/editar/", views.ClienteUpdateView.as_view(), name="cliente_update"),
    path("clientes/<int:pk>/eliminar/", views.ClienteDeleteView.as_view(), name="cliente_delete"),
    # Alquileres
    path("alquileres/", views.AlquilerListView.as_view(), name="alquiler_list"),
    path("alquileres/crear/", views.AlquilerCreateView.as_view(), name="alquiler_create"),
    path("alquileres/cobro-masivo/", views.CobroMasivoView.as_view(), name="alquiler_cobro_masivo"),
    path(
        "alquileres/<int:pk>/marcar-pagado/",
        views.MarcarPagadoView.as_view(),
        name="alquiler_marcar_pagado",
    ),
    # Ventas (en esta versión: alquileres pagados)
    path("ventas/", views.VentasListView.as_view(), name="ventas_list"),
    path("ventas/reporte-dias/", views.ReporteVentasPorDiaView.as_view(), name="ventas_por_dia"),
    path("ventas/simular/", views.SimularVentasFormView.as_view(), name="ventas_simular"),
    # Caja Diaria
    path("caja/cerrar/", views.CerrarCajaView.as_view(), name="cerrar_caja"),
    path("auditoria/", views.AuditoriaListView.as_view(), name="auditoria"),
]


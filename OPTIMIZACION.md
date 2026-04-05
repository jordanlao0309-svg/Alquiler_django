# Optimización de Consultas en Django

Este documento demuestra la diferencia y el impacto en el número de consultas (Queries) al utilizar `select_related` y `prefetch_related` en los listados de Django.

## El Problema: N+1 Consultas

Cuando listamos objetos que tienen llaves foráneas (`ForeignKey`) y accedemos a los atributos de esa relación directamente desde las plantillas HTML, Django se ve obligado a realizar **una consulta adicional por cada registro** para traer los datos asociados.

### Ejemplo sin optimizar (`PeliculaListView`)
Supongamos que listamos 100 películas y en la plantilla imprimimos su categoría (`{{ pelicula.categoria.nombre }}`).

**Consultas ejecutadas:**
1. `SELECT * FROM tienda_pelicula;` (Para traer las 100 películas)
2. 100 consultas `SELECT * FROM tienda_categoria WHERE id = X;` (Una por cada película al pintar la categoría en el HTML).

**Total de consultas:** 101. (Esto es el problema de N+1).

## La Solución: `select_related` y `prefetch_related`

Ambos métodos se utilizan para decirle a Django: "Trae también estos datos relacionados en la misma vez para no tener que consultarlos luego".

1. **`select_related`**: Se usa para relaciones de **uno a uno** (`OneToOneField`) o **muchos a uno** (`ForeignKey`). Utiliza un mecanismo de `INNER JOIN` directo en la misma sentencia SQL, reduciendo N+1 consultas a **1 sola consulta**.
2. **`prefetch_related`**: Se usa en relaciones de **muchos a muchos** (`ManyToManyField`) o en reverso de `ForeignKey` (`related_name`). No usa joins pesados; más bien recolecta los IDs en una lista y hace un único `SELECT ... WHERE id IN (...)` adicional en Python. Por lo que reduce N+1 a **2 consultas fijas**.

### Ejemplo optimizado (`PeliculaListView` y `AlquilerListView`)

Al utilizar `qs = super().get_queryset().select_related("categoria")` hacemos que el listado de películas cambie de comportamiento:

**Consultas ejecutadas:**
- `SELECT tienda_pelicula.*, tienda_categoria.* FROM tienda_pelicula INNER JOIN tienda_categoria ON...`

**Total de consultas:** 1. (Mínima latencia).

En el proyecto, `AlquilerListView` ya carga el cliente, la película y la categoría de la película con: `.select_related("cliente", "pelicula", "pelicula__categoria")`. Esto representa una de las mejoras de performance más críticas cuando una aplicación Django escala de base de datos.

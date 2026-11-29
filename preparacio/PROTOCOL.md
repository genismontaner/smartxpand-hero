# Protocolo de preparación de datos

Cómo se generan los ficheros de `data/` que lee la web, y qué hay que cambiar
para repetir el análisis en otra ciudad. El caso de referencia es Barcelona.

- **Sistema de coordenadas de trabajo:** EPSG:25831 (ETRS89 / UTM 31N). Para
  ciudades de la península fuera de Cataluña lo habitual es EPSG:25830.
- **Proyecto QGIS:** `smartxpand-hero.qgz` (raíz del repositorio).
- **Resultados intermedios:** `preparacio/dades_intermedies/area_estudi.gpkg`.
- **Descargas originales:** `preparacio/dades_brutes/` (fuera de git; se pueden
  volver a descargar con las URLs de este documento).

Los scripts `00`, `03`, `06`, `07`, `09` y `11` se ejecutan **dentro de QGIS**
(Consola de Python → Mostrar editor → abrir el fichero → Ejecutar). El resto son
Python normal.

**Orden para regenerar `data/`:** `01` → `08` → `00` → `03` → `06` → `07` → `09`;
clubes: `02`, `10`, `14` → `11`; isócronas: `12` y `13`.

Desde el 29/11/2026 no queda ningún paso manual en QGIS: el límite municipal lo
hace `00_limit_municipal.py`, y la capa de clubes en QGIS (antiguo paso 2.4) solo
la usaba el método del MVP. Los scripts `04` y `05` (indicadores precalculados del
MVP) están en `scripts/mvp/` como histórico: la web ya no los necesita. Comprobado
regenerando el límite, los hexágonos, el suelo y la exportación en una copia del
GeoPackage: el resultado coincide con los ficheros publicados.

---

## 1. Población y renta por sección censal

**1.1 · Descargas (INE)**

| Fichero | URL |
|---|---|
| Secciones censales 2024 (toda España) | https://www.ine.es/prodyser/cartografia/seccionado_2024.zip |
| ADRH · indicadores de renta, provincia de Barcelona (tabla 30896) | https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/30896.csv |
| ADRH · indicadores demográficos, provincia de Barcelona (tabla 30904) | https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/30904.csv |

Para otra provincia, los identificadores de tabla son distintos: se encuentran en
INEbase → Atlas de Distribución de Renta de los Hogares → *Resultados por
municipios, distritos y secciones censales por provincias* → la provincia.

**1.2 · Tabla limpia** — `scripts/01_adrh_taula_neta.py`

- Parámetros: `ANY` (año) y `PROVINCIA` (código INE de dos cifras).
- Calcula `pob_18_64 = población × (100 − % menores de 18 − % de 65 y más) / 100`.
- Genera `dades_intermedies/adrh_<año>_seccions_p<prov>.csv` y su `.csvt`.

**1.3 · Límite municipal** — `scripts/00_limit_municipal.py` *(dentro de QGIS)*

Extrae del shapefile de secciones 2024 las del municipio (`MUNICIPI = '08019'`),
las reproyecta a `CRS` (EPSG:25831) y las disuelve → capa `limit_barcelona` en
`area_estudi.gpkg`. Parámetros: `MUNICIPI`, `NOM`, `CRS`. Barcelona: 1.068
secciones, 102,30 km².

Hasta el 29/11/2026 este paso era manual y además creaba un buffer de 800 m
(`area_estudi_800m`) y la capa `seccions_adrh_2024`: solo los usaba el método del
MVP (`scripts/mvp/`). La graella de población (`09`) lee directamente el
shapefile y los CSV del ADRH y del Censo.

## 2. Clubes propios y competencia

**2.1 · Criterio de marca** — `marques.csv`
Una marca es *low cost* si su cuota básica publicada es ≤ 35 €/mes (las cuotas
cada 4 semanas se convierten × 13 / 12). Se registra precio, tipo de fuente
(oficial / secundaria), URL y fecha de consulta. Sin fuente → no cuenta.

**2.2 · Fuentes de ubicaciones**
- **Cadena propia:** páginas de club de la web oficial, guardadas en
  `dades_brutes/clubs_web_<fecha>/vivagym/`. Cada página trae un bloque JSON-LD
  con dirección y coordenadas oficiales.
- **Competencia:** buscadores de cada marca → `clubs_adreces.csv`
  (estado `obert`, `previst` o `exclos` con el motivo en `notes`).
- **Centros municipales:** Open Data BCN, equipamientos deportivos
  (solo los que tienen la categoría "Fitness").
- **OpenStreetMap** solo como contraste: en Barcelona faltaban muchos clubes de
  cadena, así que no se usa como fuente principal.

**2.3 · Tabla de clubes** — `scripts/02_clubs.py`
Ejecutar con `/usr/bin/python3` (el Python de python.org no trae certificados
SSL y falla al conectar con el geocodificador). Geocodifica con el ICGC y genera
`dades_intermedies/clubs_<fecha>.csv`. Revisar a mano la columna
`adreca_trobada` frente a `adreca`.

**2.3b · Low cost en toda la provincia** — `scripts/14_clubs_low_cost.py`
Desde el 23/11/2026 sustituye a 2.3 para Basic-Fit, Fitness Park y Synergym. Lee el
sitemap oficial de clubes de Basic-Fit y de Fitness Park, guarda cada página en
`dades_brutes/clubs_low_cost_<fecha>/` y saca nombre, dirección y coordenadas del
JSON-LD (Fitness Park: «Próxima apertura» → `previst`). Se queda con los de código
postal 08. Synergym exige superar un CAPTCHA (no se automatiza): la lista oficial se
lee en el navegador y se copia a `synergym_adreces_<fecha>.csv`; sus páginas no dan
coordenadas y se geocodifica con el ICGC. McFit España redirige a Basic-Fit.
`11_exportar_clubs_segments.py` toma estas marcas solo de este fichero y filtra
Barcelona + 3 km.

**2.4 · Capa de clubes en QGIS** — *retirado el 29/11/2026*: solo la usaba
`scripts/mvp/05_competencia_solapament.py`. Los clubes de la web salen de
`11_exportar_clubs_segments.py`, que lee los CSV directamente.

## 3. Graella e indicadores (dentro de QGIS)

| Script | Qué hace | Parámetros |
|---|---|---|
| `03_graella.py` | Hexágonos con el centro dentro del límite → `hexagons_300m` | `AMPLADA`, `CRS`, `CAPA_LIMIT` |
| `06_muc.py` | Añade a `hexagons_300m` el % en suelo no urbanizable y la clase de suelo (`urba` / `parcial` / `no_urbanitzable`) | `LLINDAR_NO_URBANITZABLE` |
| `09_graella_poblacio.py` | Graella de 100 m (límite + 3 km) con población por tramos de 5 años, hogares y renta → `data/poblacio_100m.json` | `CELA`, `FRANJA` |

Retirados (método del MVP, en `scripts/mvp/`): `04_poblacio_renda.py` (población y
renta en un círculo → `hex_indicadors`) y `05_competencia_solapament.py`
(competencia y solapamiento precalculados). Barcelona con `00` + `03` + `06`:
1.306 hexágonos, 214 en suelo no urbanizable → 1.092 zonas.

Descarga del MUC usada en `06_muc.py` (servicio de la Diputació de Barcelona,
capa 0 "MUC Classificació", recortada al rectángulo del área de estudio):

```
https://gissrv.diba.cat/arcgis/rest/services/CARTOBASE/MUC/MapServer/0/query
  ?geometry=<xmin,ymin,xmax,ymax en EPSG:25831>&geometryType=esriGeometryEnvelope
  &inSR=25831&outSR=25831&spatialRel=esriSpatialRelIntersects&outFields=*&f=geojson
```

Validaciones hechas en Barcelona: población dentro de los hexágonos ≈ población
del municipio (diferencia 0,3 %); coherencia distancia–solapamiento (dos círculos
de 800 m solo se solapan a menos de 1.600 m).

## 4. Exportación para la web — `07_exportar_web.py`

Exporta a `data/` en EPSG:4326 con 5 decimales: `hexagons.geojson` (identificador,
barrio, distrito y suelo; desde el paso 8 la web calcula el resto en el navegador) y
`limit_municipal.geojson` (solo la parte poligonal del límite). Los clubes salen de
`11_exportar_clubs_segments.py`. Hasta el 22/11/2026 también exportaba
`clubs.geojson` y los indicadores precalculados de cada hexágono (método del MVP).

Después, **revisar `config/scoring.json`**: ciudad, marca propia, textos y la
lista de fuentes con sus fechas.

## 4b. Isócronas de los centros propios — `12_isocrones_propis.py`

Con la clave de OpenRouteService en `config/ors_clau.txt` (fuera de git):
`/usr/bin/python3 preparacio/scripts/12_isocrones_propis.py`. Pide, por centro y
modo, las isócronas de 5, 10 y 15 min (24 centros × 2 modos = 48 peticiones, con
pausas para no pasar de 20 por minuto) y escribe `data/isocrones_propis.geojson`.
Atención a la cuota diaria de la clave: el 22/11/2026 se agotó poco después de
esta ejecución (ORS responde 403 «Quota exceeded»).

## 4c. Isócronas a pie de las zonas — `13_isocrones_hexagons.py`

`/usr/bin/python3 preparacio/scripts/13_isocrones_hexagons.py` (opcional
`--maxim N`, por defecto 45; `--grup N`, puntos por petición, por defecto 5). Cada
petición pide 5, 10 y 15 min a pie para hasta 5 hexágonos: 1.092 hexágonos (todos
menos los de suelo no urbanizable). El panel de ORS indica 500 isócronas al día,
pero en la práctica (22 y 23/11/2026) responde 403 tras unas 50 peticiones; con 5
puntos por petición son unos 5 días. Si ORS rechaza un bloque, el script repite sus
puntos uno a uno. Se puede interrumpir y reanudar: cada hexágono se
guarda en `dades_intermedies/isocrones_hexagons.jsonl` y se salta al volver a
ejecutarlo; si ORS responde 403/429, se detiene. Los hexágonos sin calles cerca
(400/404) se guardan como error y en la web se descartan por regla previa
(«sin isócrona»). Solo cuando están todos escribe `data/isocrones_hexagons.geojson`;
hasta entonces la web no ofrece isócronas en el mapa de zonas.

## 5. Qué cambia para otra ciudad

| Elemento | Barcelona | Otra ciudad |
|---|---|---|
| Secciones censales | INE (nacional) | Igual |
| Población y renta | INE ADRH, tablas de la provincia 08 | Tablas ADRH de su provincia |
| Clubes | Webs oficiales de las marcas | Igual; revisar qué marcas operan allí |
| Centros municipales | Open Data BCN | Datos abiertos del ayuntamiento, si existen |
| Geocodificador | ICGC (solo Cataluña) | Fuera de Cataluña hace falta otro (por ejemplo CartoCiudad, del IGN; **a verificar**) |
| Clasificación del suelo | MUC (solo Cataluña) | Fuente equivalente de la comunidad autónoma; **a identificar** en cada caso |
| CRS | EPSG:25831 | EPSG:25830 en la mayor parte de la península |

Las rutas de los scripts `03`–`07` son absolutas
(`/Users/genismontaner/Projectes/smartxpand-hero/...`): hay que cambiarlas si
el proyecto está en otra carpeta.

## 6. Problemas conocidos y cómo se resolvieron

- **Códigos INE como números:** QGIS leía `CUSEC` como entero y perdía el cero
  inicial. Solución: fichero `.csvt` y cargar el CSV con OGR.
- **GeoPackage abierto en QGIS:** los cambios quedan en el fichero `-wal`.
  Antes de un commit: `PRAGMA wal_checkpoint(TRUNCATE)`. Los `-wal` y `-shm`
  están en `.gitignore`.
- **Límite municipal como colección de geometrías:** la disolución dejó una línea
  suelta y Leaflet no podía calcular la extensión. `07` exporta solo la parte
  poligonal.
- **Fuentes de clubes desactualizadas:** una dirección secundaria coincidía con un
  club oficial actual de otra marca → marcada como `exclos` con el motivo.

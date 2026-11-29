"""
Pas 1.3 · Límit municipal a partir de les seccions censals de l'INE.

S'executa DINS de QGIS (Consola de Python → Mostra l'editor → obrir aquest
fitxer → Executa). Substitueix el pas manual 1.3 (29/11/2026).

Entrada: el shapefile de seccions censals 2024 de l'INE (tota Espanya).
Sortida: capa 'limit_<nom>' a preparacio/dades_intermedies/area_estudi.gpkg,
que fan servir 03_graella.py, 07_exportar_web.py, 09_graella_poblacio.py i
11_exportar_clubs_segments.py.

Per a una altra ciutat: canviar MUNICIPI (codi INE de 5 xifres), NOM i CRS.
"""
import processing
from qgis.core import (QgsVectorLayer, QgsVectorFileWriter, QgsCoordinateTransformContext,
                       QgsProject)

# Paràmetres
MUNICIPI = "08019"  # codi INE: província (2) + municipi (3)
NOM = "barcelona"
CRS = "EPSG:25831"
ARREL = "/Users/genismontaner/Projectes/smartxpand-hero"
SECCIONS_SHP = f"{ARREL}/preparacio/dades_brutes/ine_seccionat_2024/SECC_CE_20240101.shp"
GPKG = f"{ARREL}/preparacio/dades_intermedies/area_estudi.gpkg"
CAPA_SORTIDA = f"limit_{NOM}"

# 1. Seccions del municipi (CUMUN és text: "08019", amb el zero davant)
seccions = processing.run("native:extractbyattribute", {
    "INPUT": SECCIONS_SHP, "FIELD": "CUMUN", "OPERATOR": 0,  # 0 = igual a
    "VALUE": MUNICIPI, "OUTPUT": "memory:",
})["OUTPUT"]

# 2. Al sistema de coordenades de treball (metres)
seccions = processing.run("native:reprojectlayer", {
    "INPUT": seccions, "TARGET_CRS": CRS, "OUTPUT": "memory:",
})["OUTPUT"]

# 3. Fusió de totes les seccions en un sol polígon
limit = processing.run("native:dissolve", {
    "INPUT": seccions, "FIELD": [], "OUTPUT": "memory:",
})["OUTPUT"]

# 4. Desa al GeoPackage (sobreescriu la capa si ja hi era) i carrega-la al projecte
opcions = QgsVectorFileWriter.SaveVectorOptions()
opcions.driverName = "GPKG"
opcions.layerName = CAPA_SORTIDA
opcions.actionOnExistingFile = QgsVectorFileWriter.CreateOrOverwriteLayer
QgsVectorFileWriter.writeAsVectorFormatV3(limit, GPKG, QgsCoordinateTransformContext(), opcions)

projecte = QgsProject.instance()
for capa in projecte.mapLayersByName(CAPA_SORTIDA):
    projecte.removeMapLayer(capa)
projecte.addMapLayer(QgsVectorLayer(f"{GPKG}|layername={CAPA_SORTIDA}", CAPA_SORTIDA, "ogr"))

superficie = sum(f.geometry().area() for f in limit.getFeatures()) / 1e6
print(f"{CAPA_SORTIDA}: {seccions.featureCount()} seccions fusionades, {superficie:.2f} km²")

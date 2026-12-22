# Fase 03: segmentación inicial

## Objetivo

Comprobar que ambos proyectos producen máscaras de las mismas imágenes y revisar visualmente la posición solar estimada por Luis. No se ha medido qué método acierta más.

## Entradas

`input/` contiene las dos imágenes originales de las 12:00 del 15 de febrero y del 15 de agosto de 2026. La base de tipos de nube es `tests/001/02_base_tipos_nube/output/base_datos_tipos_nube.csv`. Se requieren los proyectos hermanos `../lagunar-code` y `../sky-camera-cloud-analysis`; el segundo estaba limpio en el commit `095b584`. La copia local de Luis no tiene identificador Git.

## Resultados

`output/` conserva las máscaras y las cruces solares de la ejecución original, junto con `resultados.csv`. Blanco indica nube; negro puede ser cielo o zona excluida. Las máscaras tienen resoluciones y regiones válidas diferentes, por lo que no se deben comparar píxel a píxel sin adaptarlas. Ambas clasificaciones de Luis fueron `cirrus_cirrocumulus`; no son etiquetas validadas. La cruz cae dentro de la zona luminosa, pero la saturación no permite comprobar el centro exacto.

## Reproducir

Desde la carpeta `code`, tras activar `.venv` e instalar `src/requirements.txt`:

```bash
python src/pruebas/comparar_segmentacion.py \
  --lagunar ../lagunar-code \
  --sky ../sky-camera-cloud-analysis \
  --database tests/001/02_base_tipos_nube/output/base_datos_tipos_nube.csv \
  --input tests/001/03_segmentacion/input \
  --output /tmp/tfg-segmentacion-replicada
```

Puedes indicar cualquier carpeta de salida nueva. El script no sobrescribe resultados; requiere imágenes JPG de 1080 × 1080 compatibles con la calibración. Los nombres de salida de la versión reproducible incluyen el nombre completo de cada imagen; los PNG generados se han comprobado contra los originales. El CSV nuevo usa nombres relativos en la columna de imagen.

Faltan referencias manuales, una región válida común y más imágenes para cuantificar aciertos. La hora dibujada en la imagen de febrero difiere aproximadamente un segundo de la hora del nombre; conviene comprobar esta convención.

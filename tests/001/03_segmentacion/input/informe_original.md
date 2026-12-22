# Prueba inicial de clasificación y segmentación

## Base de imágenes

Se copiaron 48 imágenes con etiquetas visuales provisionales a `tipos_nube/`, sin usar imágenes de los días reservados 2026-02-15 y 2026-08-15. El script `cloud-classification-feature-extraction.py` generó `base_datos_tipos_nube.csv` con 42 registros: 19 de cielo despejado, 11 de cúmulos, 6 de estratocúmulos, 4 de cirros/cirrocúmulos y 2 de estratos/altoestratos. También generó `base_datos_tipos_nube_normalizacion.csv`.

Se excluyeron seis capturas porque su ángulo cenital solar supera el límite `MAX_THETA` de aproximadamente 78,92°: `rad_20260715_073000.jpg`, `rad_20261015_090000.jpg`, `rad_20260115_170000.jpg`, `rad_20261115_083000.jpg`, `rad_20261115_170000.jpg` y `rad_20260425_073000.jpg`. Esta última era la candidata de estratos de baja confianza.

El clasificador sigue utilizando los pesos y constantes de normalización definidos en `general_data.py`, ajustados para la base original de Luis; el CSV de normalización recién generado no los cambia automáticamente. Las etiquetas, la muestra reducida y el desequilibrio limitan esta prueba.

## Prueba con días reservados

Se ejecutaron las funciones de ambos proyectos sobre las imágenes de las 12:00 del 15 de febrero y del 15 de agosto de 2026. La clasificación de Luis devolvió `cirrus_cirrocumulus` en ambos casos; es la salida del modelo, no una etiqueta validada. Los resultados detallados están en `resultados.csv`.

Para cada día se guardaron las máscaras `*_luis.png` (1080 × 1080) y `*_propio.png` (256 × 256), y una imagen `*_posicion_solar.jpg` con la posición calculada usando la geometría de Luis. La cruz cae dentro de la zona luminosa en ambos ejemplos, pero la saturación impide validar visualmente el centro exacto. Los nombres de los ficheros y la hora dibujada por la cámara difieren aproximadamente un segundo en la imagen de febrero; conviene comprobar esta convención.

En las máscaras, blanco representa nube; negro puede representar cielo o región excluida. Ambos métodos usan regiones válidas y resoluciones distintas. Una inspección visual muestra diferencias y posibles errores en ambos; sin máscaras de referencia y sin una región válida común no se puede medir cuál acierta más. Las fracciones del CSV corresponden únicamente al método propio y no son una métrica de precisión.

## Reproducir

Se usaron Python 3.15, NumPy, pandas y `opencv-python-headless` en `.venv`. Este entorno contiene solo las dependencias necesarias para esta prueba, no todas las del proyecto. El script usa rutas locales de los proyectos y datos; debe ejecutarse desde una carpeta de trabajo nueva, donde creará `resultados_prueba_inicial/` y no sobrescribirá máscaras existentes. Desde la raíz de `lagunar-code`, por ejemplo:

```bash
mkdir -p /tmp/tfg-prueba-nueva
cd /tmp/tfg-prueba-nueva
/Users/enriqueazofra/Projects/TFG/lagunar-code/.venv/bin/python /Users/enriqueazofra/Projects/TFG/lagunar-code/resultados_prueba_inicial/prueba_segmentacion.py
```

Faltan las máscaras manuales de referencia, el análisis cuantitativo sobre las 20 imágenes previstas, las secuencias de movimiento y la comparación de las cuatro combinaciones. No se ha modificado la calibración ni se ha reentrenado el clasificador.

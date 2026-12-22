# Prueba 001 · Comparación inicial de la segmentación de nubes

El objetivo fue comprobar que el código de Luis Lagunar y sky-camera-cloud-analysis podían generar máscaras para las mismas capturas de cielo.

## Reproducción paso a paso

Desde la raíz de `code`, prepara el [entorno virtual](../../src/README.md) y ejecuta los comandos de cada fase en este orden. Cada fase conserva sus resultados en `output/` y permite elegir un directorio externo al repetirla.

1. [Generar las láminas](01_laminas/README.md) a partir de las capturas diarias de `data/raw/camera/` para revisar la variedad de cielos.
2. [Extraer las características](02_base_tipos_nube/README.md) de las 48 imágenes etiquetadas. El filtro de ángulo solar dejó 42 registros en la base.
3. [Comparar la segmentación](03_segmentacion/README.md) con dos capturas reservadas, una del 15 de febrero y otra del 15 de agosto de 2026. El comando usa la base archivada en la fase 02. Para usar la recién generada, pasa la ruta de su archivo `base_datos_tipos_nube.csv` a `--database`.

## Resultado

Ambos proyectos generaron máscaras para las dos capturas. Para medir qué método acierta más hacen falta máscaras de referencia y una región válida común.

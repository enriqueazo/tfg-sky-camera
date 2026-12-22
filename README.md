# Análisis de imágenes de cielo para el TFG

La [prueba 001](tests/001/README.md) prepara láminas diarias, extrae características de nubes y compara las máscaras generadas por el método de Luis Lagunar y sky-camera-cloud-analysis. El repositorio incluye los módulos usados, la calibración y las capturas necesarias para ejecutar las tres fases.

## Reproducir la prueba 001

Desde la raíz del clon, con Python 3.15 y una terminal Bash o Zsh:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r src/requirements.txt
salida=$(mktemp -d)
python src/utils/generar_laminas.py --input tests/001/01_laminas/input/camera --output "$salida/laminas"
python src/pruebas/extraer_caracteristicas.py --lagunar src/lagunar --input tests/001/02_base_tipos_nube/input/tipos_nube --output "$salida/base"
python src/pruebas/comparar_segmentacion.py --lagunar src/lagunar --sky src/sky_camera --database "$salida/base/base_datos_tipos_nube.csv" --input tests/001/03_segmentacion/input --output "$salida/segmentacion"
echo "$salida"
```

El resultado esperado son 17 láminas, 42 registros de características y dos pares de máscaras. Las instrucciones para procesar otros datos están en la [guía de herramientas](src/README.md).

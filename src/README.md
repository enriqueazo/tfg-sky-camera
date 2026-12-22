# Herramientas de análisis para el TFG

Este proyecto reúne herramientas para inspeccionar datos de piranómetros y preparar imágenes de cámara de cielo para el estudio de estimación de irradiancia solar. Actualmente incluye un inventario temporal de sensores y una utilidad para generar láminas de imágenes.

## Requisitos

- Python 3 y `pip`. Las instrucciones y el generador de láminas se han comprobado con Python 3.15.
- Las dependencias de `src/requirements.txt`: Pillow para las láminas y NumPy, pandas y OpenCV para las pruebas.
- Los datos que se vayan a analizar, organizados como se indica en cada apartado.

## Preparación del entorno

Se recomienda utilizar un entorno virtual. Ejecuta los comandos desde la carpeta raíz `code` del proyecto:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r src/requirements.txt
```

En Windows, activa el entorno con `.venv\Scripts\activate` en lugar de `source .venv/bin/activate`. Si `.venv` ya existe, no es necesario crearlo de nuevo: actívalo e instala las dependencias.

Selecciona `.venv/bin/python` como intérprete en el editor para que reconozca `PIL`. Para salir del entorno, ejecuta `deactivate`.

## Inventario de sensores

El inventario analiza archivos CSV de sensores y resume sus marcas temporales, valores disponibles y huecos. Por ejemplo:

```bash
python src/inspeccion/inventario_sensores.py \
  --input data/raw/sensors \
  --output data/interim/inventario_sensores.csv \
  --timestamp-column timestamp \
  --sensors P0 P1 P4 \
  --expected-interval 5
```

Adapta los nombres de las columnas y el intervalo a los datos disponibles. Para consultar todas las opciones:

```bash
python src/inspeccion/inventario_sensores.py --help
```

## Utilidades

### Generar láminas de imágenes

La utilidad crea un PNG por día con imágenes distribuidas a lo largo de un intervalo horario. Las carpetas de entrada deben llamarse `AAAAMMDD` y contener directamente imágenes JPG, JPEG o PNG cuyos nombres incluyan la fecha y hora como `AAAAMMDD_HHMMSS`, por ejemplo:

```text
data/raw/camera/
└── 20260115/
    └── rad_20260115_120000.jpg
```

Para generar un máximo de 26 imágenes por día:

```bash
python src/utils/generar_laminas.py \
  --input data/raw/camera \
  --output data/interim/laminas_cielo \
  --count 26
```

Por defecto, busca imágenes entre las 07:00 y las 19:30, usa 5 columnas y miniaturas de hasta 210 píxeles de lado. Se pueden cambiar estos valores:

```bash
python src/utils/generar_laminas.py \
  --input data/raw/camera \
  --output data/interim/laminas_personalizadas \
  --count 12 --start 09:00 --end 18:00 --columns 4 --size 250
```

Selecciona las imágenes más cercanas a horas repartidas uniformemente. Si coinciden o faltan imágenes, una lámina puede contener menos de las solicitadas. Las láminas existentes no se sobrescriben: usa otra carpeta de salida para generar una versión nueva.

Para consultar todas las opciones:

```bash
python src/utils/generar_laminas.py --help
```

## Pruebas reproducibles

Cada prueba tiene una carpeta numerada de tres dígitos en `tests/`, con un README general y una subcarpeta por fase. Consulta la [prueba 001](../tests/001/README.md) para ver sus entradas, resultados y comandos de reproducción. Los scripts de pruebas en `src/pruebas/` permiten elegir las carpetas de entrada y salida; consulta `--help` para ver sus opciones.

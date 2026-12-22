# Fase 02: base de características de tipos de nube

## Objetivo

Generar una base experimental para poner en marcha el clasificador k-NN de Luis. `output/` contiene el CSV de características y el de normalización obtenidos en la prueba original.

## Entradas

`input/tipos_nube/` contiene 48 copias de las imágenes con etiquetas provisionales por clase. `input/candidatas_base.md` documenta la selección y las imágenes descartadas. Los datos no incluyen las imágenes reservadas para evaluación del 15 de febrero y 15 de agosto. La extracción requiere el código de Luis en `../lagunar-code`; es la copia local revisada, sin identificador de versión Git.

## Reproducir

Desde la carpeta `code`, tras activar `.venv` e instalar `src/requirements.txt`:

```bash
python src/pruebas/extraer_caracteristicas.py \
  --lagunar ../lagunar-code \
  --input tests/001/02_base_tipos_nube/input/tipos_nube \
  --output /tmp/tfg-base-replicada
```

La carpeta de salida puede ser externa. Debe estar libre de los CSV de resultado; la utilidad no los sobrescribe. La prueba original produjo 42 filas: seis imágenes se excluyeron por superar el ángulo solar cenital permitido. El clasificador de Luis conserva sus pesos y normalizaciones originales: generar el CSV de normalización no modifica esas constantes.

Las etiquetas son provisionales y las clases están desequilibradas; esta base sirve para probar el funcionamiento, no para demostrar precisión.

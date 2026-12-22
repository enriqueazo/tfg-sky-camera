# Fase 01: láminas de imágenes

## Objetivo

Revisar visualmente la variedad de cielos por día para seleccionar imágenes. `output/` contiene las láminas generadas; `input/candidatas_iniciales.md` conserva la primera lista de candidatas, anterior a la selección ampliada.

## Entradas

Las capturas seleccionadas para reproducir las láminas están en `tests/001/01_laminas/input/camera/AAAAMMDD/`. Cada carpeta contiene JPG con fecha y hora en el nombre. No se incluyen los días completos en esta carpeta por su tamaño. Se necesita Python 3, Pillow y el script `src/utils/generar_laminas.py`.

## Reproducir

Desde la carpeta `code` y con el entorno virtual activado según `src/README.md`:

```bash
python src/utils/generar_laminas.py \
  --input tests/001/01_laminas/input/camera \
  --output /tmp/tfg-laminas-replicadas \
  --count 26 --start 07:00 --end 19:30 --columns 5 --size 210
```

La salida puede ser cualquier carpeta; usa una nueva, ya que el script no sobrescribe láminas existentes. Las nueve láminas iniciales guardadas en `output/` se generaron con una herramienta anterior de macOS: el script Python reproduce la selección y el propósito, pero el formato visual puede variar. Las ocho posteriores se generaron con el script Python. Cuando faltan capturas, la selección puede contener menos imágenes o tomar la más próxima.

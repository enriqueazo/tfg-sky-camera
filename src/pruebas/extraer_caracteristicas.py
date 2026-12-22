#!/usr/bin/env python3
"""Ejecuta la extracción de características de Luis con rutas explícitas."""

import argparse
import importlib.util
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lagunar', required=True, type=Path, help='Carpeta del código de Luis')
    parser.add_argument('--input', required=True, type=Path, help='Imágenes JPG en carpetas por tipo')
    parser.add_argument('--output', required=True, type=Path, help='Carpeta externa para los CSV')
    args = parser.parse_args()
    source = args.lagunar.resolve()
    script = source / 'cloud-classification-feature-extraction.py'
    if not script.is_file() or not args.input.is_dir():
        parser.error('No existe el código de Luis o la carpeta de imágenes')
    args.output.mkdir(parents=True, exist_ok=True)
    csv_path = args.output / 'base_datos_tipos_nube.csv'
    normalization = args.output / 'base_datos_tipos_nube_normalizacion.csv'
    if csv_path.exists() or normalization.exists():
        parser.error('Los CSV de salida ya existen; elige una carpeta nueva')
    sys.path.insert(0, str(source))
    spec = importlib.util.spec_from_file_location('extraccion_luis', script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    data, _ = module.extract_cloud_types_dataset(
        args.input.resolve(), csv_path, module.GLCM_LEVELS, module.GLCM_ANGLES_DEG,
        module.GLCM_DISTANCE_PIXELS, module.PIXEL_SAMPLE_SIZE, module.RANDOM_SEED,
    )
    print(f'{len(data)} imágenes procesadas; resultados en {args.output}')


if __name__ == '__main__':
    main()

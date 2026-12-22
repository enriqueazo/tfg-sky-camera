#!/usr/bin/env python3
"""Guarda máscaras de ambos proyectos y la posición solar para imágenes JPG."""

import argparse
import csv
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lagunar', type=Path, required=True, help='Carpeta del código de Luis')
    parser.add_argument('--sky', type=Path, required=True, help='Carpeta sky-camera-cloud-analysis')
    parser.add_argument('--database', type=Path, required=True, help='CSV de características de Luis')
    parser.add_argument('--input', type=Path, required=True, help='Carpeta con imágenes JPG de prueba')
    parser.add_argument('--output', type=Path, required=True, help='Carpeta externa para los resultados')
    args = parser.parse_args()
    if not (args.lagunar / 'general_functions.py').is_file() or not (args.sky / 'cloud_segmentation.py').is_file() or not args.database.is_file() or not args.input.is_dir():
        parser.error('Comprueba las rutas de los códigos, el CSV y las imágenes')
    paths = sorted(args.input.glob('*.jpg'))
    if not paths:
        parser.error('No se encontraron imágenes JPG en la carpeta de entrada')
    outputs = [args.output / f'{p.stem}_{suffix}' for p in paths for suffix in ('luis.png', 'propio.png', 'posicion_solar.jpg')]
    outputs.append(args.output / 'resultados.csv')
    if any(p.exists() for p in outputs):
        parser.error('Ya existen resultados con esos nombres; elige otra carpeta')
    import cv2
    sys.path.insert(0, str(args.lagunar.resolve()))
    import general_functions as gf
    sys.path.insert(0, str(args.sky.resolve()))
    import preprocessing as pp
    import cloud_segmentation as cs
    import config

    args.output.mkdir(parents=True, exist_ok=True)
    rows = []
    for path in paths:
        image = cv2.imread(str(path))
        if image is None or image.shape[:2] != (1080, 1080):
            raise ValueError(f'Imagen ilegible o con resolución distinta de 1080 × 1080: {path}')
        dt = gf.extract_datetime_from_filename(path.name)
        label = gf.estimate_cloud_type(image, dt, database_path=args.database.resolve())
        luis = gf.generate_cloud_binary_mask(image, label, dt)
        sky_mask = pp.build_circular_sky_mask(256, margin=config.SKY_MASK_MARGIN)
        channels = pp.preprocess(image, 256, sky_mask)
        own = cs.compute_cloud_mask(channels, config.RB_RATIO_THRESH, config.NORM_R_THRESH,
                                    config.SAT_THRESH, config.BRIGHT_THRESH, config.CLOUD_VOTE_MIN, sky_mask)
        zenith, azimuth = gf.get_solar_zenith_angle(dt), gf.get_solar_azimuth_angle(dt)
        x, y = gf._angular_coordinates_to_pixel(zenith, azimuth)
        marked = image.copy()
        cv2.drawMarker(marked, (x, y), (0, 0, 255), cv2.MARKER_CROSS, 40, 4)
        for suffix, data in [('luis.png', luis), ('propio.png', own), ('posicion_solar.jpg', marked)]:
            if not cv2.imwrite(str(args.output / f'{path.stem}_{suffix}'), data):
                raise OSError(f'No se pudo guardar {path.stem}_{suffix}')
        rows.append({'imagen': path.name, 'tipo_estimado_luis': label, 'sza_grados': round(zenith, 2),
                     'sol_x': x, 'sol_y': y, 'cobertura_propio': round(cs.cloud_fraction(own, sky_mask), 4)})
    with (args.output / 'resultados.csv').open('x', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f'{len(rows)} imágenes procesadas; resultados en {args.output}')


if __name__ == '__main__':
    main()

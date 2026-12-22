#!/usr/bin/env python3
"""Inventario temporal de CSV con una columna de fecha y columnas por sensor.

No modifica los archivos de entrada. Solo usa la biblioteca estándar de Python.
Un resumen corresponde a cada combinación archivo/sensor solicitado.
"""

import argparse
import csv
import math
import statistics
import sys
from datetime import datetime
from pathlib import Path


def args_cli():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input', required=True, type=Path, help='Carpeta de CSV o un CSV')
    p.add_argument('--output', required=True, type=Path, help='Ruta del CSV de inventario')
    p.add_argument('--timestamp-column', required=True, help='Nombre exacto de columna temporal')
    p.add_argument('--sensors', nargs='+', required=True, help='Nombres exactos de columnas de sensores')
    p.add_argument('--delimiter', default=',', help='Separador CSV: por defecto coma; ejemplo ";"')
    p.add_argument('--decimal', default='.', choices=['.', ','], help='Separador decimal de medidas')
    p.add_argument('--date-format', default=None, help='Formato strptime, p. ej. %%d/%%m/%%Y %%H:%%M:%%S; por defecto ISO')
    p.add_argument('--expected-interval', type=float, default=None, help='Frecuencia esperada en segundos, si se conoce')
    p.add_argument('--gap-factor', type=float, default=1.5, help='Un intervalo es hueco si supera factor × referencia (por defecto 1.5)')
    p.add_argument('--encoding', default='utf-8-sig', help='Codificación del CSV (por defecto utf-8-sig)')
    p.add_argument('--recursive', action='store_true', help='Buscar CSV también en subcarpetas')
    return p.parse_args()


def parse_datetime(value, fmt):
    value = (value or '').strip()
    if not value:
        return None
    try:
        return datetime.strptime(value, fmt) if fmt else datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        return None


def parse_measurement(value, decimal):
    """Devuelve vacío, numérico o no numérico; NaN e infinito se consideran no numéricos."""
    value = (value or '').strip()
    if not value:
        return 'vacio'
    if decimal == ',':
        value = value.replace(',', '.')
    try:
        return 'numerico' if math.isfinite(float(value)) else 'no_numerico'
    except ValueError:
        return 'no_numerico'


def scan_file(path, args):
    with path.open('r', encoding=args.encoding, newline='') as f:
        reader = csv.DictReader(f, delimiter=args.delimiter)
        if not reader.fieldnames:
            raise ValueError('CSV vacío o sin cabecera')
        if len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise ValueError('Cabeceras duplicadas; no se puede identificar la columna de forma inequívoca')
        required = [args.timestamp_column] + args.sensors
        missing = [col for col in required if col not in reader.fieldnames]
        if missing:
            raise ValueError('Columnas no encontradas: ' + ', '.join(missing) + '; cabeceras: ' + ', '.join(reader.fieldnames))
        stats = {sensor: {'numerico': 0, 'vacio': 0, 'no_numerico': 0} for sensor in args.sensors}
        times = []
        invalid_times = 0
        total = 0
        timezone_kinds = set()
        for row in reader:
            total += 1
            dt = parse_datetime(row.get(args.timestamp_column), args.date_format)
            if dt is None:
                invalid_times += 1
            else:
                aware = dt.utcoffset() is not None
                timezone_kinds.add('con_zona' if aware else 'sin_zona')
                times.append(dt)
            for sensor in args.sensors:
                stats[sensor][parse_measurement(row.get(sensor), args.decimal)] += 1

    if len(timezone_kinds) > 1:
        raise ValueError('Se mezclan fechas con y sin zona horaria; normalízalas antes de calcular intervalos')
    times.sort()
    diffs = [(b - a).total_seconds() for a, b in zip(times, times[1:])]
    duplicates = sum(1 for d in diffs if d == 0)
    positive = [d for d in diffs if d > 0]
    median = statistics.median(positive) if positive else None
    reference = args.expected_interval if args.expected_interval is not None else median
    gaps = sum(1 for d in positive if reference is not None and d > args.gap_factor * reference)
    rows = []
    for sensor, counts in stats.items():
        rows.append({
            'archivo': str(path), 'sensor': sensor, 'filas_totales': total,
            'primera_fecha': times[0].isoformat() if times else '',
            'ultima_fecha': times[-1].isoformat() if times else '',
            'fechas_validas': len(times), 'fechas_invalidas_o_vacias': invalid_times,
            'fechas_duplicadas': duplicates,
            'valores_numericos': counts['numerico'], 'valores_vacios': counts['vacio'],
            'valores_no_numericos': counts['no_numerico'],
            'intervalo_mediano_segundos': median if median is not None else '',
            'referencia_huecos_segundos': reference if reference is not None else '',
            'origen_referencia': 'indicada' if args.expected_interval is not None else ('mediana_observada' if median is not None else 'sin_datos'),
            'factor_hueco': args.gap_factor, 'numero_intervalos_con_hueco': gaps,
            'zona_en_fechas': next(iter(timezone_kinds), 'sin_fechas_validas'),
        })
    return rows


def main():
    args = args_cli()
    if len(args.delimiter) != 1:
        raise SystemExit('ERROR: --delimiter debe ser un solo carácter.')
    if args.expected_interval is not None and args.expected_interval <= 0:
        raise SystemExit('ERROR: --expected-interval debe ser positivo.')
    if args.gap_factor <= 1:
        raise SystemExit('ERROR: --gap-factor debe ser mayor que 1.')
    source = args.input.resolve()
    output = args.output.resolve()
    if source.is_file():
        files = [source]
    elif source.is_dir():
        files = sorted(p for p in (source.rglob('*') if args.recursive else source.iterdir()) if p.is_file() and p.suffix.lower() == '.csv' and p.resolve() != output)
    else:
        raise SystemExit('ERROR: la ruta de entrada no existe.')
    if not files:
        raise SystemExit('ERROR: no se encontraron archivos CSV de entrada.')
    if output in [p.resolve() for p in files]:
        raise SystemExit('ERROR: el archivo de salida coincide con una entrada.')
    results = []
    errors = []
    for path in files:
        try:
            results.extend(scan_file(path, args))
        except (OSError, UnicodeError, csv.Error, ValueError) as exc:
            errors.append((str(path), str(exc)))
            print(f'ERROR en {path}: {exc}', file=sys.stderr)
    if results:
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open('w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
            writer.writeheader()
            writer.writerows(results)
        print(f'Inventario generado: {output} ({len(results)} filas, {len(files) - len(errors)} archivos).')
    if errors:
        print(f'No se pudieron procesar {len(errors)} archivo(s); revisa los errores anteriores.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())

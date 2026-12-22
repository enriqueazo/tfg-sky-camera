#!/usr/bin/env python3
"""Genera una lámina por carpeta diaria con imágenes repartidas por hora."""

import argparse
import bisect
import math
import re
from datetime import datetime
from pathlib import Path


def hora(valor):
    try:
        return datetime.strptime(valor, "%H:%M").time()
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Usa una hora con formato HH:MM") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog="Requiere Pillow: python -m pip install Pillow")
    parser.add_argument("--input", type=Path, required=True, help="Carpeta que contiene subcarpetas por día")
    parser.add_argument("--output", type=Path, required=True, help="Carpeta donde guardar los PNG")
    parser.add_argument("--count", type=int, default=26, help="Número máximo de imágenes por día (por defecto: 26)")
    parser.add_argument("--start", type=hora, default=hora("07:00"), help="Primera hora incluida, HH:MM (por defecto: 07:00)")
    parser.add_argument("--end", type=hora, default=hora("19:30"), help="Última hora incluida, HH:MM (por defecto: 19:30)")
    parser.add_argument("--columns", type=int, default=5, help="Columnas de la lámina (por defecto: 5)")
    parser.add_argument("--size", type=int, default=210, help="Lado máximo de cada miniatura en píxeles (por defecto: 210)")
    args = parser.parse_args()
    if args.count < 1 or args.columns < 1 or args.size < 1 or args.start >= args.end:
        parser.error("--count, --columns y --size deben ser positivos y --start anterior a --end")
    if not args.input.is_dir():
        parser.error("La carpeta de entrada no existe")
    try:
        from PIL import Image, ImageDraw, ImageOps
    except ImportError:
        parser.exit(1, "Instala Pillow con: python -m pip install Pillow\n")

    start = args.start.hour * 3600 + args.start.minute * 60
    end = args.end.hour * 3600 + args.end.minute * 60
    days = sorted(p for p in args.input.iterdir() if p.is_dir() and re.fullmatch(r"\d{8}", p.name))
    if not days:
        parser.exit(1, "No se encontraron carpetas diarias AAAAMMDD.\n")
    args.output.mkdir(parents=True, exist_ok=True)
    for day in days:
        entries = []
        for path in sorted(day.iterdir()):
            match = re.search(r"(\d{8})_(\d{2})(\d{2})(\d{2})(?:\D|$)", path.stem)
            if not path.is_file() or path.suffix.lower() not in {".jpg", ".jpeg", ".png"} or not match or match[1] != day.name:
                continue
            hh, mm, ss = map(int, match.group(2, 3, 4))
            seconds = hh * 3600 + mm * 60 + ss
            if hh < 24 and mm < 60 and ss < 60 and start <= seconds <= end:
                entries.append((seconds, path))
        if not entries:
            print(f"{day.name}: sin imágenes en el intervalo")
            continue
        entries.sort()
        times = [entry[0] for entry in entries]
        chosen = []
        for i in range(args.count):
            target = (start + end) / 2 if args.count == 1 else start + i * (end - start) / (args.count - 1)
            pos = bisect.bisect_left(times, target)
            nearest = min((j for j in (pos - 1, pos) if 0 <= j < len(entries)), key=lambda j: abs(times[j] - target))
            if entries[nearest][1] not in chosen:
                chosen.append(entries[nearest][1])
        destination = args.output / f"{day.name}.png"
        if destination.exists():
            print(f"{destination}: ya existe; no se sobrescribe")
            continue
        columns = min(args.columns, len(chosen))
        cell_width, cell_height = args.size + 10, args.size + 30
        sheet = Image.new("RGB", (columns * cell_width, math.ceil(len(chosen) / columns) * cell_height), "white")
        draw = ImageDraw.Draw(sheet)
        for index, path in enumerate(chosen):
            x, y = (index % columns) * cell_width, (index // columns) * cell_height
            with Image.open(path) as source:
                thumbnail = ImageOps.contain(source.convert("RGB"), (args.size, args.size))
                sheet.paste(thumbnail, (x, y))
            draw.text((x + 2, y + args.size + 4), path.stem, fill="black")
        sheet.save(destination)
        print(f"{destination}: {len(chosen)} imágenes")


if __name__ == "__main__":
    main()

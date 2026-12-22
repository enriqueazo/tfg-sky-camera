import hashlib
import math
from functools import lru_cache
from pathlib import Path
import cv2
import general_data as gd
import general_functions as gf
import numpy as np
import pandas as pd

CLOUD_TYPES_PATH = Path("tipos_nube")
OUTPUT_CSV_PATH = Path("base_datos_tipos_nube.csv")
CLOUD_TYPES = ("cirrus_cirrocumulus", "clear_sky", "cumulus", "stratocumulos", "stratus_altostratus")
GLCM_LEVELS = 100
GLCM_ANGLES_DEG = (0, 45, 90, 135)
GLCM_DISTANCE_PIXELS = 1
PIXEL_SAMPLE_SIZE = 100000
RANDOM_SEED = 123
FEATURE_COLUMNS = [
    "mean_r",
    "mean_b",
    "std_b",
    "skewness_b",
    "mean_r_minus_g",
    "mean_r_minus_b",
    "mean_g_minus_b",
    "glcm_energy_b",
    "glcm_entropy_b",
    "glcm_contrast_b",
    "glcm_homogeneity_b",
]
@lru_cache(maxsize=8)
def _pixel_geometry(height, width):
    # Calcula IZA y azimut para todos los píxeles de una imagen.
    y, x = np.indices((height, width), dtype=np.float64)
    iza_deg = np.vectorize(gf.get_pixel_zenith_angle, otypes=[float],)(x, y)
    pixel_azimuth_deg = np.vectorize(gf.get_pixel_azimuth_angle, otypes=[float],)(x, y)
    return iza_deg, pixel_azimuth_deg

def _valid_pixel_mask(red, image_datetime):
    # Obtiene la máscara de píxeles geométricamente válidos.
    height, width = red.shape
    iza_deg, pixel_azimuth_deg = _pixel_geometry(height, width)
    solar_zenith_deg = gf.get_solar_zenith_angle(image_datetime)
    solar_azimuth_deg = gf.get_solar_azimuth_angle(image_datetime)
    iza_rad = np.radians(iza_deg)
    solar_zenith_rad = math.radians(solar_zenith_deg)
    relative_azimuth_rad = np.radians(pixel_azimuth_deg - solar_azimuth_deg)
    cos_spa = math.cos(solar_zenith_rad) * np.cos(iza_rad) + math.sin(
        solar_zenith_rad
    ) * np.sin(iza_rad) * np.cos(relative_azimuth_rad)
    spa_deg = np.degrees(np.arccos(np.clip(cos_spa, -1, 1)))
    inside_sky = iza_deg < gd.MAX_THETA
    solar_pixels = (red >= gd.MAX_R) & (spa_deg < gd.MIN_SPA)
    return inside_sky & ~solar_pixels

def _offset_from_angle(angle_deg, distance_pixels):
    # Convierte una orientación angular en un desplazamiento de imagen.
    angle_rad = math.radians(angle_deg)
    dx = int(round(distance_pixels * math.cos(angle_rad)))
    dy = -int(round(distance_pixels * math.sin(angle_rad)))
    if dx == 0 and dy == 0:
        raise ValueError("La orientación y la distancia producen un desplazamiento nulo.")
    return dx, dy

def _paired_slices(length, shift):
    # Crea los cortes necesarios para comparar píxeles desplazados.
    if abs(shift) >= length:
        return slice(0, 0), slice(0, 0)
    if shift >= 0:
        return slice(0, length - shift), slice(shift, length)
    return slice(-shift, length), slice(0, length + shift)

def _sample_valid_pixel_mask(valid_mask, sample_size, rng):
    # Muestrea uniformemente píxeles válidos sin reemplazo.
    valid_flat_indices = np.flatnonzero(valid_mask)
    if valid_flat_indices.size < 2:
        raise ValueError("Se necesitan al menos dos píxeles válidos.")
    if sample_size >= valid_flat_indices.size:
        return valid_mask.copy()
    sampled_flat_indices = rng.choice(valid_flat_indices, size=sample_size, replace=False,)
    sampled_mask = np.zeros(valid_mask.shape, dtype=bool,)
    sampled_mask.flat[sampled_flat_indices] = True
    return sampled_mask

def _glcm_for_offset(quantized_blue, sampled_mask, valid_mask, levels, dx, dy,):
    # Calcula una GLCM normalizada para un desplazamiento.
    height, width = quantized_blue.shape
    source_y, neighbour_y = _paired_slices(height, dy,)
    source_x, neighbour_x = _paired_slices(width, dx,)
    pair_mask = sampled_mask[source_y, source_x] & valid_mask[neighbour_y, neighbour_x]
    if not np.any(pair_mask):
        return None
    source_values = quantized_blue[source_y, source_x][pair_mask]
    neighbour_values = quantized_blue[neighbour_y, neighbour_x][pair_mask]
    pair_indices = source_values.astype(np.int64) * levels + neighbour_values.astype(np.int64)
    counts = np.bincount(pair_indices, minlength=levels**2,).reshape(levels, levels)
    return counts.astype(np.float64) / counts.sum()

def _mean_glcm(blue, sampled_mask, valid_mask, levels, angles_deg, distance_pixels,):
    # Calcula la GLCM media del canal azul.
    quantized_blue = np.floor(blue.astype(np.float64) * levels / 256).astype(np.int32)
    np.clip(quantized_blue, 0, levels - 1, out=quantized_blue,)
    offsets = []
    for angle_deg in angles_deg:
        offset = _offset_from_angle(angle_deg, distance_pixels,)
        if offset not in offsets:
            offsets.append(offset)
    matrices = []
    for dx, dy in offsets:
        matrix = _glcm_for_offset(
            quantized_blue=quantized_blue,
            sampled_mask=sampled_mask,
            valid_mask=valid_mask,
            levels=levels,
            dx=dx,
            dy=dy,
        )
        if matrix is not None:
            matrices.append(matrix)
    if not matrices:
        raise ValueError("No existen pares de píxeles válidos para calcular la GLCM.")
    return np.mean(matrices, axis=0)

def _glcm_features(glcm):
    # Calcula las características texturales de la GLCM.
    row, column = np.indices(glcm.shape, dtype=np.float64,)
    difference = row - column
    nonzero = glcm > 0
    return {
        "glcm_energy_b": float(np.sum(glcm**2)),
        "glcm_entropy_b": float(-np.sum(glcm[nonzero] * np.log2(glcm[nonzero]))),
        "glcm_contrast_b": float(np.sum((difference**2) * glcm)),
        "glcm_homogeneity_b": float(np.sum(glcm / (1 + np.abs(difference)))),
    }

def _spectral_features(red, green, blue, valid_mask,):
    # Calcula las características espectrales de la imagen.
    red_values = red[valid_mask].astype(np.float64)
    green_values = green[valid_mask].astype(np.float64)
    blue_values = blue[valid_mask].astype(np.float64)
    if blue_values.size < 2:
        raise ValueError("Se necesitan al menos dos píxeles válidos.")
    mean_r = float(np.mean(red_values))
    mean_g = float(np.mean(green_values))
    mean_b = float(np.mean(blue_values))
    std_b = float(np.std(blue_values, ddof=1))
    if std_b == 0:
        skewness_b = 0
    else:
        skewness_b = float(np.mean(((blue_values - mean_b) / std_b) ** 3))
    return {
        "mean_r": mean_r,
        "mean_b": mean_b,
        "std_b": std_b,
        "skewness_b": skewness_b,
        "mean_r_minus_g": mean_r - mean_g,
        "mean_r_minus_b": mean_r - mean_b,
        "mean_g_minus_b": mean_g - mean_b,
    }

def extract_features_from_image(
    image_path,
    cloud_type,
    cloud_types_path,
    glcm_levels,
    glcm_angles_deg,
    glcm_distance_pixels,
    pixel_sample_size,
    random_seed,
):
    # Extrae los metadatos y características de una imagen.
    image = cv2.imread(str(image_path), cv2.IMREAD_COLOR,)
    if image is None:
        raise ValueError(f"No se pudo leer la imagen: {image_path}")
    blue = image[:, :, 0]
    green = image[:, :, 1]
    red = image[:, :, 2]
    image_datetime = gf.extract_datetime_from_filename(image_path.name)
    solar_zenith_deg = gf.get_solar_zenith_angle(image_datetime)
    if solar_zenith_deg > gd.MAX_THETA:
        return None
    valid_mask = _valid_pixel_mask(red, image_datetime,)
    number_of_valid_pixels = int(np.count_nonzero(valid_mask))
    if number_of_valid_pixels < 2:
        raise ValueError("Quedan menos de dos píxeles válidos.")
    image_identifier = f"{cloud_type}/{image_path.name}"
    image_seed = int.from_bytes(
        hashlib.blake2b(image_identifier.encode("utf-8"), digest_size=8,).digest(),
        byteorder="little",
    )
    rng = np.random.default_rng(np.random.SeedSequence([random_seed, image_seed]))
    sampled_mask = _sample_valid_pixel_mask(valid_mask=valid_mask, sample_size=pixel_sample_size, rng=rng,)
    number_of_sampled_pixels = int(np.count_nonzero(sampled_mask))
    features = _spectral_features(red=red, green=green, blue=blue, valid_mask=sampled_mask,)
    glcm = _mean_glcm(
        blue=blue,
        sampled_mask=sampled_mask,
        valid_mask=valid_mask,
        levels=glcm_levels,
        angles_deg=glcm_angles_deg,
        distance_pixels=glcm_distance_pixels,
    )
    features.update(_glcm_features(glcm))
    return {
        "cloud_type": cloud_type,
        "filename": image_path.name,
        "relative_path": image_path.relative_to(cloud_types_path).as_posix(),
        "datetime": image_datetime.isoformat(),
        "valid_pixel_count": number_of_valid_pixels,
        "sampled_pixel_count": number_of_sampled_pixels,
        **features,
    }

def _iter_images(cloud_types_path):
    # Recorre las imágenes JPG de los cinco tipos de nube considerados.
    for cloud_type in CLOUD_TYPES:
        directory = cloud_types_path / cloud_type
        if not directory.is_dir():
            raise FileNotFoundError(f"No existe la carpeta: {directory}")
        for image_path in sorted(directory.rglob("*.jpg")):
            yield image_path, cloud_type

def _normalization_values(result):
    # Calcula la desviación típica de cada característica.
    values = result[FEATURE_COLUMNS].std(axis=0, ddof=1,)
    return pd.DataFrame(
        {
            "feature": FEATURE_COLUMNS,
            "normalization_value": [float(values[feature]) for feature in FEATURE_COLUMNS],
        }
    )

def extract_cloud_types_dataset(
    cloud_types_path,
    output_csv_path,
    glcm_levels,
    glcm_angles_deg,
    glcm_distance_pixels,
    pixel_sample_size,
    random_seed,
):
    # Extrae las características de todos los tipos de nube.
    if not cloud_types_path.is_dir():
        raise FileNotFoundError(f"No existe la carpeta: {cloud_types_path}")
    rows = []
    for image_path, cloud_type in _iter_images(cloud_types_path):
        row = extract_features_from_image(
            image_path=image_path,
            cloud_type=cloud_type,
            cloud_types_path=cloud_types_path,
            glcm_levels=glcm_levels,
            glcm_angles_deg=glcm_angles_deg,
            glcm_distance_pixels=glcm_distance_pixels,
            pixel_sample_size=pixel_sample_size,
            random_seed=random_seed,
        )
        if row is not None:
            rows.append(row)
    if not rows:
        raise RuntimeError("No se pudo procesar ninguna imagen.")
    metadata_columns = [
        "cloud_type",
        "filename",
        "relative_path",
        "datetime",
        "valid_pixel_count",
        "sampled_pixel_count",
    ]
    result = pd.DataFrame(rows)
    result = result[metadata_columns + FEATURE_COLUMNS]
    result.to_csv(output_csv_path, index=False, float_format="%.10g",)
    normalization_result = _normalization_values(result)
    normalization_path = output_csv_path.with_name(output_csv_path.stem + "_normalizacion.csv")
    normalization_result.to_csv(normalization_path, index=False, float_format="%.10g",)
    return result, normalization_result

def main():
    # Genera la base de datos de características de tipos de nube.
    extract_cloud_types_dataset(
        cloud_types_path=CLOUD_TYPES_PATH,
        output_csv_path=OUTPUT_CSV_PATH,
        glcm_levels=GLCM_LEVELS,
        glcm_angles_deg=GLCM_ANGLES_DEG,
        glcm_distance_pixels=GLCM_DISTANCE_PIXELS,
        pixel_sample_size=PIXEL_SAMPLE_SIZE,
        random_seed=RANDOM_SEED,
    )

if __name__ == "__main__":
    main()

import math
import re
import unicodedata
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo
import cv2
import general_data as gd
import numpy as np
import pandas as pd

# =============================================================================
# DETERMINACIÓN DE LA GEOMETRÍA SOLAR
# =============================================================================
def extract_datetime_from_filename(filename):
    # Extrae la fecha y hora de captura a partir del nombre de archivo.
    match = re.search(r"(\d{8})_(\d{6})", filename)
    if match is None:
        raise ValueError(f"No se encontró una fecha válida en '{filename}'")
    date_str = match.group(1)
    time_str = match.group(2)
    dt = datetime.strptime(date_str + time_str, "%Y%m%d%H%M%S")
    return dt.replace(tzinfo=ZoneInfo("Europe/Madrid"))

def _solar_position(dt):
    # Calcula los ángulos cenital y azimutal del Sol para un instante dado.
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=ZoneInfo("Europe/Madrid"))
    dt_utc = dt.astimezone(ZoneInfo("UTC"))
    timestamp = dt_utc.timestamp()
    jd = timestamp / 86400 + 2440587.5
    jc = (jd - 2451545) / 36525
    geom_mean_long_sun = (280.46646 + jc * (36000.76983 + jc * 0.0003032)) % 360
    geom_mean_anom_sun = 357.52911 + jc * (35999.05029 - 0.0001537 * jc)
    eccent_earth_orbit = 0.016708634 - jc * (0.000042037 + 0.0000001267 * jc)
    sun_eq_ctr = (
        math.sin(math.radians(geom_mean_anom_sun))* (1.914602 - jc * (0.004817 + 0.000014 * jc))
        + math.sin(math.radians(2 * geom_mean_anom_sun)) * (0.019993 - 0.000101 * jc)
        + math.sin(math.radians(3 * geom_mean_anom_sun)) * 0.000289
    )
    sun_true_long = geom_mean_long_sun + sun_eq_ctr
    omega = 125.04 - 1934.136 * jc
    sun_app_long = sun_true_long - 0.00569 - 0.00478 * math.sin(math.radians(omega))
    mean_obliq_ecliptic = 23+ (26 + ((21.448 - jc * (46.815 + jc * (0.00059 - jc * 0.001813))) / 60)) / 60
    obliq_corr = mean_obliq_ecliptic + 0.00256 * math.cos(math.radians(omega))
    solar_declination = math.degrees(
        math.asin(math.sin(math.radians(obliq_corr)) * math.sin(math.radians(sun_app_long)))
    )
    var_y = math.tan(math.radians(obliq_corr / 2)) ** 2
    eq_time = 4 * math.degrees(
        var_y * math.sin(2 * math.radians(geom_mean_long_sun))
        - 2 * eccent_earth_orbit * math.sin(math.radians(geom_mean_anom_sun))+ 4* eccent_earth_orbit* var_y
        * math.sin(math.radians(geom_mean_anom_sun))* math.cos(math.radians(2 * geom_mean_long_sun))
        - 0.5 * var_y**2 * math.sin(math.radians(4 * geom_mean_long_sun))
        - 1.25 * eccent_earth_orbit**2 * math.sin(math.radians(2 * geom_mean_anom_sun))
    )
    minutes = dt.hour * 60 + dt.minute + dt.second / 60
    timezone_offset = dt.utcoffset().total_seconds() / 3600
    true_solar_time = (minutes + eq_time + 4 * gd.LONGITUDE - 60 * timezone_offset) % 1440
    hour_angle = true_solar_time / 4 - 180
    if hour_angle < -180:
        hour_angle += 360
    lat_rad = math.radians(gd.LATITUDE)
    dec_rad = math.radians(solar_declination)
    ha_rad = math.radians(hour_angle)
    cos_zenith = math.sin(lat_rad) * math.sin(dec_rad) + math.cos(lat_rad) * math.cos(
        dec_rad
    ) * math.cos(ha_rad)
    cos_zenith = max(-1, min(1, cos_zenith))
    zenith = math.degrees(math.acos(cos_zenith))
    azimuth = math.degrees(
        math.atan2(
            math.sin(ha_rad),
            math.cos(ha_rad) * math.sin(lat_rad)
            - math.tan(dec_rad) * math.cos(lat_rad),
        )
    )
    azimuth = (azimuth + 180) % 360
    return zenith, azimuth

def get_solar_zenith_angle(dt):
    # Devuelve el ángulo cenital solar en grados.
    zenith, _ = _solar_position(dt)
    return zenith

def get_solar_azimuth_angle(dt):
    # Devuelve el ángulo azimutal solar en grados.
    _, azimuth = _solar_position(dt)
    return azimuth

# =============================================================================
# CONVERSIÓN ENTRE LOS SISTEMAS DE COORDENADAS DEL MUNDO Y DE LA CÁMARA
# =============================================================================
def get_pixel_zenith_angle(x, y):
    # Convierte la posición de un píxel en su ángulo cenital.
    return math.sqrt((x - gd.CENTER_X) ** 2 + (y - gd.CENTER_Y) ** 2)/ gd.FOCAL_DISTANCE* 360/ (2 * math.pi)

def get_pixel_azimuth_angle(x, y):
    # Convierte la posición de un píxel en su ángulo azimutal.
    return (math.atan2(y - gd.CENTER_Y, x - gd.CENTER_X) * 360 / (2 * math.pi) - gd.AZIMUTH_OFFSET_DEG)

def fixed_camera_angle_maps(image_shape):
    # Calcula los mapas angulares fijos y la región válida de la cámara.
    height, width = image_shape
    yy, xx = np.indices((height, width), dtype=np.float64)
    iza_deg = np.vectorize(get_pixel_zenith_angle, otypes=[float],)(xx, yy)
    pixel_azimuth_deg = np.vectorize(get_pixel_azimuth_angle, otypes=[float],)(xx, yy)
    valid_region = iza_deg <= gd.MAX_THETA
    return (iza_deg.astype(np.float32), pixel_azimuth_deg.astype(np.float32), valid_region)

def solar_pixel_angle_map(iza_deg, pixel_azimuth_deg, sza_deg, sun_azimuth_deg,):
    # Calcula el ángulo entre cada píxel y la posición del Sol.
    iza_rad = np.deg2rad(iza_deg)
    sza_rad = math.radians(sza_deg)
    delta_azimuth_rad = np.deg2rad(pixel_azimuth_deg - sun_azimuth_deg)
    cos_spa = np.cos(iza_rad) * math.cos(sza_rad) + np.sin(iza_rad) * math.sin(
        sza_rad
    ) * np.cos(delta_azimuth_rad)
    np.clip(cos_spa, -1, 1, out=cos_spa)
    return np.rad2deg(np.arccos(cos_spa)).astype(np.float32)

def _angular_coordinates_to_pixel(zenith_deg, azimuth_deg):
    # Convierte una dirección angular en coordenadas enteras de píxel.
    r = gd.FOCAL_DISTANCE * math.radians(zenith_deg)
    angle = math.radians(azimuth_deg + gd.AZIMUTH_OFFSET_DEG)
    x = gd.CENTER_X + r * math.cos(angle)
    y = gd.CENTER_Y + r * math.sin(angle)
    return (int(round(x)), int(round(y)))

def _continuous_angular_coordinates_to_pixel(zenith_deg, azimuth_deg):
    # Convierte una dirección angular en coordenadas continuas de la imagen.
    source_radius = gd.FOCAL_DISTANCE * math.radians(float(zenith_deg))
    source_angle = math.radians(float(azimuth_deg) + gd.AZIMUTH_OFFSET_DEG)
    source_x = gd.CENTER_X + source_radius * math.cos(source_angle)
    source_y = gd.CENTER_Y + source_radius * math.sin(source_angle)
    return source_x, source_y

# =============================================================================
# CLASIFICACIÓN DE NUBES
# =============================================================================
_CLOUD_TYPE_FEATURES = gd.CLOUD_TYPE_FEATURES
_CLOUD_TYPE_NORMALIZATION_CONSTANTS = {
    feature: gd.CLOUD_TYPE_NORMALIZATION_CONSTANTS[feature]
    for feature in _CLOUD_TYPE_FEATURES
}
_CLOUD_TYPE_WEIGHT_CONSTANTS = {
    feature: gd.CLOUD_TYPE_WEIGHT_CONSTANTS[feature] for feature in _CLOUD_TYPE_FEATURES
}
_CLOUD_TYPE_GLCM_LEVELS = gd.CLOUD_TYPE_GLCM_LEVELS
_CLOUD_TYPE_GLCM_ANGLES_DEG = gd.CLOUD_TYPE_GLCM_ANGLES_DEG
_CLOUD_TYPE_GLCM_DISTANCE_PIXELS = gd.CLOUD_TYPE_GLCM_DISTANCE_PIXELS
_CLOUD_TYPE_PIXEL_SAMPLE_SIZE = gd.CLOUD_TYPE_PIXEL_SAMPLE_SIZE
_CLOUD_TYPE_RANDOM_SEED = gd.CLOUD_TYPE_RANDOM_SEED

def _cloud_type_valid_pixel_mask(image, image_datetime):
    # Obtiene la máscara de píxeles válidos para la clasificación del tipo de nube.
    if not isinstance(image_datetime, datetime):
        raise TypeError("image_datetime debe ser un objeto datetime.")
    height, width = image.shape[:2]
    y, x = np.indices((height, width), dtype=np.float64)
    iza_deg = np.degrees(np.hypot(x - gd.CENTER_X, y - gd.CENTER_Y) / gd.FOCAL_DISTANCE)
    valid_mask = iza_deg < gd.MAX_THETA
    solar_zenith_deg = get_solar_zenith_angle(image_datetime)
    if solar_zenith_deg > gd.MAX_THETA:
        raise ValueError("La imagen no puede clasificarse porque su SZA supera MAX_THETA.")
    solar_azimuth_deg = get_solar_azimuth_angle(image_datetime)
    pixel_azimuth_deg = (np.degrees(np.arctan2(y - gd.CENTER_Y, x - gd.CENTER_X)) - gd.AZIMUTH_OFFSET_DEG)
    iza_rad = np.radians(iza_deg)
    solar_zenith_rad = math.radians(solar_zenith_deg)
    relative_azimuth_rad = np.radians(pixel_azimuth_deg - solar_azimuth_deg)
    cos_spa = math.cos(solar_zenith_rad) * np.cos(iza_rad) + math.sin(
        solar_zenith_rad
    ) * np.sin(iza_rad) * np.cos(relative_azimuth_rad)
    spa_deg = np.degrees(np.arccos(np.clip(cos_spa, -1, 1)))
    red = image[:, :, 2]
    solar_pixels = (red >= gd.MAX_R) & (spa_deg < gd.MIN_SPA)
    return valid_mask & ~solar_pixels

def _sample_cloud_type_pixels(valid_mask):
    # Selecciona de forma reproducible la muestra de píxeles usada en la clasificación.
    valid_indices = np.flatnonzero(valid_mask)
    if valid_indices.size < 2:
        raise ValueError("Se necesitan al menos dos píxeles válidos para estimar " "el tipo de nube.")
    if valid_indices.size <= _CLOUD_TYPE_PIXEL_SAMPLE_SIZE:
        return valid_mask.copy()
    rng = np.random.default_rng(_CLOUD_TYPE_RANDOM_SEED)
    selected_indices = rng.choice(valid_indices, size=_CLOUD_TYPE_PIXEL_SAMPLE_SIZE, replace=False,)
    sampled_mask = np.zeros(valid_mask.shape, dtype=bool)
    sampled_mask.flat[selected_indices] = True
    return sampled_mask

def _cloud_type_paired_slices(length, shift):
    # Obtiene los cortes necesarios para formar pares de píxeles desplazados.
    if abs(shift) >= length:
        return slice(0, 0), slice(0, 0)
    if shift >= 0:
        return slice(0, length - shift), slice(shift, length)
    return slice(-shift, length), slice(0, length + shift)

def _cloud_type_glcm_for_offset(quantized_blue, sampled_mask, valid_mask, dx, dy,):
    # Calcula la matriz GLCM normalizada para un desplazamiento determinado.
    height, width = quantized_blue.shape
    source_y, neighbour_y = _cloud_type_paired_slices(height, dy)
    source_x, neighbour_x = _cloud_type_paired_slices(width, dx)
    pair_mask = sampled_mask[source_y, source_x] & valid_mask[neighbour_y, neighbour_x]
    if not np.any(pair_mask):
        return None
    source_values = quantized_blue[source_y, source_x][pair_mask]
    neighbour_values = quantized_blue[neighbour_y, neighbour_x][pair_mask]
    pair_indices = source_values.astype(
        np.int64
    ) * _CLOUD_TYPE_GLCM_LEVELS + neighbour_values.astype(np.int64)
    counts = np.bincount(
        pair_indices,
        minlength=_CLOUD_TYPE_GLCM_LEVELS**2,
    ).reshape(_CLOUD_TYPE_GLCM_LEVELS, _CLOUD_TYPE_GLCM_LEVELS)
    return counts.astype(np.float64) / counts.sum()

def _extract_cloud_type_features_from_matrix(image, image_datetime):
    # Extrae las características espectrales y texturales usadas por el clasificador.
    if not isinstance(image, np.ndarray):
        raise TypeError("image debe ser una matriz numpy.")
    if image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("image debe tener forma (alto, ancho, 3) en BGR.")
    if image.size == 0:
        raise ValueError("image no puede estar vacía.")
    blue = image[:, :, 0]
    green = image[:, :, 1]
    red = image[:, :, 2]
    valid_mask = _cloud_type_valid_pixel_mask(image, image_datetime)
    sampled_mask = _sample_cloud_type_pixels(valid_mask)
    red_values = red[sampled_mask].astype(np.float64)
    green_values = green[sampled_mask].astype(np.float64)
    blue_values = blue[sampled_mask].astype(np.float64)
    mean_r = float(np.mean(red_values))
    mean_g = float(np.mean(green_values))
    mean_b = float(np.mean(blue_values))
    quantized_blue = np.floor(blue.astype(np.float64) * _CLOUD_TYPE_GLCM_LEVELS / 256).astype(np.int32)
    np.clip(quantized_blue, 0, _CLOUD_TYPE_GLCM_LEVELS - 1, out=quantized_blue,)
    glcm_matrices = []
    offsets = []
    for angle_deg in _CLOUD_TYPE_GLCM_ANGLES_DEG:
        angle_rad = math.radians(angle_deg)
        dx = int(round(_CLOUD_TYPE_GLCM_DISTANCE_PIXELS * math.cos(angle_rad)))
        dy = -int(round(_CLOUD_TYPE_GLCM_DISTANCE_PIXELS * math.sin(angle_rad)))
        if (dx, dy) in offsets:
            continue
        offsets.append((dx, dy))
        glcm = _cloud_type_glcm_for_offset(
            quantized_blue=quantized_blue,
            sampled_mask=sampled_mask,
            valid_mask=valid_mask,
            dx=dx,
            dy=dy,
        )
        if glcm is not None:
            glcm_matrices.append(glcm)
    if not glcm_matrices:
        raise ValueError("No existen pares de píxeles válidos para calcular la GLCM.")
    mean_glcm = np.mean(glcm_matrices, axis=0)
    row, column = np.indices(mean_glcm.shape, dtype=np.float64)
    difference = row - column
    return {
        "mean_r": mean_r,
        "mean_b": mean_b,
        "mean_r_minus_g": mean_r - mean_g,
        "mean_r_minus_b": mean_r - mean_b,
        "mean_g_minus_b": mean_g - mean_b,
        "glcm_energy_b": float(np.sum(mean_glcm**2)),
        "glcm_contrast_b": float(np.sum((difference**2) * mean_glcm)),
        "glcm_homogeneity_b": float(np.sum(mean_glcm / (1 + np.abs(difference)))),
    }

def _normalized_cloud_type_name(name):
    # Normaliza el nombre de una clase de nube para facilitar su comparación.
    normalized = unicodedata.normalize("NFKD", str(name))
    normalized = "".join(character for character in normalized if not unicodedata.combining(character))
    normalized = normalized.casefold()
    normalized = re.sub(r"[_\-]+", " ", normalized)
    normalized = re.sub(r"^\s*\d+\s*", "", normalized)
    normalized = re.sub(r"[^a-z0-9]+", " ", normalized)
    return " ".join(normalized.split())

def _is_mixture_cloud_type(name):
    # Determina si una etiqueta corresponde a la clase de mezcla de nubes.
    normalized = _normalized_cloud_type_name(name)
    aliases = ("mezcla", "mixture", "mixed cloud", "mixed clouds")
    return any(normalized == alias or normalized.startswith(alias + " ") for alias in aliases)

def _cloud_type_parameter_vector(constant_names, parameter_kind):
    # Construye un vector con los parámetros de clasificación definidos en general_data.
    values = []
    for feature in _CLOUD_TYPE_FEATURES:
        constant_name = constant_names[feature]
        if not hasattr(gd, constant_name):
            raise AttributeError(
                f"general_data no contiene {constant_name}, necesario "
                f"para {parameter_kind} {feature}."
            )
        values.append(getattr(gd, constant_name))
    return np.asarray(values, dtype=np.float64)

def estimate_cloud_type(
    image, image_datetime, database_path="base_datos_tipos_nube.csv",
):
    # Estima el tipo de nube mediante el clasificador k-NN configurado.
    query_features = _extract_cloud_type_features_from_matrix(image=image, image_datetime=image_datetime,)
    database_path = Path(database_path)
    if not database_path.is_file():
        raise FileNotFoundError(f"No existe la base de datos de tipos de nube: {database_path}")
    database = pd.read_csv(database_path)
    required_columns = {"cloud_type", *_CLOUD_TYPE_FEATURES}
    missing_columns = sorted(required_columns - set(database.columns))
    if missing_columns:
        raise ValueError("La base de datos no contiene las columnas necesarias: "+ ", ".join(missing_columns))
    mixture_mask = database["cloud_type"].map(_is_mixture_cloud_type)
    database = database.loc[~mixture_mask].reset_index(drop=True)
    if database.empty:
        raise ValueError("La base de datos no contiene imágenes de clases individuales.")
    reference_features = (
        database.loc[:, _CLOUD_TYPE_FEATURES]
        .apply(pd.to_numeric, errors="coerce",)
        .to_numpy(dtype=np.float64)
    )
    if not np.all(np.isfinite(reference_features)):
        invalid_row, invalid_column = np.argwhere(~np.isfinite(reference_features))[0]
        raise ValueError(
            "La base de datos contiene un valor no numérico o no finito en "
            f"la fila {invalid_row + 2}, característica "
            f"{_CLOUD_TYPE_FEATURES[invalid_column]}."
        )
    normalizations = _cloud_type_parameter_vector(_CLOUD_TYPE_NORMALIZATION_CONSTANTS, "normalizar",)
    weights = _cloud_type_parameter_vector(_CLOUD_TYPE_WEIGHT_CONSTANTS, "ponderar",)
    weight_sum = np.sum(weights)
    weights = weights / weight_sum
    query_vector = np.asarray(
        [query_features[feature] for feature in _CLOUD_TYPE_FEATURES],
        dtype=np.float64,
    )
    normalized_query = query_vector / normalizations
    normalized_references = reference_features / normalizations
    distances = np.sum(weights * np.abs(normalized_references - normalized_query), axis=1,)
    k = gd.K
    if k > len(database):
        raise ValueError(f"K={k} supera las {len(database)} imágenes disponibles " "en la base de datos.")
    nearest_indices = np.argsort(distances, kind="mergesort")[:k]
    nearest_labels = [str(database.iloc[index]["cloud_type"]) for index in nearest_indices]
    counts = {}
    for label in nearest_labels:
        counts[label] = counts.get(label, 0) + 1
    maximum_count = max(counts.values())
    tied_classes = {label for label, count in counts.items() if count == maximum_count}
    return next(label for label in nearest_labels if label in tied_classes)

# =============================================================================
# SEGMENTACIÓN DE NUBES
# =============================================================================
def classify_pixels_as_cloud_by_normalized_r_minus_b(pixels, cloud_type):
    # Clasifica los píxeles como nube o cielo mediante el predictor normalizado
    # (R-B)/(R+B).
    if cloud_type == "clear_sky":
        return [False] * len(pixels)
    thresholds_by_cloud_type = {
        "cirrus_cirrocumulus": gd.CIRRUS_CIRROSTRATUS_NORMALIZED_RB_THRESHOLD,
        "cumulus": gd.CUMULUS_NORMALIZED_RB_THRESHOLD,
        "stratocumulos": gd.STRATOCUMULUS_NORMALIZED_RB_THRESHOLD,
        "stratus_altostratus": gd.STRATUS_ALTOSTRATUS_NORMALIZED_RB_THRESHOLD,
    }
    try:
        threshold = thresholds_by_cloud_type[cloud_type]
    except KeyError as exc:
        valid_cloud_types = ", ".join(("clear_sky", *thresholds_by_cloud_type))
        raise ValueError(
            f"Tipo de nube no reconocido: {cloud_type!r}. "
            f"Tipos admitidos: {valid_cloud_types}."
        ) from exc
    results = [None] * len(pixels)
    for i, pixel in enumerate(pixels):
        R, B, SPA, IZA = pixel
        if R >= gd.MAX_R and SPA < gd.MIN_SPA:
            continue
        if IZA > gd.MAX_THETA:
            continue
        denominator = R + B
        if denominator == 0:
            continue
        normalized_rb = (R - B) / denominator
        if not math.isfinite(normalized_rb):
            continue
        results[i] = bool(normalized_rb > threshold)
    return results

def classify_pixels_as_cloud_by_r_minus_b(pixels, cloud_type):
    # Clasifica los píxeles delegando en el predictor normalizado
    # (R-B)/(R+B).
    return classify_pixels_as_cloud_by_normalized_r_minus_b(pixels=pixels, cloud_type=cloud_type,)

def _validate_three_channel_image(image, parameter_name="image"):
    # Comprueba que la imagen tenga el formato BGR esperado.
    if not isinstance(image, np.ndarray):
        raise TypeError(f"{parameter_name} debe ser una matriz numpy.")
    if image.size == 0:
        raise ValueError(f"{parameter_name} no puede estar vacía.")
    if image.ndim != 3 or image.shape[2] != 3:
        raise ValueError(f"{parameter_name} debe tener forma (alto, ancho, 3) en BGR.")
    return image

def generate_cloud_binary_mask(image, cloud_type, image_datetime):
    # Genera la máscara binaria de nube y cielo a partir de la imagen original.
    image = _validate_three_channel_image(image)
    if not isinstance(image_datetime, datetime):
        raise TypeError("image_datetime debe ser un objeto datetime.")
    step = gd.CLOUD_MASK_PIXEL_STEP_PX
    height, width = image.shape[:2]
    sample_y = np.arange(0, height, step, dtype=np.int32)
    sample_x = np.arange(0, width, step, dtype=np.int32)
    yy, xx = np.meshgrid(sample_y, sample_x, indexing="ij")
    red = image[yy, xx, 2].astype(np.float64)
    blue = image[yy, xx, 0].astype(np.float64)
    iza_deg = np.degrees(
        np.hypot(xx.astype(np.float64) - gd.CENTER_X, yy.astype(np.float64) - gd.CENTER_Y)
        / float(gd.FOCAL_DISTANCE)
    )
    pixel_azimuth_deg = np.degrees(
        np.arctan2(yy - gd.CENTER_Y, xx - gd.CENTER_X)
    ) - float(gd.AZIMUTH_OFFSET_DEG)
    sza_deg = float(get_solar_zenith_angle(image_datetime))
    solar_azimuth_deg = float(get_solar_azimuth_angle(image_datetime))
    sza_rad = math.radians(sza_deg)
    iza_rad = np.radians(iza_deg)
    relative_azimuth_rad = np.radians(pixel_azimuth_deg - solar_azimuth_deg)
    cos_spa = math.cos(sza_rad) * np.cos(iza_rad) + math.sin(sza_rad) * np.sin(
        iza_rad
    ) * np.cos(relative_azimuth_rad)
    spa_deg = np.degrees(np.arccos(np.clip(cos_spa, -1, 1)))
    pixels = list(zip(red.ravel(), blue.ravel(), spa_deg.ravel(), iza_deg.ravel(),))
    classifications = classify_pixels_as_cloud_by_normalized_r_minus_b(
        pixels=pixels,
        cloud_type=cloud_type,
    )
    coarse = np.fromiter(
        (classification is True for classification in classifications),
        dtype=np.uint8,
        count=len(classifications),
    ).reshape(yy.shape)
    nearest_sample_x = np.clip(
        np.rint(np.arange(width, dtype=np.float64) / step).astype(np.int64),
        0,
        sample_x.size - 1,
    )
    nearest_sample_y = np.clip(
        np.rint(np.arange(height, dtype=np.float64) / step).astype(np.int64),
        0,
        sample_y.size - 1,
    )
    full_mask = coarse[nearest_sample_y[:, None], nearest_sample_x[None, :]]
    return (full_mask * 255).astype(np.uint8, copy=False)

def generate_cloud_binary_image(image, cloud_type, image_datetime):
    # Genera una imagen binaria de nube y cielo reutilizando la máscara
    # calculada por generate_cloud_binary_mask.
    return generate_cloud_binary_mask(image, cloud_type, image_datetime)

# =============================================================================
# SEGUIMIENTO DE NUBES
# =============================================================================
def _effective_sky_rectification_k():
    # Calcula la constante efectiva de rectificación respetando el tamaño máximo
    # configurado.
    max_theta_deg = gd.SKY_RECTIFICATION_MAX_THETA_DEG
    requested_k = gd.SKY_RECTIFICATION_K
    max_side = gd.SKY_RECTIFICATION_MAX_SIDE_PX
    if max_side % 2 == 0:
        max_side -= 1
    maximum_radius = (max_side - 1) / 2
    return min(requested_k, maximum_radius / math.tan(math.radians(max_theta_deg)),)

def _rectified_target_geometry():
    # Obtiene el radio, lado y constante efectiva de la imagen rectificada.
    k = _effective_sky_rectification_k()
    radius = int(math.ceil(k * math.tan(math.radians(gd.SKY_RECTIFICATION_MAX_THETA_DEG))))
    return radius, 2 * radius + 1, k
@lru_cache(maxsize=8)
def _build_sky_rectification_maps(source_height, source_width):
    # Construye los mapas de remapeo entre la imagen rectificada y la imagen de
    # ojo de pez.
    target_radius, target_size, k = _rectified_target_geometry()
    max_theta_deg = gd.SKY_RECTIFICATION_MAX_THETA_DEG
    target_y, target_x = np.indices((target_size, target_size), dtype=np.float64)
    x_prime = target_x - target_radius
    y_prime = target_radius - target_y
    radius_px = np.hypot(x_prime, y_prime)
    theta_rad = np.arctan2(radius_px, k)
    phi_rad = np.arctan2(y_prime, x_prime)
    source_radius = gd.FOCAL_DISTANCE * theta_rad
    source_angle = phi_rad + math.radians(gd.AZIMUTH_OFFSET_DEG)
    map_x = (float(gd.CENTER_X) + source_radius * np.cos(source_angle)).astype(np.float32)
    map_y = (float(gd.CENTER_Y) + source_radius * np.sin(source_angle)).astype(np.float32)
    theta_deg = np.degrees(theta_rad)
    valid_target = theta_deg <= max_theta_deg
    valid_target &= (
        (map_x >= -0.5)
        & (map_x <= source_width - 0.5)
        & (map_y >= -0.5)
        & (map_y <= source_height - 0.5)
    )
    map_x[~valid_target] = -1
    map_y[~valid_target] = -1
    return map_x, map_y, valid_target

def rectify_sky_image(image):
    # Rectifica una imagen de cielo mediante la proyección gnomónica
    # definida por los parámetros de rectificación.
    image = _validate_three_channel_image(image)
    map_x, map_y, valid_target = _build_sky_rectification_maps(image.shape[0], image.shape[1])
    background = gd.SKY_RECTIFICATION_BACKGROUND_VALUE
    rectified = cv2.remap(
        image,
        map_x,
        map_y,
        interpolation=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=background,
    )
    rectified[~valid_target] = np.asarray(background, dtype=image.dtype)
    return rectified

def _validate_binary_sky_image(binary_image, parameter_name="binary_image"):
    # Comprueba y normaliza el formato de una máscara binaria de cielo y nube.
    if not isinstance(binary_image, np.ndarray):
        raise TypeError(f"{parameter_name} debe ser una matriz numpy.")
    if binary_image.size == 0:
        raise ValueError(f"{parameter_name} no puede estar vacía.")
    if binary_image.ndim == 3 and binary_image.shape[2] == 1:
        working = binary_image[:, :, 0]
    elif binary_image.ndim == 2:
        working = binary_image
    else:
        raise ValueError(f"{parameter_name} debe ser bidimensional o tener un único canal.")
    unique_values = np.unique(working)
    if not (
        np.isin(unique_values, [False, True]).all()
        or np.isin(unique_values, [0, 1]).all()
        or np.isin(unique_values, [0, 255]).all()
    ):
        raise ValueError(f"{parameter_name} debe contener solo False/True, 0/1 o 0/255.")
    return working

def rectify_binary_sky_image(binary_image):
    # Rectifica una máscara binaria utilizando los mismos mapas geométricos que
    # la imagen.
    working = _validate_binary_sky_image(binary_image)
    map_x, map_y, valid_target = _build_sky_rectification_maps(working.shape[0], working.shape[1])
    input_is_bool = working.dtype == np.bool_
    remap_input = working.astype(np.uint8) if input_is_bool else working
    background = int(gd.SKY_BINARY_RECTIFICATION_BACKGROUND_VALUE)
    rectified = cv2.remap(
        remap_input,
        map_x,
        map_y,
        interpolation=cv2.INTER_NEAREST,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=background,
    )
    rectified[~valid_target] = background
    if input_is_bool:
        return rectified != 0
    return rectified.astype(working.dtype, copy=False)

def _rectified_angular_geometry(shape, image_datetime):
    # Calcula la geometría angular asociada a cada píxel de una imagen rectificada.
    if not isinstance(image_datetime, datetime):
        raise TypeError("image_datetime debe ser un objeto datetime.")
    height, width = shape[:2]
    if height != width or height % 2 != 1:
        raise ValueError("La imagen rectificada debe ser cuadrada y tener lado impar.")
    center = (width - 1) / 2
    y, x = np.indices((height, width), dtype=np.float64)
    x_prime = x - center
    y_prime = center - y
    radius_px = np.hypot(x_prime, y_prime)
    iza_rad = np.arctan2(radius_px, _effective_sky_rectification_k())
    iza_deg = np.degrees(iza_rad)
    pixel_azimuth_deg = np.degrees(np.arctan2(y_prime, x_prime)) % 360
    sza_deg = float(get_solar_zenith_angle(image_datetime))
    solar_azimuth_deg = float(get_solar_azimuth_angle(image_datetime))
    sza_rad = math.radians(sza_deg)
    relative_azimuth_rad = np.radians(pixel_azimuth_deg - solar_azimuth_deg)
    cos_spa = math.cos(sza_rad) * np.cos(iza_rad) + math.sin(sza_rad) * np.sin(
        iza_rad
    ) * np.cos(relative_azimuth_rad)
    spa_deg = np.degrees(np.arccos(np.clip(cos_spa, -1, 1)))
    return iza_deg, spa_deg, sza_deg

def _rectified_motion_valid_mask(image, image_datetime):
    # Obtiene la región válida de la imagen rectificada para estimar el movimiento
    # de nubes.
    iza_deg, spa_deg, sza_deg = _rectified_angular_geometry(image.shape, image_datetime,)
    if sza_deg > gd.MAX_THETA:
        raise ValueError(f"SZA={sza_deg:.3f}° supera MAX_THETA={gd.MAX_THETA:.3f}°.")
    red = image[:, :, 2].astype(np.float64)
    valid = (
        (iza_deg <= float(gd.SKY_RECTIFICATION_MAX_THETA_DEG))
        & (spa_deg <= gd.CLOUD_MOTION_SPA_MAX_DEG)
        & ~((red >= gd.MAX_R) & (spa_deg < gd.MIN_SPA))
    )
    return valid, iza_deg

def is_sky_image_grayscale(image):
    # Detecta si una imagen de cielo está codificada efectivamente en escala de grises.
    image = _validate_three_channel_image(image)
    height, width = image.shape[:2]
    rectified_radius, rectified_side, k = _rectified_target_geometry()
    if height == rectified_side and width == rectified_side:
        y, x = np.indices((height, width), dtype=np.float64)
        iza_deg = np.degrees(np.arctan2(np.hypot(x - rectified_radius, rectified_radius - y), k,))
    else:
        y, x = np.indices((height, width), dtype=np.float64)
        iza_deg = np.degrees(np.hypot(x - gd.CENTER_X, y - gd.CENTER_Y) / gd.FOCAL_DISTANCE)
    step = gd.GRAYSCALE_TEST_GRID_STEP_PX
    sample_size = gd.GRAYSCALE_TEST_SAMPLE_SIZE
    grid_y = np.arange(0, height, step)
    grid_x = np.arange(0, width, step)
    yy, xx = np.meshgrid(grid_y, grid_x, indexing="ij")
    valid = iza_deg[yy, xx] <= gd.MAX_THETA
    sample_y = yy[valid]
    sample_x = xx[valid]
    if sample_x.size == 0:
        return False
    if sample_x.size > sample_size:
        rng = np.random.default_rng(gd.GRAYSCALE_TEST_RANDOM_SEED)
        selected = rng.choice(sample_x.size, size=sample_size, replace=False,)
        sample_x = sample_x[selected]
        sample_y = sample_y[selected]
    values = image[sample_y, sample_x]
    return bool(np.all((values[:, 0] == values[:, 1]) & (values[:, 1] == values[:, 2])))

def _normalized_r_minus_b(image):
    # Calcula el predictor normalizado (R-B)/(R+B) para toda la imagen.
    blue = image[:, :, 0].astype(np.float64)
    red = image[:, :, 2].astype(np.float64)
    denominator = red + blue
    result = np.full(red.shape, np.nan, dtype=np.float64)
    valid = denominator != 0
    result[valid] = (red[valid] - blue[valid]) / denominator[valid]
    return result

def _scale_cloud_motion_feature_to_uint8(values, valid_mask):
    # Escala la característica usada por Lucas-Kanade al intervalo uint8.
    finite = valid_mask & np.isfinite(values)
    if not np.any(finite):
        return np.zeros(values.shape, dtype=np.uint8)
    percentiles = gd.CLOUD_MOTION_LK_FEATURE_SCALING_PERCENTILES
    low, high = np.percentile(values[finite], percentiles)
    if high <= low:
        return np.zeros(values.shape, dtype=np.uint8)
    scaled = np.clip((values - low) / (high - low), 0, 1)
    scaled[~np.isfinite(scaled)] = 0
    result = np.round(255 * scaled).astype(np.uint8)
    result[~valid_mask] = 0
    return np.ascontiguousarray(result)

def _representative_cloud_motion_vector(vectors):
    # Obtiene el vector de desplazamiento representativo a partir de los vectores
    # aceptados.
    vectors = np.asarray(vectors, dtype=np.float64)
    if vectors.ndim != 2 or vectors.shape[1] != 2:
        raise ValueError("vectors debe tener forma (N, 2).")
    finite = np.all(np.isfinite(vectors), axis=1)
    vectors = vectors[finite]
    if vectors.shape[0] == 0:
        raise ValueError("No hay vectores finitos para obtener el representativo.")
    sector_width_deg = gd.CLOUD_MOTION_REPRESENTATIVE_SECTOR_WIDTH_DEG
    number_of_sectors_float = 360 / sector_width_deg
    number_of_sectors = int(round(number_of_sectors_float))
    magnitudes = np.linalg.norm(vectors, axis=1)
    nonzero = magnitudes > 0
    if not np.any(nonzero):
        return np.zeros(2, dtype=np.float64)
    vectors = vectors[nonzero]
    magnitudes = magnitudes[nonzero]
    angles_deg = np.degrees(np.arctan2(vectors[:, 1], vectors[:, 0])) % 360
    sector_indices = np.floor(angles_deg / sector_width_deg).astype(np.int64)
    sector_indices = np.clip(sector_indices, 0, number_of_sectors - 1,)
    counts = np.bincount(sector_indices, minlength=number_of_sectors,)
    dominant_sector = int(np.argmax(counts))
    in_dominant_sector = sector_indices == dominant_sector
    dominant_angles_deg = angles_deg[in_dominant_sector]
    dominant_magnitudes = magnitudes[in_dominant_sector]
    representative_angle_deg = float(np.mean(dominant_angles_deg))
    representative_magnitude = float(np.mean(dominant_magnitudes))
    representative_angle_rad = math.radians(representative_angle_deg)
    return np.asarray(
        [
            representative_magnitude * math.cos(representative_angle_rad),
            representative_magnitude * math.sin(representative_angle_rad),
        ],
        dtype=np.float64,
    )

def estimate_cloud_displacement_velocity(image1, image2, cloud_binary_image1, datetime1, datetime2,):
    # Estima la velocidad de desplazamiento de las nubes mediante Lucas-Kanade
    # piramidal.
    image1 = _validate_three_channel_image(image1, "image1")
    image2 = _validate_three_channel_image(image2, "image2")
    cloud_binary_image1 = _validate_binary_sky_image(cloud_binary_image1, "cloud_binary_image1",)
    if cloud_binary_image1.shape != image1.shape[:2]:
        raise ValueError("cloud_binary_image1 debe tener el mismo alto y ancho que image1.")
    if not isinstance(datetime1, datetime) or not isinstance(datetime2, datetime):
        raise TypeError("datetime1 y datetime2 deben ser objetos datetime.")
    delta_seconds = (datetime2 - datetime1).total_seconds()
    if not math.isfinite(delta_seconds) or delta_seconds <= 0:
        raise ValueError("datetime2 debe ser posterior a datetime1.")
    rectified1 = rectify_sky_image(image1)
    rectified2 = rectify_sky_image(image2)
    rectified_cloud_mask1 = rectify_binary_sky_image(cloud_binary_image1)
    if rectified1.shape != rectified2.shape:
        raise ValueError("Las imágenes rectificadas no tienen la misma forma.")
    if gd.REJECT_GRAYSCALE_IMAGES_FOR_CLOUD_MOTION:
        if is_sky_image_grayscale(rectified1):
            raise ValueError("image1 es una imagen RGB en escala de grises.")
        if is_sky_image_grayscale(rectified2):
            raise ValueError("image2 es una imagen RGB en escala de grises.")
    valid1, _ = _rectified_motion_valid_mask(rectified1, datetime1)
    valid2, _ = _rectified_motion_valid_mask(rectified2, datetime2)
    feature1 = _normalized_r_minus_b(rectified1)
    feature2 = _normalized_r_minus_b(rectified2)
    input1 = _scale_cloud_motion_feature_to_uint8(feature1, valid1)
    input2 = _scale_cloud_motion_feature_to_uint8(feature2, valid2)
    point_mask = (valid1 & (rectified_cloud_mask1 != 0) & np.isfinite(feature1)).astype(np.uint8) * 255
    minimum_vectors = int(gd.CLOUD_MOTION_MINIMUM_LK_VECTORS)
    points1 = cv2.goodFeaturesToTrack(
        input1,
        maxCorners=int(gd.CLOUD_MOTION_FEATURE_POINT_MAX_CORNERS),
        qualityLevel=float(gd.CLOUD_MOTION_FEATURE_POINT_QUALITY_LEVEL),
        minDistance=float(gd.CLOUD_MOTION_FEATURE_POINT_MIN_DISTANCE_PX),
        mask=point_mask,
        blockSize=int(gd.CLOUD_MOTION_FEATURE_POINT_BLOCK_SIZE),
        useHarrisDetector=False,
    )
    if points1 is None or len(points1) < minimum_vectors:
        raise ValueError("No se detectaron suficientes puntos Shi-Tomasi.")
    criteria = (
        cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT,
        int(gd.CLOUD_MOTION_LK_MAX_ITERATIONS),
        float(gd.CLOUD_MOTION_LK_EPSILON)
    )
    lk_arguments = dict(
        winSize=tuple(int(value) for value in gd.CLOUD_MOTION_LK_WINDOW_SIZE),
        maxLevel=int(gd.CLOUD_MOTION_LK_MAX_LEVEL),
        criteria=criteria,
        flags=0,
        minEigThreshold=float(gd.CLOUD_MOTION_LK_MIN_EIG_THRESHOLD),
    )
    points2, status_forward, _ = cv2.calcOpticalFlowPyrLK(input1, input2, points1, None, **lk_arguments)
    if points2 is None or status_forward is None:
        raise ValueError("Lucas-Kanade no devolvió correspondencias.")
    points1_back, status_backward, _ = cv2.calcOpticalFlowPyrLK(
        input2, input1, points2, None, **lk_arguments
    )
    if points1_back is None or status_backward is None:
        raise ValueError("No se pudo completar la comprobación ida-vuelta.")
    p1 = points1.reshape(-1, 2)
    p2 = points2.reshape(-1, 2)
    p1_back = points1_back.reshape(-1, 2)
    fb_error = np.linalg.norm(p1_back - p1, axis=1)
    valid_tracks = (
        (status_forward.reshape(-1) == 1)
        & (status_backward.reshape(-1) == 1)
        & np.isfinite(fb_error)
        & (fb_error <= float(gd.CLOUD_MOTION_FORWARD_BACKWARD_MAX_ERROR_PX))
    )
    if np.count_nonzero(valid_tracks) < minimum_vectors:
        raise ValueError("Quedaron muy pocos vectores tras la comprobación ida- vuelta.")
    p1_valid = p1[valid_tracks]
    p2_valid = p2[valid_tracks]
    vectors = np.column_stack((p2_valid[:, 0] - p1_valid[:, 0], -(p2_valid[:, 1] - p1_valid[:, 1])))
    preliminary = np.median(vectors, axis=0)
    residuals = np.linalg.norm(vectors - preliminary, axis=1)
    residual_median = float(np.median(residuals))
    residual_mad = float(np.median(np.abs(residuals - residual_median)))
    robust_sigma = max(1.4826 * residual_mad, 1e-6)
    robust = residuals <= (residual_median + float(gd.CLOUD_MOTION_ROBUST_MAD_MULTIPLIER) * robust_sigma)
    vectors = vectors[robust]
    vectors = vectors[np.all(np.isfinite(vectors), axis=1)]
    if vectors.shape[0] < minimum_vectors:
        raise ValueError("Quedaron muy pocos vectores tras el filtrado robusto MAD.")
    displacement = _representative_cloud_motion_vector(vectors)
    return displacement / (float(gd.SKY_RECTIFICATION_K) * delta_seconds)

def rectify_binary_sky_images(binary_image):
    # Rectifica una imagen binaria mediante rectify_binary_sky_image.
    return rectify_binary_sky_image(binary_image)

# =============================================================================
# OBTENCIÓN DE IRRADIANCIA DE CIELO DESPEJADO
# =============================================================================
def _get_previous_value(csv_path, dt, value_column):
    # Obtiene del CSV el último valor disponible anterior o igual al instante indicado.
    df = pd.read_csv(csv_path)
    df["datetime"] = pd.to_datetime(df["datetime"])
    if dt.tzinfo is not None:
        dt_cmp = dt.replace(tzinfo=None)
    else:
        dt_cmp = dt
    df = df[df["datetime"] <= dt_cmp]
    if df.empty:
        raise ValueError(f"No hay datos anteriores o iguales a {dt_cmp} en {csv_path}")
    return float(df.iloc[-1][value_column])

def _bird_air_mass(zenith_deg):
    # Calcula la masa de aire relativa corregida por la altitud.
    if zenith_deg >= 90:
        return None
    cos_z = math.cos(math.radians(zenith_deg))
    m_rel = 1 / (cos_z + 0.15 * (93.885 - zenith_deg) ** (-1.253))
    pressure_ratio = math.exp(-gd.ALTITUDE / 8434.5)
    return m_rel * pressure_ratio

def clear_sky_ghi_bird(dt):
    # Calcula la GHI de cielo despejado mediante la versión reducida del modelo de Bird.
    zenith_deg = get_solar_zenith_angle(dt)
    if zenith_deg >= 90:
        return 0
    cos_z = math.cos(math.radians(zenith_deg))
    m_r = _bird_air_mass(zenith_deg)
    l_o = _get_previous_value("datos_ozono_columna_total.csv", dt, "l_O_cm_atm")
    w = _get_previous_value("datos_agua_precipitable.csv", dt, "PW_cm")
    I_o = 1367
    day_of_year = dt.timetuple().tm_yday
    K_d = 1 + 0.033 * math.cos(2 * math.pi * day_of_year / 365)
    T_R = math.exp(-0.0903 * m_r**0.84 * (1 + m_r - m_r**1.01))
    T_O = (
        1
        - 0.1611 * l_o * m_r * (1 + 139.48 * l_o * m_r) ** (-0.3035)
        - 0.002715 * l_o * m_r / (1 + 0.044 * l_o * m_r + 0.0003 * l_o**2 * m_r**2)
    )
    T_W = 1 - 2.4959 * w * m_r / ((1 + 79.034 * w * m_r) ** 0.6828 + 6.385 * w * m_r)
    T_G = math.exp(-0.0127 * m_r**0.26)
    T_A = 1
    T_Aa = 1
    DNI = 0.9751 * K_d * I_o * T_R * T_A * T_O * T_W * T_G
    B_h = DNI * cos_z
    D_hR = (0.79 * K_d * I_o * cos_z * T_O * T_W * T_G * 0.5 * (1 - T_R) * T_Aa / (1 - m_r + m_r**1.02))
    GHI = B_h + D_hR
    return GHI
def split_random_indices(eligible_mask, n_train, n_validation, rng,):
    # Separa aleatoriamente los índices de entrenamiento y validación.
    eligible_indices = np.flatnonzero(eligible_mask)
    requested_total = n_train + n_validation
    n_total = min(requested_total, eligible_indices.size)
    if n_total == 0:
        empty = np.empty(0, dtype=np.int64)
        return empty, empty
    if n_total == requested_total:
        n_train_real = n_train
    else:
        n_train_real = int(round(n_total * n_train / requested_total))
        if n_total >= 2:
            n_train_real = min(max(n_train_real, 1), n_total - 1)
        else:
            n_train_real = 1
    selected = rng.choice(eligible_indices, size=n_total, replace=False, shuffle=True,)
    return selected[:n_train_real], selected[n_train_real:]


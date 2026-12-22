import math

# =============================================================================
# LOCALIZACIÓN
# =============================================================================
LATITUDE = 40.405389  # deg
LONGITUDE = -3.702806  # deg
ALTITUDE = 657  # m

# =============================================================================
# CÁMARA DE CIELO
# =============================================================================
# Modelo equidistante:
#   r(theta) = FOCAL_DISTANCE * theta_rad
#
# Convención azimutal:
#   x - CENTER_X = r(theta) * cos(azimuth + AZIMUTH_OFFSET_DEG)
#   y - CENTER_Y = r(theta) * sin(azimuth + AZIMUTH_OFFSET_DEG)
#
# AZIMUTH_OFFSET_DEG corrige la orientación de los ejes de imagen respecto
# al sistema de referencia azimutal.
# Tras aplicar el desfase, las componentes cartesianas se obtienen a partir
# del radio r(theta) y del ángulo azimutal corregido.
# Esta convención se utiliza tanto en la transformación directa como en la
# transformación inversa entre ángulos y coordenadas de imagen.
FOCAL_DISTANCE = 381.1276596149939  # px
CENTER_X = 540  # px
CENTER_Y = 540  # px
AZIMUTH_OFFSET_DEG = 40.9936813  # deg
# Máximo ángulo zenital admisible. A partir de este límite se considera que
# la región puede estar obstruida por edificios.
MAX_THETA = 525 / FOCAL_DISTANCE * 360 / (2 * math.pi)  # deg

# =============================================================================
# SEGMENTACIÓN NUBE/CIELO
# =============================================================================
# Predictor:
#   normalized_RB = (R - B) / (R + B)
#
# Criterio:
#   normalized_RB <= threshold  -> cielo
#   normalized_RB >  threshold  -> nube
CIRRUS_CIRROSTRATUS_NORMALIZED_RB_THRESHOLD = -0.1338251389108031
CUMULUS_NORMALIZED_RB_THRESHOLD = -0.047349384274704795
STRATOCUMULUS_NORMALIZED_RB_THRESHOLD = -0.1486978035448761
STRATUS_ALTOSTRATUS_NORMALIZED_RB_THRESHOLD = -0.4236157245461358
# Exclusión de la región solar saturada.
MAX_R = 230
MIN_SPA = 30  # deg
# Paso espacial empleado al generar la máscara nube/cielo. Se clasifica un
# píxel de cada N en ambos ejes y el resto adopta la clase del vecino
# muestreado más próximo. N = 1 evalúa todos los píxeles.
CLOUD_MASK_PIXEL_STEP_PX = 10

# =============================================================================
# CLASIFICACIÓN DEL TIPO DE NUBE
# =============================================================================
# Número de vecinos del clasificador k-NN.
K = 3
# Normalización mediante la desviación típica de cada predictor.
NORMALIZE_MEAN_R = 13.057630
NORMALIZE_MEAN_B = 12.469144
NORMALIZE_MEAN_R_MINUS_G = 1.512694
NORMALIZE_MEAN_R_MINUS_B = 6.199133
NORMALIZE_MEAN_G_MINUS_B = 5.345545
NORMALIZE_GLCM_ENERGY_B = 0.006848
NORMALIZE_GLCM_CONTRAST_B = 1.951503
NORMALIZE_GLCM_HOMOGENITY_B = 0.062183
# Pesos óptimos obtenidos por LOOCV.
WEIGHT_MEAN_R = 0.0732167292293
WEIGHT_MEAN_B = 0.023520661419
WEIGHT_MEAN_R_MINUS_G = 0.00525721814655
WEIGHT_MEAN_R_MINUS_B = 0.0678885085762
WEIGHT_MEAN_G_MINUS_B = 0.0636005735618
WEIGHT_GLCM_ENERGY_B = 0.0994456814446
WEIGHT_GLCM_CONTRAST_B = 0.393902345205
WEIGHT_GLCM_HOMOGENITY_B = 0.273168282418
# Predictores empleados por el k-NN.
CLOUD_TYPE_FEATURES = (
    "mean_r",
    "mean_b",
    "mean_r_minus_g",
    "mean_r_minus_b",
    "mean_g_minus_b",
    "glcm_energy_b",
    "glcm_contrast_b",
    "glcm_homogeneity_b"
)
# Correspondencia entre predictores y constantes de normalización.
CLOUD_TYPE_NORMALIZATION_CONSTANTS = {
    "mean_r": "NORMALIZE_MEAN_R",
    "mean_b": "NORMALIZE_MEAN_B",
    "mean_r_minus_g": "NORMALIZE_MEAN_R_MINUS_G",
    "mean_r_minus_b": "NORMALIZE_MEAN_R_MINUS_B",
    "mean_g_minus_b": "NORMALIZE_MEAN_G_MINUS_B",
    "glcm_energy_b": "NORMALIZE_GLCM_ENERGY_B",
    "glcm_contrast_b": "NORMALIZE_GLCM_CONTRAST_B",
    "glcm_homogeneity_b": "NORMALIZE_GLCM_HOMOGENITY_B",
}
# Correspondencia entre predictores y pesos del k-NN.
CLOUD_TYPE_WEIGHT_CONSTANTS = {
    "mean_r": "WEIGHT_MEAN_R",
    "mean_b": "WEIGHT_MEAN_B",
    "mean_r_minus_g": "WEIGHT_MEAN_R_MINUS_G",
    "mean_r_minus_b": "WEIGHT_MEAN_R_MINUS_B",
    "mean_g_minus_b": "WEIGHT_MEAN_G_MINUS_B",
    "glcm_energy_b": "WEIGHT_GLCM_ENERGY_B",
    "glcm_contrast_b": "WEIGHT_GLCM_CONTRAST_B",
    "glcm_homogeneity_b": "WEIGHT_GLCM_HOMOGENITY_B",
}
# Parámetros de extracción de características GLCM y muestreo.
CLOUD_TYPE_GLCM_LEVELS = 100
CLOUD_TYPE_GLCM_ANGLES_DEG = (0, 45, 90, 135)
CLOUD_TYPE_GLCM_DISTANCE_PIXELS = 1
CLOUD_TYPE_PIXEL_SAMPLE_SIZE = 100000
CLOUD_TYPE_RANDOM_SEED = 123

# =============================================================================
# RECTIFICACIÓN DE LA IMAGEN
# =============================================================================
# Rectificación gnomónica:
#   r_px = SKY_RECTIFICATION_K * tan(theta)
SKY_RECTIFICATION_K = 65
SKY_RECTIFICATION_MAX_THETA_DEG = MAX_THETA
SKY_RECTIFICATION_MAX_SIDE_PX = 1001
# Número de píxeles vecinos asociado a la parametrización de rectificación.
SKY_RECTIFICATION_N_NEAREST_PIXELS = 4
SKY_RECTIFICATION_BACKGROUND_VALUE = (0, 0, 0)
SKY_BINARY_RECTIFICATION_BACKGROUND_VALUE = 0

# =============================================================================
# ESTIMACIÓN DEL MOVIMIENTO DE NUBES
# =============================================================================
# Región angular válida para la estimación del movimiento.
CLOUD_MOTION_SPA_MAX_DEG = 180
# La selección Shi-Tomasi se restringe a los píxeles clasificados como nube
# en la primera máscara binaria rectificada.
CLOUD_MOTION_FEATURE_POINT_MAX_CORNERS = 1500
CLOUD_MOTION_FEATURE_POINT_QUALITY_LEVEL = 0.003
CLOUD_MOTION_FEATURE_POINT_MIN_DISTANCE_PX = 6
CLOUD_MOTION_FEATURE_POINT_BLOCK_SIZE = 5
# Parámetros de Lucas-Kanade piramidal.
CLOUD_MOTION_LK_WINDOW_SIZE = (41, 41)
CLOUD_MOTION_LK_MAX_LEVEL = 4
CLOUD_MOTION_LK_MAX_ITERATIONS = 40
CLOUD_MOTION_LK_EPSILON = 0.005
CLOUD_MOTION_LK_MIN_EIG_THRESHOLD = 3e-4
CLOUD_MOTION_FORWARD_BACKWARD_MAX_ERROR_PX = 0.75
CLOUD_MOTION_ROBUST_MAD_MULTIPLIER = 4
CLOUD_MOTION_MINIMUM_LK_VECTORS = 20
CLOUD_MOTION_LK_FEATURE_SCALING_PERCENTILES = (1, 99)
# Los vectores LK aceptados se agrupan en sectores angulares de esta anchura.
# Se selecciona el sector con más vectores; su dirección representativa es la
# media angular y su módulo representativo es la media de los módulos.
CLOUD_MOTION_REPRESENTATIVE_SECTOR_WIDTH_DEG = 30

# =============================================================================
# DETECCIÓN DE IMÁGENES EN ESCALA DE GRISES
# =============================================================================
GRAYSCALE_TEST_SAMPLE_SIZE = 1000
GRAYSCALE_TEST_GRID_STEP_PX = 15
GRAYSCALE_TEST_RANDOM_SEED = 123
REJECT_GRAYSCALE_IMAGES_FOR_CLOUD_MOTION = True

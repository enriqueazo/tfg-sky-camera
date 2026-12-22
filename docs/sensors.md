# Sensores de irradiancia

## Información general

- **Ubicación de la instalación:** Escuela Técnica Superior de Ingeniería y Diseño Industrial, ETSIDI.
- **Fuente de la distribución y los tipos de instrumentos:** plano `ETSIDI_Piranometros_v3.pdf`.
- **Fuente de las coordenadas, unidades y frecuencia:** TFG de Víctor Blázquez Otero, tabla 8.1 y apartados 8.2.5 y 8.3.1.
- **Fuente de la comprobación temporal:** archivo `rad_20250403.csv`.
- **Frecuencia de registro de los piranómetros:** 5 segundos.
- **Zona horaria indicada para los registros reales:** hora local de Madrid, UTC+1 en horario estándar y UTC+2 en horario de verano.
- **Magnitud general de los piranómetros:** irradiancia global incidente.
- **Unidad:** W/m².
> [!note] Clases de los piranómetros
> Las clases **A, B y C**, definidas por la norma **ISO 9060**, indican las prestaciones metrológicas de los piranómetros. Se ordenan de mayor a menor exigencia: **A → B → C**.
>
> La clasificación considera varias características, como el tiempo de respuesta, la desviación de cero, la respuesta según el ángulo de incidencia de la radiación y la estabilidad frente al tiempo y la temperatura. No representa un único porcentaje de error para todas las medidas.
>
> Según el plano de la ETSIDI, **P0 es de clase A** y **P1–P9 son de clase C**. Por tanto, P0 cumple requisitos más estrictos, aunque la incertidumbre real también depende de su calibración, instalación, estado y sistema de adquisición.

> [!important] Coordenadas
> Las coordenadas se presentan como «globales» en el TFG de Víctor y están expresadas en metros. Está pendiente confirmar el sistema de referencia completo —por ejemplo, datum y EPSG— antes de utilizarlas fuera del entorno original.

## P0

- **Tipo:** piranómetro de plano horizontal, clase A.
- **Ubicación:** edificio B, según el plano de la ETSIDI.
- **Código indicado en el plano:** 21200209.
- **ID en Civil 3D:** 184.
- **Columna en el CSV de ejemplo:** `P0`.
- **Magnitud medida:** irradiancia global incidente en plano horizontal.
- **Unidad indicada:** W/m².
- **Frecuencia de registro:** 5 segundos.
- **Zona horaria indicada:** hora local de Madrid.
- **Coordenadas globales X, Y, Z:** `440.595,83; 4.472.894,02; 736,846 m`.
- **Sistema de referencia de coordenadas:** pendiente de confirmar.
- **Modelo y fabricante:** 	Kipp & Zonen - 	SMP3A.

## P1

- **Tipo:** piranómetro de plano horizontal, clase C.
- **Ubicación:** edificio A, según el plano de la ETSIDI.
- **Código indicado en el plano:** 211539.
- **ID en Civil 3D:** 113.
- **Columna en el CSV de ejemplo:** `P1`.
- **Magnitud medida:** irradiancia global incidente en plano horizontal.
- **Unidad indicada:** W/m².
- **Frecuencia de registro:** 5 segundos.
- **Zona horaria indicada:** hora local de Madrid.
- **Coordenadas globales X, Y, Z:** `440.547,12; 4.472.980,25; 737,682 m`.
- **Sistema de referencia de coordenadas:** pendiente de confirmar.
- **Modelo y fabricante:** 	Kipp & Zonen - SMP21A.

## P2

- **Tipo:** piranómetro de plano horizontal, clase C.
- **Ubicación:** edificio A, según el plano de la ETSIDI.
- **Código indicado en el plano:** 211534.
- **ID en Civil 3D:** 116.
- **Columna en el CSV de ejemplo:** `P2`.
- **Magnitud medida:** irradiancia global incidente en plano horizontal.
- **Unidad indicada:** W/m².
- **Frecuencia de registro:** 5 segundos.
- **Zona horaria indicada:** hora local de Madrid.
- **Coordenadas globales X, Y, Z:** `440.608,76; 4.472.995,10; 734,218 m`.
- **Sistema de referencia de coordenadas:** pendiente de confirmar.
- **Modelo y fabricante:** Kipp & Zonen - SMP21A.

## P3

- **Tipo:** piranómetro de plano horizontal, clase C.
- **Ubicación:** zona de la terraza 1, según el plano de la ETSIDI.
- **Código indicado en el plano:** 211537.
- **ID en Civil 3D:** 112.
- **Columna en el CSV de ejemplo:** `P3`.
- **Magnitud medida:** irradiancia global incidente en plano horizontal.
- **Unidad indicada:** W/m².
- **Frecuencia de registro:** 5 segundos.
- **Zona horaria indicada:** hora local de Madrid.
- **Coordenadas globales X, Y, Z:** `440.555,37; 4.472.957,81; 737,545 m`.
- **Sistema de referencia de coordenadas:** pendiente de confirmar.
- **Modelo y fabricante:** Kipp & Zonen - SMP21A.

## P4

- **Tipo:** piranómetro de plano horizontal, clase C.
- **Ubicación:** zona de la terraza 1, según el plano de la ETSIDI.
- **Código indicado en el plano:** 211530.
- **ID en Civil 3D:** 114.
- **Columna en el CSV de ejemplo:** `P4`.
- **Magnitud medida:** irradiancia global incidente en plano horizontal.
- **Unidad indicada:** W/m².
- **Frecuencia de registro:** 5 segundos.
- **Zona horaria indicada:** hora local de Madrid.
- **Coordenadas globales X, Y, Z:** `440.595,68; 4.472.970,90; 734,673 m`.
- **Sistema de referencia de coordenadas:** pendiente de confirmar.
- **Modelo y fabricante:** Kipp & Zonen - SMP21A.


## P5

- **Tipo:** piranómetro de plano horizontal, clase C.
- **Ubicación:** zona de la terraza 2, según el plano de la ETSIDI.
- **Código indicado en el plano:** 211536.
- **ID en Civil 3D:** 111.
- **Columna en el CSV de ejemplo:** `P5`.
- **Magnitud medida:** irradiancia global incidente en plano horizontal.
- **Unidad indicada:** W/m².
- **Frecuencia de registro:** 5 segundos.
- **Zona horaria indicada:** hora local de Madrid.
- **Coordenadas globales X, Y, Z:** `440.565,49; 4.472.939,56; 734,197 m`.
- **Sistema de referencia de coordenadas:** pendiente de confirmar.
- **Modelo y fabricante:** Kipp & Zonen - SMP21A.

## P6

- **Tipo:** piranómetro de plano horizontal, clase C.
- **Ubicación:** zona de la terraza 2, según el plano de la ETSIDI.
- **Código indicado en el plano:** 211531.
- **ID en Civil 3D:** 110.
- **Columna en el CSV de ejemplo:** `P6`.
- **Magnitud medida:** irradiancia global incidente en plano horizontal.
- **Unidad indicada:** W/m².
- **Frecuencia de registro:** 5 segundos.
- **Zona horaria indicada:** hora local de Madrid.
- **Coordenadas globales X, Y, Z:** `440.601,93; 4.472.953,18; 734,190 m`.
- **Sistema de referencia de coordenadas:** pendiente de confirmar.
- **Modelo y fabricante:** Kipp & Zonen - SMP21A.

## P7

- **Tipo:** piranómetro de plano horizontal, clase C.
- **Ubicación:** zona de la terraza 3, según el plano de la ETSIDI.
- **Código indicado en el plano:** 211535.
- **ID en Civil 3D:** 108.
- **Columna en el CSV de ejemplo:** `P7`.
- **Magnitud medida:** irradiancia global incidente en plano horizontal.
- **Unidad indicada:** W/m².
- **Frecuencia de registro:** 5 segundos.
- **Zona horaria indicada:** hora local de Madrid.
- **Coordenadas globales X, Y, Z:** `440.571,40; 4.472.921,81; 734,164 m`.
- **Sistema de referencia de coordenadas:** pendiente de confirmar.
- **Modelo y fabricante:** Kipp & Zonen - SMP21A.

## P8

- **Tipo:** piranómetro de plano horizontal, clase C.
- **Ubicación:** zona de la terraza 3, según el plano de la ETSIDI.
- **Código indicado en el plano:** 211532.
- **ID en Civil 3D:** 109.
- **Columna en el CSV de ejemplo:** `P8`.
- **Magnitud medida:** irradiancia global incidente en plano horizontal.
- **Unidad indicada:** W/m².
- **Frecuencia de registro:** 5 segundos.
- **Zona horaria indicada:** hora local de Madrid.
- **Coordenadas globales X, Y, Z:** `440.607,59; 4.472.935,12; 734,717 m`.
- **Sistema de referencia de coordenadas:** pendiente de confirmar.
- **Modelo y fabricante:** Kipp & Zonen - SMP21A.

## P9

- **Tipo:** piranómetro de plano horizontal, clase C.
- **Ubicación:** edificio B, según el plano de la ETSIDI.
- **Código indicado en el plano:** 211538.
- **ID en Civil 3D:** no indicado en la tabla 8.1 del TFG de Víctor.
- **Columna en el CSV de ejemplo:** `P9`.
- **Magnitud medida:** irradiancia global incidente en plano horizontal.
- **Unidad indicada:** W/m².
- **Frecuencia de registro:** 5 segundos.
- **Zona horaria indicada:** hora local de Madrid.
- **Coordenadas globales:** pendientes de confirmar.
- **Sistema de referencia de coordenadas:** pendiente de confirmar.
- **Modelo y fabricante:** Kipp & Zonen - SMP21A.

## Pinc

- **Tipo:** piranómetro de plano inclinado.
- **Ubicación:** zona de la terraza 1, según el plano de la ETSIDI.
- **Código indicado en el plano:** 211533.
- **ID en Civil 3D:** 115.
- **Columna en el CSV de ejemplo:** `Pinc`.
- **Magnitud medida:** irradiancia global incidente en el plano inclinado.
- **Unidad indicada:** W/m².
- **Frecuencia de registro:** 5 segundos.
- **Zona horaria indicada:** hora local de Madrid.
- **Ángulo de inclinación:** aproximadamente 30° respecto al plano horizontal.
- **Orientación o azimut:** pendiente de confirmar.
- **Coordenadas globales X, Y, Z:** `440.586,60; 4.472.966,02; 734,611 m`.
- **Sistema de referencia de coordenadas:** pendiente de confirmar.
- **Modelo y fabricante:** pendiente de confirmar.
- **Clase del instrumento:** pendiente de confirmar.
- **Correspondencia:** `INCLINADO`; se relaciona con `Pinc` a partir de la identificación en la memoria y el plano.
- **Observaciones:** confirmar la inclinación y el azimut reales de instalación, así como su correspondencia con la configuración del sensor virtual.

## PH

- **Tipo:** pirheliómetro con seguidor solar.
- **Ubicación:** edificio B, según el plano de la ETSIDI.
- **Código indicado en el plano:** 1215262.
- **ID en Civil 3D:** no indicado en la tabla 8.1 del TFG de Víctor.
- **Columna en el CSV de ejemplo:** `PH`.
- **Intervalo de registro observado:** habitualmente 5 segundos en `rad_20250403.csv`.
- **Magnitud y unidades de la columna del CSV:** pendientes de confirmar.
- **Zona horaria del CSV:** hora local Madrid.
- **Coordenadas globales:** pendientes de confirmar.
- **Modelo y fabricante:** pendiente de confirmar.

> [!important]
> El plano identifica `PH` como un pirheliómetro con seguidor, no como un piranómetro horizontal.

## Otras columnas del CSV

El archivo `rad_20250403.csv` también contiene:

- **`ws`:** significado y unidades pendientes de confirmar.
- **`temp`:** significado y unidades pendientes de confirmar.

Estas columnas no se incluyen como piranómetros hasta confirmar qué representan y a qué instrumentos corresponden.

## Incidencias detectadas en el CSV de ejemplo

En `rad_20250403.csv` se ha observado:

- Un intervalo de **267 segundos** entre las marcas `10:10:55` y `10:15:22`.
- Después del salto, los registros continúan con un intervalo habitual de 5 segundos, pero quedan desplazados dos segundos respecto a la secuencia anterior.
- La columna `PH` presenta valores entre −1,7 y 10,5 en el archivo revisado. Su interpretación requiere confirmar la magnitud, las unidades y el estado del instrumento.

Estas observaciones corresponden únicamente al archivo analizado y deben revisarse antes de sincronizar sus medidas con las imágenes o la simulación.

## Cuestiones pendientes de confirmar

- Sistema de referencia completo de las coordenadas globales.
- Coordenadas de `P9` y `PH`.
- Ángulo y azimut reales de `Pinc`.
- Magnitud y unidades de la columna `PH`.
- Significado y unidades de `ws` y `temp`.
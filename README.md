<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-blue.svg" alt="Python">
  <img src="https://img.shields.io/badge/PyQt6-GUI-green.svg" alt="PyQt6">
  <img src="https://img.shields.io/badge/Platform-Linux-lightgrey.svg" alt="Linux">
  <img src="https://img.shields.io/badge/License-MIT-yellow.svg" alt="License">
  <img src="https://img.shields.io/badge/License-GPL--3.0-green.svg" alt="License">
</p>
<h1 align="center">EstoCaster</h1>
<p align="center"><b>Analizador Forense de Esteganografia</b></p>
<p align="center">Deteccion y extraccion de datos ocultos en imagenes, audio y texto</p>
---
## Que es EstoCaster?
EstoCaster es una herramienta forense de esteganografia que analiza archivos para detectar y extraer informacion oculta. Diseñada para analistas de seguridad, equipos CSIRT, investigadores forenses y participantes de CTFs.
Combina 15+ detectores propios con 7 herramientas externas del sistema en un unico flujo de trabajo automatizado con interfaz grafica.
---
## Capacidades
### Tecnicas de deteccion
| Tecnica | Descripcion | Formatos |
|---------|-------------|----------|
| **LSB** | Analisis de bits menos significativos en planos de color | PNG, BMP, TIFF |
| **DCT** | Dominio de frecuencia (JPEG) | JPEG |
| **FFT** | Transformada de Fourier | Imagenes |
| **Wavelet** | Analisis multiresolucion | Imagenes |
| **Chi-Square** | Test estadistico de uniformidad | Imagenes, Audio |
| **Entropia** | Medicion de aleatoriedad del contenido | Todos |
| **Planos de bits** | Visualizacion de los 24 planos RGB | PNG, BMP |
| **Eco oculto** | Deteccion de eco imperceptible en audio | WAV, MP3 |
| **Estadistico** | Correlacion espacial, gradientes, ruido | Imagenes |
| **Cero ancho** | Caracteres Unicode invisibles | Texto |
| **Homoglifos** | Caracteres visualmente identicos pero distintos | Texto |
| **Patrones** | URLs, emails, IPs, flags CTF, hex, base64 | Texto |
### Herramientas externas integradas
| Herramienta | Uso | Formatos soportados |
|-------------|-----|---------------------|
| **zsteg** | Analisis exhaustivo de LSB/bit-planes | PNG, BMP |
| **steghide** | Extraccion con passphrase | JPEG, BMP |
| **outguess** | Extraccion con clave | JPEG, PPM |
| **exiftool** | Metadatos EXIF profundos y anomalias | Todos |
| **binwalk** | Firma de archivos embebidos | Todos |
| **foremost** | File carving forense | Todos |
| **strings** | Extraccion de cadenas sospechosas | Todos |
### Flujo de trabajo forense (10 fases)
```
Fase 0: Preparacion        -> Cadena de custodia, hashes, integridad
Fase 1: Identificacion     -> file, exiftool, cabecera hex
Fase 2: Estructural        -> binwalk, foremost, strings
Fase 3: Esteganografia     -> zsteg, steghide, outguess
Fase 4: Estadistico        -> entropia, chi-square, correlacion
Fase 5: Planos de bits     -> 24 planos, entropia por plano, graficos
Fase 6: Fuerza bruta       -> Diccionario automatico + crack
Fase 7: Datos extraidos    -> Analisis del contenido recuperado
Fase 8: Informe            -> Reporte Markdown (simple + tecnico)
Fase 9: Preservacion       -> SHA-256 de cada archivo generado
```
### Interfaz grafica
- 7 pestañas: Archivos, Resultados, Herramientas, Datos Extraidos, Informe, Metadatos, JSON Crudo
- Ejecucion individual de cada herramienta por archivo
- Informes en 3 niveles: Simple (no tecnicos), Tecnico, Forense completo
- Idioma: Espanol (por defecto) / English
- Tema oscuro profesional
---
## Instalacion
### Requisitos previos
```bash
# Python 3.10+
sudo apt install python3 python3-pip python3-venv
# Herramientas externas (opcionales pero recomendadas)
sudo apt install steghide outguess libimage-exiftool-perl binwalk foremost
sudo gem install zsteg
```
### Instalar EstoCaster
```bash
git clone https://github.com/TU_USUARIO/EstoCaster.git
cd EstoCaster
# Crear entorno virtual
python3 -m venv venv
./venv/bin/pip install --upgrade pip
# Instalar dependencias
./venv/bin/pip install PyQt6 Pillow numpy scipy mutagen pydub bitarray soundfile
# Ejecutar
./run.sh
# o directamente:
./venv/bin/python3 main.py
```
---
## Uso
### Analisis rapido
1. Abrir EstoCaster
2. Pulsar **Archivo** o **Carpeta**
3. Pulsar **Analizar**
4. Revisar pestañas: Resultados, Datos Extraidos, Informe
### Herramientas individuales
1. Seleccionar un archivo en la lista
2. Ir a la pestaña **Herramientas**
3. Pulsar el boton de la herramienta deseada (azul = compatible, rojo = incompatible)
4. Ver resultados en la zona de texto inferior
### Generacion de informes
1. Seleccionar un archivo analizado
2. Ir a la pestaña **Informe**
3. Elegir nivel:
   - **Informe Simple**: conclusiones para no tecnicos
   - **Informe Tecnico**: detalle de cada detector
   - **Informe Forense**: cadena de custodia + conclusiones
### Exportar resultados
Menu > Archivo > Exportar (Ctrl+E) -> archivo JSON con todos los datos
---
## Estructura del proyecto
```
EstoCaster/
├── main.py                          # Punto de entrada
├── run.sh                           # Script de ejecucion
├── requirements.txt                 # Dependencias Python
├── src/
│   ├── core/
│   │   ├── analyzer.py              # Motor de analisis principal
│   │   ├── image_analyzer.py        # Analisis de imagenes
│   │   ├── audio_analyzer.py        # Analisis de audio
│   │   ├── text_analyzer.py         # Analisis de texto
│   │   ├── case_manager.py          # Gestion de casos forenses
│   │   ├── forensic_workflow.py     # Flujo de trabajo por fases
│   │   ├── report_generator.py      # Generacion de informes
│   │   └── brute_force.py           # Diccionario y fuerza bruta
│   ├── detectors/
│   │   ├── lsb_detector.py          # LSB (bits menos significativos)
│   │   ├── frequency_detector.py    # DCT, FFT, Wavelet
│   │   ├── echo_detector.py         # Eco oculto en audio
│   │   ├── chi_square_detector.py   # Chi-Square y entropia
│   │   ├── statistical_detector.py  # Analisis estadistico
│   │   ├── bitplane_analyzer.py     # Visualizacion de planos
│   │   ├── zsteg_detector.py        # Wrapper zsteg
│   │   ├── steghide_detector.py     # Wrapper steghide
│   │   ├── outguess_detector.py     # Wrapper outguess
│   │   ├── exiftool_detector.py     # Wrapper exiftool
│   │   ├── binwalk_detector.py      # Wrapper binwalk
│   │   ├── foremost_detector.py     # Wrapper foremost
│   │   ├── strings_extractor.py     # Wrapper strings
│   │   └── external_tools.py        # Registro de herramientas
│   ├── extractors/
│   │   └── message_extractor.py     # Extraccion de mensajes
│   ├── utils/
│   │   ├── file_utils.py            # Utilidades de archivos
│   │   ├── format_detector.py       # Deteccion por magic bytes
│   │   └── crypto_utils.py          # Decodificacion y entropia
│   └── ui/
│       └── main_window.py           # Interfaz PyQt6
```
---
## Formatos soportados
### Imagenes
PNG, JPEG, BMP, GIF, TIFF, WebP, ICO, PPM, PGM, PBM, HEIC, HEIF, AVIF, PSD, RAW (CR2, NEF, DNG, ARW), SVG, EPS
### Audio
WAV, MP3, OGG, FLAC, AAC, WMA, M4A, OPUS, AIFF, MIDI, AU, AMR, DCT
### Texto
TXT, LOG, XML, JSON, YAML, HTML, CSS, JS, Python, C/C++, Java, Rust, Go, SQL, Shell
### Video (deteccion basica)
MP4, AVI, MKV, MOV, WMV, FLV, WebM
---
## Ejemplo de salida
```
Archivo: secreto.png
Estado: SOSPECHOSO (confianza: 92%)
Entropia: 7.8231 / 8.0
Detectores que marcaron:
  - LSB Analysis: FLAGGED (95%)
  - zsteg: FLAGGED (88%) -> "b1,rgb,lsb,xy: flag{h1dd3n_1n_l5b}"
  - Chi-Square: FLAGGED (91%)
  - Bit Planes: FLAGGED (87%) -> LSB entropia=0.998
Datos extraidos:
  - zsteg [b1,rgb,lsb,xy]: "flag{h1dd3n_1n_l5b}"
  - LSB Channel 0 Bit 0: "/secret/path/hidden.txt"
```
---
## Dependencias
| Paquete | Version | Uso |
|---------|---------|-----|
| PyQt6 | >=6.6.0 | Interfaz grafica |
| Pillow | >=10.0.0 | Procesamiento de imagenes |
| numpy | >=1.24.0 | Operaciones numericas |
| scipy | >=1.11.0 | Analisis de frecuencia |
| mutagen | >=1.45.0 | Metadatos de audio |
| pydub | >=0.25.1 | Manipulacion de audio |
| bitarray | >=2.8.0 | Operaciones a nivel de bit |
| soundfile | >=0.12.1 | Lectura de archivos de audio |
---
## Licencia
MIT
[GPL-3.0](LICENSE)
Este programa es software libre: puedes redistribuirlo y/o modificarlo bajo los terminos de la Licencia Publica General de GNU version 3, publicada por la Free Software Foundation.
---
<p align="center">
  <i>EstoCaster — Encuentra lo que esta oculto si es que hay algo oculto.</i>
</p>

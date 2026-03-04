# didactic-fishstick

Automatización de generación de videos con Python + FFmpeg.

## ¿Qué incluye?

- Script CLI para crear un video MP4 desde un guion JSON.
- Escenas con fondo de color y texto centrado.
- Concatenación automática de clips.
- Mezcla opcional de narración (`voiceover`) y música (`music`).

## Requisitos

- Python 3.10+
- FFmpeg disponible en PATH

## Uso rápido

```bash
python3 scripts/automatizacion_videos.py \
  --config examples/guion_ejemplo.json \
  --output salida/video_demo.mp4
```

> Crea la carpeta de salida antes de ejecutar si no existe:

```bash
mkdir -p salida
```

## Formato del archivo JSON

```json
{
  "title": "Mi video",
  "resolution": "1280x720",
  "fps": 30,
  "voiceover": "./assets/narracion.mp3",
  "music": "./assets/musica.mp3",
  "scenes": [
    { "text": "Escena 1", "duration": 4, "background": "#1f2937" },
    { "text": "Escena 2", "duration": 5, "background": "#0f766e" }
  ]
}
```

## Notas

- Si no se incluye `voiceover` ni `music`, el video se genera sin pista de audio extra.
- `background` acepta colores compatibles con FFmpeg (por ejemplo `#RRGGBB`).

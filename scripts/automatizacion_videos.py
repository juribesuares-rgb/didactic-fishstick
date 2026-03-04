#!/usr/bin/env python3
"""Automatiza la creación de videos cortos con FFmpeg a partir de un guion JSON.

Formato esperado del JSON:
{
  "title": "Mi video",
  "resolution": "1280x720",
  "fps": 30,
  "voiceover": "./assets/narracion.mp3",   # opcional
  "music": "./assets/musica.mp3",           # opcional
  "scenes": [
    {"text": "Escena 1", "duration": 4, "background": "#1f2937"},
    {"text": "Escena 2", "duration": 5, "background": "#0f766e"}
  ]
}
"""

from __future__ import annotations

import argparse
import json
import shlex
import subprocess
import tempfile
from pathlib import Path
from typing import Any


class VideoAutomationError(RuntimeError):
    """Error controlado para fallos de automatización."""


def run(cmd: list[str]) -> None:
    """Ejecuta un comando y eleva error con información útil si falla."""
    process = subprocess.run(cmd, capture_output=True, text=True)
    if process.returncode != 0:
        raise VideoAutomationError(
            "Comando fallido:\n"
            f"{' '.join(shlex.quote(part) for part in cmd)}\n\n"
            f"STDOUT:\n{process.stdout}\n\nSTDERR:\n{process.stderr}"
        )


def check_ffmpeg() -> None:
    """Valida que ffmpeg esté disponible en el sistema."""
    run(["ffmpeg", "-version"])


def build_scene_clip(
    text: str,
    duration: float,
    background: str,
    resolution: str,
    fps: int,
    output_path: Path,
) -> None:
    """Genera un clip de color sólido con texto centrado."""
    safe_text = text.replace("'", "’")
    video_filter = (
        f"color=c={background}:s={resolution}:d={duration},"
        f"drawtext=text='{safe_text}':"
        "fontcolor=white:fontsize=54:"
        "x=(w-text_w)/2:y=(h-text_h)/2:"
        "line_spacing=8:"
        "box=1:boxcolor=black@0.35:boxborderw=20"
    )

    run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            video_filter,
            "-r",
            str(fps),
            "-pix_fmt",
            "yuv420p",
            str(output_path),
        ]
    )


def concat_clips(clips: list[Path], output_path: Path) -> None:
    """Concatena clips de video usando demuxer concat."""
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as file_list:
        for clip in clips:
            file_list.write(f"file '{clip.resolve()}'\n")
        concat_file = Path(file_list.name)

    run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_file),
            "-c",
            "copy",
            str(output_path),
        ]
    )


def mix_audio(video_input: Path, voiceover: Path | None, music: Path | None, output_path: Path) -> None:
    """Mezcla audio de narración y música (si existe) con el video."""
    if not voiceover and not music:
        output_path.write_bytes(video_input.read_bytes())
        return

    cmd = ["ffmpeg", "-y", "-i", str(video_input)]
    maps = ["-map", "0:v:0"]

    inputs = []
    if voiceover:
        cmd += ["-i", str(voiceover)]
        inputs.append("1:a")
    if music:
        cmd += ["-i", str(music)]
        music_index = 2 if voiceover else 1
        inputs.append(f"{music_index}:a")

    if len(inputs) == 1:
        filter_complex = f"[{inputs[0]}]volume=1.0[aout]"
    else:
        filter_complex = (
            f"[{inputs[0]}]volume=1.0[v1];"
            f"[{inputs[1]}]volume=0.25[v2];"
            "[v1][v2]amix=inputs=2:duration=longest:dropout_transition=2[aout]"
        )

    cmd += [
        "-filter_complex",
        filter_complex,
        *maps,
        "-map",
        "[aout]",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-shortest",
        str(output_path),
    ]
    run(cmd)


def load_config(config_path: Path) -> dict[str, Any]:
    data = json.loads(config_path.read_text(encoding="utf-8"))
    if "scenes" not in data or not data["scenes"]:
        raise VideoAutomationError("El archivo JSON debe incluir al menos una escena en 'scenes'.")
    return data


def create_video(config_path: Path, output_path: Path) -> None:
    check_ffmpeg()
    config = load_config(config_path)

    resolution = config.get("resolution", "1280x720")
    fps = int(config.get("fps", 30))

    with tempfile.TemporaryDirectory() as tmpdir:
        temp_dir = Path(tmpdir)
        clips: list[Path] = []

        for index, scene in enumerate(config["scenes"], start=1):
            clip_path = temp_dir / f"scene_{index:03d}.mp4"
            build_scene_clip(
                text=scene.get("text", f"Escena {index}"),
                duration=float(scene.get("duration", 4)),
                background=scene.get("background", "#111827"),
                resolution=resolution,
                fps=fps,
                output_path=clip_path,
            )
            clips.append(clip_path)

        joined_video = temp_dir / "joined.mp4"
        concat_clips(clips, joined_video)

        final_video = output_path.with_suffix(".tmp.mp4")
        voiceover = Path(config["voiceover"]).expanduser() if config.get("voiceover") else None
        music = Path(config["music"]).expanduser() if config.get("music") else None

        mix_audio(joined_video, voiceover, music, final_video)
        final_video.replace(output_path)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Automatización de generación de videos con FFmpeg")
    parser.add_argument("--config", required=True, type=Path, help="Ruta del archivo JSON")
    parser.add_argument("--output", required=True, type=Path, help="Ruta del video de salida (.mp4)")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    create_video(args.config, args.output)
    print(f"Video generado: {args.output}")


if __name__ == "__main__":
    main()

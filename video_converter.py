import shutil
import subprocess
from pathlib import Path
from typing import Callable, Optional, Union

from converter import available_output_path


SUPPORTED_VIDEO_FORMATS = {
    "MP4": ".mp4",
    "MKV": ".mkv",
    "MOV": ".mov",
    "WEBM": ".webm",
    "AVI": ".avi",
}

SUPPORTED_AUDIO_FORMATS = {
    "MP3": (".mp3", ["-c:a", "libmp3lame", "-q:a", "2"]),
    "M4A": (".m4a", ["-c:a", "aac", "-b:a", "192k"]),
    "WAV": (".wav", ["-c:a", "pcm_s16le"]),
    "FLAC": (".flac", ["-c:a", "flac"]),
    "OGG": (".ogg", ["-c:a", "libvorbis", "-q:a", "5"]),
    "OPUS": (".opus", ["-c:a", "libopus", "-b:a", "128k"]),
}

SUPPORTED_VIDEO_INPUT_EXTENSIONS = {
    ".3gp",
    ".avi",
    ".flv",
    ".m2ts",
    ".m4v",
    ".mkv",
    ".mov",
    ".mp4",
    ".mpeg",
    ".mpg",
    ".mts",
    ".ogv",
    ".ts",
    ".webm",
    ".wmv",
}


class VideoConversionError(RuntimeError):
    pass


def find_ffmpeg() -> str:
    executable = shutil.which("ffmpeg")
    if executable is None:
        raise FileNotFoundError(
            "FFmpeg não foi encontrado. Instale o FFmpeg e adicione ffmpeg.exe ao PATH do Windows."
        )
    return executable


def convert_video(
    source_path: Union[str, Path],
    output_dir: Union[str, Path],
    target_format: str,
    ffmpeg_executable: Optional[str] = None,
    progress_callback: Optional[Callable[[float], None]] = None,
) -> Path:
    """Transcode one video with FFmpeg and return the created output path."""
    source = Path(source_path)
    destination_dir = Path(output_dir)
    target = target_format.upper().lstrip(".")
    if target not in SUPPORTED_VIDEO_FORMATS:
        raise ValueError(f"Formato de vídeo não suportado: {target_format}")
    if not source.is_file():
        raise FileNotFoundError(f"Arquivo não encontrado: {source}")
    if source.suffix.lower() not in SUPPORTED_VIDEO_INPUT_EXTENSIONS:
        raise ValueError(f"Formato de entrada não suportado: {source.suffix}")

    executable = ffmpeg_executable or find_ffmpeg()
    destination_dir.mkdir(parents=True, exist_ok=True)
    destination = available_output_path(source, destination_dir, SUPPORTED_VIDEO_FORMATS[target])
    command = [
        executable,
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(source),
        "-map",
        "0:v:0",
        "-map",
        "0:a?",
        "-map_metadata",
        "0",
        "-progress",
        "pipe:1",
        "-nostats",
    ]

    if target == "WEBM":
        command.extend(["-c:v", "libvpx-vp9", "-crf", "32", "-b:v", "0", "-c:a", "libopus"])
    elif target == "AVI":
        command.extend(["-c:v", "mpeg4", "-q:v", "5", "-c:a", "libmp3lame", "-b:a", "192k"])
    else:
        command.extend(["-c:v", "libx264", "-preset", "medium", "-crf", "23", "-c:a", "aac", "-b:a", "192k"])

    command.extend(["-sn", "-dn", str(destination)])
    return _run_conversion(source, destination, command, executable, progress_callback)


def extract_audio_from_video(
    source_path: Union[str, Path],
    output_dir: Union[str, Path],
    target_format: str,
    ffmpeg_executable: Optional[str] = None,
    progress_callback: Optional[Callable[[float], None]] = None,
) -> Path:
    """Extract the first audio stream from one video into the selected audio format."""
    source = Path(source_path)
    destination_dir = Path(output_dir)
    target = target_format.upper().lstrip(".")
    if target not in SUPPORTED_AUDIO_FORMATS:
        raise ValueError(f"Formato de áudio não suportado: {target_format}")
    if not source.is_file():
        raise FileNotFoundError(f"Arquivo não encontrado: {source}")
    if source.suffix.lower() not in SUPPORTED_VIDEO_INPUT_EXTENSIONS:
        raise ValueError(f"Formato de vídeo de entrada não suportado: {source.suffix}")

    executable = ffmpeg_executable or find_ffmpeg()
    destination_dir.mkdir(parents=True, exist_ok=True)
    extension, codec_options = SUPPORTED_AUDIO_FORMATS[target]
    destination = available_output_path(source, destination_dir, extension)
    command = [
        executable,
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(source),
        "-map",
        "0:a:0",
        "-vn",
        "-sn",
        "-dn",
        "-map_metadata",
        "0",
        "-progress",
        "pipe:1",
        "-nostats",
    ]
    command.extend(codec_options)
    command.append(str(destination))
    return _run_conversion(source, destination, command, executable, progress_callback)


def _run_conversion(
    source: Path,
    destination: Path,
    command: list,
    executable: str,
    progress_callback: Optional[Callable[[float], None]],
) -> Path:
    duration = _probe_duration(source, executable)
    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    diagnostics = []
    if process.stdout is not None:
        for line in process.stdout:
            line = line.strip()
            if line.startswith("out_time_us=") and duration and progress_callback:
                try:
                    seconds = int(line.partition("=")[2]) / 1_000_000
                    progress_callback(max(0.0, min(seconds / duration, 1.0)))
                except ValueError:
                    continue
            elif line and "=" not in line:
                diagnostics.append(line)
                diagnostics = diagnostics[-20:]
    return_code = process.wait()
    if return_code:
        if destination.exists():
            destination.unlink()
        output = "\n".join(diagnostics).lower()
        if "matches no streams" in output or "does not contain any stream" in output:
            raise VideoConversionError(f"O vídeo {source.name} não contém uma faixa de áudio.")
        message = diagnostics[-1] if diagnostics else "O FFmpeg encerrou com erro."
        raise VideoConversionError(f"Falha ao converter {source.name}: {message}")
    if not destination.is_file():
        raise VideoConversionError(f"O FFmpeg terminou sem criar o arquivo {destination.name}.")
    if progress_callback:
        progress_callback(1.0)

    return destination


def _probe_duration(source: Path, ffmpeg_executable: str) -> Optional[float]:
    ffprobe = Path(ffmpeg_executable).with_name("ffprobe.exe" if ffmpeg_executable.lower().endswith(".exe") else "ffprobe")
    if not ffprobe.is_file():
        ffprobe_path = shutil.which("ffprobe")
        if ffprobe_path is None:
            return None
        ffprobe = Path(ffprobe_path)
    try:
        result = subprocess.run(
            [
                str(ffprobe),
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(source),
            ],
            capture_output=True,
            text=True,
            check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except OSError:
        return None
    try:
        duration = float(result.stdout.strip())
    except ValueError:
        return None
    return duration if duration > 0 else None

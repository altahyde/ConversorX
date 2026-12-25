from pathlib import Path
from typing import Union

from PIL import Image, ImageOps


SUPPORTED_FORMATS = {
    "PNG": ".png",
    "JPG": ".jpg",
    "WEBP": ".webp",
    "BMP": ".bmp",
    "TIFF": ".tiff",
}

SUPPORTED_INPUT_EXTENSIONS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".bmp",
    ".tif",
    ".tiff",
}


def _available_output_path(source: Path, output_dir: Path, extension: str) -> Path:
    candidate = output_dir / f"{source.stem}_convertido{extension}"
    suffix = 2
    while candidate.exists():
        candidate = output_dir / f"{source.stem}_convertido_{suffix}{extension}"
        suffix += 1
    return candidate


def convert_image(
    source_path: Union[str, Path],
    output_dir: Union[str, Path],
    target_format: str,
    quality: int = 90,
) -> Path:
    """Convert one image and return the path to the newly created file."""
    source = Path(source_path)
    destination_dir = Path(output_dir)
    target = target_format.upper()
    if target not in SUPPORTED_FORMATS:
        raise ValueError(f"Formato de destino não suportado: {target_format}")
    if not source.is_file():
        raise FileNotFoundError(f"Arquivo não encontrado: {source}")

    destination_dir.mkdir(parents=True, exist_ok=True)
    destination = _available_output_path(source, destination_dir, SUPPORTED_FORMATS[target])

    with Image.open(source) as image:
        image = ImageOps.exif_transpose(image)
        has_transparency = "A" in image.getbands() or "transparency" in image.info
        if target == "JPG" or (target == "BMP" and has_transparency):
            if has_transparency:
                rgba = image.convert("RGBA")
                background = Image.new("RGB", rgba.size, "white")
                background.paste(rgba, mask=rgba.getchannel("A"))
                image = background
            else:
                image = image.convert("RGB")
        elif image.mode not in ("RGB", "RGBA", "L", "LA", "P", "1"):
            image = image.convert("RGB")

        save_options = {}
        if target in ("JPG", "WEBP"):
            save_options["quality"] = max(1, min(100, quality))
        image.save(destination, format="JPEG" if target == "JPG" else target, **save_options)

    return destination

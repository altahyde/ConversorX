import tempfile
import unittest
from pathlib import Path

from PIL import Image

from converter import convert_image


class ConvertImageTests(unittest.TestCase):
    def test_converts_transparent_image_to_jpeg_with_white_background(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            source = root / "transparente.png"
            Image.new("RGBA", (2, 2), (255, 0, 0, 0)).save(source)

            destination = convert_image(source, root, "JPG")

            self.assertEqual(destination.name, "transparente_convertido.jpg")
            with Image.open(destination) as converted:
                self.assertEqual(converted.mode, "RGB")
                self.assertEqual(converted.getpixel((0, 0)), (255, 255, 255))

    def test_avoids_overwriting_existing_converted_file(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            source = root / "foto.png"
            Image.new("RGB", (1, 1), "red").save(source)

            first = convert_image(source, root, "WEBP")
            second = convert_image(source, root, "WEBP")

            self.assertNotEqual(first, second)
            self.assertEqual(second.name, "foto_convertido_2.webp")

    def test_rejects_unsupported_output_format(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            source = Path(temporary_directory) / "foto.png"
            Image.new("RGB", (1, 1)).save(source)

            with self.assertRaises(ValueError):
                convert_image(source, temporary_directory, "HEIC")


if __name__ == "__main__":
    unittest.main()

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from video_converter import VideoConversionError, convert_video, extract_audio_from_video


class FakeProcess:
    def __init__(self, lines, return_code):
        self.stdout = iter(lines)
        self.return_code = return_code

    def wait(self):
        return self.return_code


class ConvertVideoTests(unittest.TestCase):
    def test_builds_mp4_transcode_and_reports_progress(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            source = root / "source.mkv"
            source.touch()
            ffmpeg = root / "ffmpeg.exe"
            ffmpeg.touch()
            (root / "ffprobe.exe").touch()
            progress = []

            def start_process(command, **_kwargs):
                Path(command[-1]).touch()
                self.command = command
                return FakeProcess(["out_time_us=500000\n", "out_time_us=2000000\n"], 0)

            with patch("video_converter.shutil.which", return_value=str(ffmpeg)), patch(
                "video_converter.subprocess.run",
                return_value=subprocess.CompletedProcess([], 0, stdout="2.0\n", stderr=""),
            ), patch("video_converter.subprocess.Popen", side_effect=start_process):
                result = convert_video(source, root, "MP4", progress_callback=progress.append)

            self.assertEqual(result.name, "source_convertido.mp4")
            self.assertIn("libx264", self.command)
            self.assertIn("aac", self.command)
            self.assertEqual(progress, [0.25, 1.0, 1.0])

    def test_reports_ffmpeg_error_and_removes_partial_output(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            source = root / "source.mov"
            source.touch()
            ffmpeg = root / "ffmpeg.exe"
            ffmpeg.touch()

            def start_process(command, **_kwargs):
                Path(command[-1]).touch()
                return FakeProcess(["Encoder failed\n"], 1)

            with patch("video_converter.shutil.which", return_value=str(ffmpeg)), patch(
                "video_converter.subprocess.run",
                return_value=subprocess.CompletedProcess([], 0, stdout="", stderr=""),
            ), patch("video_converter.subprocess.Popen", side_effect=start_process):
                with self.assertRaisesRegex(VideoConversionError, "Encoder failed"):
                    convert_video(source, root, "MKV")

            self.assertFalse((root / "source_convertido.mkv").exists())

    def test_requires_ffmpeg_on_path(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            source = root / "source.mp4"
            source.touch()

            with patch("video_converter.shutil.which", return_value=None):
                with self.assertRaisesRegex(FileNotFoundError, "Instale o FFmpeg"):
                    convert_video(source, root, "WEBM")

    def test_extracts_audio_to_mp3_without_video_stream(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            source = root / "clip.mp4"
            source.touch()
            ffmpeg = root / "ffmpeg.exe"
            ffmpeg.touch()
            progress = []

            def start_process(command, **_kwargs):
                Path(command[-1]).touch()
                self.command = command
                return FakeProcess(["out_time_us=1000000\n"], 0)

            with patch("video_converter.shutil.which", return_value=str(ffmpeg)), patch(
                "video_converter.subprocess.run",
                return_value=subprocess.CompletedProcess([], 0, stdout="", stderr=""),
            ), patch("video_converter.subprocess.Popen", side_effect=start_process):
                result = extract_audio_from_video(
                    source,
                    root,
                    "MP3",
                    progress_callback=progress.append,
                )

            self.assertEqual(result.name, "clip_convertido.mp3")
            self.assertIn("0:a:0", self.command)
            self.assertIn("-vn", self.command)
            self.assertIn("libmp3lame", self.command)
            self.assertNotIn("0:v:0", self.command)
            self.assertEqual(progress, [1.0])

    def test_reports_video_without_audio_stream(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            source = root / "silent.mp4"
            source.touch()
            ffmpeg = root / "ffmpeg.exe"
            ffmpeg.touch()

            def start_process(command, **_kwargs):
                Path(command[-1]).touch()
                return FakeProcess(["Stream map '0:a:0' matches no streams.\n"], 1)

            with patch("video_converter.shutil.which", return_value=str(ffmpeg)), patch(
                "video_converter.subprocess.run",
                return_value=subprocess.CompletedProcess([], 0, stdout="", stderr=""),
            ), patch("video_converter.subprocess.Popen", side_effect=start_process):
                with self.assertRaisesRegex(VideoConversionError, "não contém uma faixa de áudio"):
                    extract_audio_from_video(source, root, "WAV")

            self.assertFalse((root / "silent_convertido.wav").exists())


if __name__ == "__main__":
    unittest.main()

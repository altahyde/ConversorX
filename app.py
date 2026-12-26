import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Iterable, Optional, Tuple

from tkinterdnd2 import DND_FILES, TkinterDnD

from converter import SUPPORTED_FORMATS, SUPPORTED_INPUT_EXTENSIONS, convert_image
from video_converter import (
    SUPPORTED_AUDIO_FORMATS,
    SUPPORTED_VIDEO_FORMATS,
    SUPPORTED_VIDEO_INPUT_EXTENSIONS,
    VideoConversionError,
    convert_video,
    extract_audio_from_video,
    find_ffmpeg,
)


class ConversorXApp:
    def __init__(self, root: TkinterDnD.Tk) -> None:
        self.root = root
        self.root.title("ConversorX")
        self.root.geometry("760x590")
        self.root.minsize(560, 500)
        self.root.resizable(True, True)
        self.root.configure(bg="#f3f5f8")
        self.files: list[Path] = []
        self.files_by_mode = {"image": [], "video": [], "audio": []}
        self.media_mode = "image"
        self.events: queue.Queue = queue.Queue()
        self._event_poll_id = None

        self._configure_style()
        self._build_interface()
        self._event_poll_id = self.root.after(100, self._process_events)
        self.root.bind("<Destroy>", self._cancel_event_poll, add="+")

    def _configure_style(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("TFrame", background="#f3f5f8")
        style.configure("Card.TFrame", background="#ffffff")
        style.configure("TLabel", background="#f3f5f8", foreground="#202939", font=("Segoe UI", 10))
        style.configure("Card.TLabel", background="#ffffff", foreground="#667085")
        style.configure("CardSection.TLabel", background="#ffffff", foreground="#344054",
                        font=("Segoe UI", 10, "bold"))
        style.configure("Title.TLabel", font=("Segoe UI", 19, "bold"), foreground="#182230")
        style.configure("Subtitle.TLabel", foreground="#667085")
        style.configure("Section.TLabel", font=("Segoe UI", 10, "bold"), foreground="#344054")
        style.configure("TButton", font=("Segoe UI", 9), padding=(10, 6))
        style.configure("Mode.TButton", font=("Segoe UI", 10), padding=(14, 8), background="#e9edf3")
        style.configure("ModeSelected.TButton", font=("Segoe UI", 10, "bold"), padding=(14, 8),
                        background="#ffffff", foreground="#175cd3")
        style.map("ModeSelected.TButton", background=[("active", "#ffffff")])
        style.configure("Accent.TButton", background="#175cd3", foreground="white",
                        font=("Segoe UI", 10, "bold"), padding=(14, 8))
        style.map("Accent.TButton", background=[("active", "#1849a9"), ("disabled", "#98aee0")])
        style.configure("Treeview", rowheight=32, font=("Segoe UI", 9), background="white",
                        fieldbackground="white", borderwidth=0)
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"), background="#f2f4f7")
        style.map("Treeview", background=[("selected", "#eff8ff")], foreground=[("selected", "#1849a9")])
        style.configure("Horizontal.TProgressbar", troughcolor="#e4e7ec", background="#175cd3")

    def _build_interface(self) -> None:
        page = ttk.Frame(self.root, padding=12)
        page.pack(fill="both", expand=True)
        page.columnconfigure(0, weight=1)
        page.rowconfigure(4, weight=1, minsize=64)

        header = ttk.Frame(page)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        ttk.Label(header, text="ConversorX", style="Title.TLabel").pack(side="left")
        ttk.Label(header, text="ARQUIVOS PROCESSADOS NO SEU PC", style="Subtitle.TLabel").pack(
            side="right", padx=(8, 0), pady=(8, 0)
        )

        mode_bar = ttk.Frame(page, style="Card.TFrame", padding=4)
        mode_bar.grid(row=1, column=0, sticky="w", pady=(0, 8))
        self.image_mode_button = ttk.Button(
            mode_bar, text="Imagens", style="ModeSelected.TButton", command=lambda: self._set_mode("image")
        )
        self.image_mode_button.pack(side="left")
        self.video_mode_button = ttk.Button(
            mode_bar, text="Vídeos", style="Mode.TButton", command=lambda: self._set_mode("video")
        )
        self.video_mode_button.pack(side="left", padx=(4, 0))
        self.audio_mode_button = ttk.Button(
            mode_bar, text="Extrair áudio", style="Mode.TButton", command=lambda: self._set_mode("audio")
        )
        self.audio_mode_button.pack(side="left", padx=(4, 0))

        self.drop_frame = ttk.Frame(page, style="Card.TFrame", padding=(10, 8))
        self.drop_frame.grid(row=2, column=0, sticky="ew", pady=(0, 8))
        self.drop_frame.columnconfigure(0, weight=1)
        self.drop_label = ttk.Label(self.drop_frame, text="", style="CardSection.TLabel", anchor="center")
        self.drop_label.grid(row=0, column=0, sticky="ew")
        self.drop_hint = ttk.Label(self.drop_frame, text="", style="Card.TLabel", anchor="center")
        self.drop_hint.grid(row=1, column=0, sticky="ew", pady=(2, 5))
        self.add_button = ttk.Button(self.drop_frame, text="Escolher arquivos", command=self._add_files)
        self.add_button.grid(row=2, column=0)
        for widget in (self.root, self.drop_frame, self.drop_label, self.drop_hint, self.add_button):
            widget.drop_target_register(DND_FILES)
            widget.dnd_bind("<<Drop>>", self._handle_drop)

        files_header = ttk.Frame(page)
        files_header.grid(row=3, column=0, sticky="ew", pady=(0, 4))
        ttk.Label(files_header, text="Fila de conversão", style="Section.TLabel").pack(side="left")
        self.count_label = ttk.Label(files_header, text="Nenhum arquivo selecionado", style="Subtitle.TLabel")
        self.count_label.pack(side="right")

        list_frame = ttk.Frame(page, style="Card.TFrame", padding=1)
        list_frame.grid(row=4, column=0, sticky="nsew")
        list_frame.rowconfigure(0, weight=1)
        list_frame.columnconfigure(0, weight=1)
        self.file_list = ttk.Treeview(
            list_frame,
            columns=("name", "format", "size"),
            show="headings",
            selectmode="extended",
            height=5,
        )
        self.file_list.heading("name", text="Nome do arquivo")
        self.file_list.heading("format", text="Tipo")
        self.file_list.heading("size", text="Tamanho")
        self.file_list.column("name", width=380, minwidth=140, stretch=True, anchor="w")
        self.file_list.column("format", width=72, minwidth=56, stretch=False, anchor="center")
        self.file_list.column("size", width=100, minwidth=75, stretch=False, anchor="e")
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.file_list.yview)
        self.file_list.configure(yscrollcommand=scrollbar.set)
        self.file_list.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.file_list.drop_target_register(DND_FILES)
        self.file_list.dnd_bind("<<Drop>>", self._handle_drop)

        file_buttons = ttk.Frame(page)
        file_buttons.grid(row=5, column=0, sticky="ew", pady=(4, 6))
        self.remove_button = ttk.Button(file_buttons, text="Remover da fila", command=self._remove_selected)
        self.remove_button.pack(side="left")
        self.clear_button = ttk.Button(file_buttons, text="Limpar fila", command=self._clear_files)
        self.clear_button.pack(side="right")

        settings = ttk.LabelFrame(page, text="  Formato e destino  ", padding=(10, 6))
        settings.grid(row=6, column=0, sticky="ew")
        settings.columnconfigure(3, weight=1)
        self.format_var = tk.StringVar(value="PNG")
        ttk.Label(settings, text="Formato de saída", style="Subtitle.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        self.format_picker = ttk.Combobox(
            settings,
            textvariable=self.format_var,
            values=list(SUPPORTED_FORMATS),
            state="readonly",
            width=10,
        )
        self.format_picker.grid(row=0, column=1, sticky="w", padx=(6, 0))
        ttk.Label(settings, text="Pasta de destino", style="Subtitle.TLabel").grid(
            row=0, column=2, sticky="w", padx=(14, 0)
        )
        self.output_var = tk.StringVar(value=str(Path.home() / "Desktop"))
        output_entry = ttk.Entry(settings, textvariable=self.output_var)
        output_entry.grid(row=0, column=3, sticky="ew", padx=(6, 6))
        self.browse_button = ttk.Button(settings, text="Procurar", command=self._choose_output)
        self.browse_button.grid(row=0, column=4)

        bottom = ttk.Frame(page)
        bottom.grid(row=7, column=0, sticky="ew", pady=(8, 0))
        bottom.columnconfigure(0, weight=1)
        self.progress = ttk.Progressbar(bottom, mode="determinate", maximum=100)
        self.progress.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 4))
        self.status_label = ttk.Label(bottom, text="Pronto", style="Subtitle.TLabel")
        self.status_label.grid(row=1, column=0, sticky="w")
        self.convert_button = ttk.Button(
            bottom,
            text="Converter",
            style="Accent.TButton",
            command=self._start_conversion,
        )
        self.convert_button.grid(row=1, column=1, sticky="e")
        self._update_mode_controls()

    def _set_mode(self, mode: str) -> None:
        if mode == self.media_mode:
            return
        self.files_by_mode[self.media_mode] = self.files
        self.media_mode = mode
        self.files = self.files_by_mode[mode]
        default_format = {"image": "PNG", "video": "MP4", "audio": "MP3"}[mode]
        self.format_var.set(default_format)
        self._update_mode_controls()
        self._refresh_list()
        self.status_label.configure(text="Pronto")

    def _update_mode_controls(self) -> None:
        is_image = self.media_mode == "image"
        self.image_mode_button.configure(style="ModeSelected.TButton" if is_image else "Mode.TButton")
        self.video_mode_button.configure(
            style="ModeSelected.TButton" if self.media_mode == "video" else "Mode.TButton"
        )
        self.audio_mode_button.configure(
            style="ModeSelected.TButton" if self.media_mode == "audio" else "Mode.TButton"
        )
        if is_image:
            self.drop_label.configure(text="Arraste e solte suas imagens aqui")
            self.drop_hint.configure(text="PNG, JPG, WEBP, BMP ou TIFF")
            self.format_picker.configure(values=list(SUPPORTED_FORMATS))
            self.convert_button.configure(text="Converter imagens")
        elif self.media_mode == "video":
            self.drop_label.configure(text="Arraste e solte seus vídeos aqui")
            self.drop_hint.configure(text="MP4, MKV, MOV, AVI, WEBM e outros formatos · requer FFmpeg")
            self.format_picker.configure(values=list(SUPPORTED_VIDEO_FORMATS))
            self.convert_button.configure(text="Converter vídeos")
        else:
            self.drop_label.configure(text="Extraia o áudio dos seus vídeos")
            self.drop_hint.configure(text="MP3, M4A, WAV, FLAC, OGG ou OPUS · requer FFmpeg")
            self.format_picker.configure(values=list(SUPPORTED_AUDIO_FORMATS))
            self.convert_button.configure(text="Extrair áudio")

    def _handle_drop(self, event: tk.Event) -> str:
        paths = (Path(item) for item in self.root.tk.splitlist(event.data))
        self._add_paths(paths)
        return "break"

    def _add_files(self) -> None:
        selected = filedialog.askopenfilenames(
            title="Selecione imagens" if self.media_mode == "image" else "Selecione vídeos",
            filetypes=self._filetypes_for_mode(),
        )
        self._add_paths(Path(item) for item in selected)

    def _filetypes_for_mode(self) -> list:
        if self.media_mode == "image":
            patterns = "*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff"
            label = "Imagens suportadas"
        else:
            patterns = "*.3gp *.avi *.flv *.m2ts *.m4v *.mkv *.mov *.mp4 *.mpeg *.mpg *.mts *.ogv *.ts *.webm *.wmv"
            label = "Vídeos para converter" if self.media_mode == "video" else "Vídeos para extrair áudio"
        return [(label, patterns), ("Todos os arquivos", "*.*")]

    def _input_extensions(self) -> set:
        return SUPPORTED_INPUT_EXTENSIONS if self.media_mode == "image" else SUPPORTED_VIDEO_INPUT_EXTENSIONS

    def _add_paths(self, paths: Iterable[Path]) -> None:
        known = {path.resolve() for path in self.files}
        supported_extensions = self._input_extensions()
        rejected = []
        for path in paths:
            if (
                path.is_file()
                and path.suffix.lower() in supported_extensions
                and path.resolve() not in known
            ):
                self.files.append(path)
                known.add(path.resolve())
            elif path.is_file() and path.suffix.lower() not in supported_extensions:
                rejected.append(path)
        self.files_by_mode[self.media_mode] = self.files
        self._refresh_list()
        if rejected:
            self.status_label.configure(text=f"{len(rejected)} arquivo(s) ignorado(s): formato não suportado.")

    def _remove_selected(self) -> None:
        selected = set(self.file_list.selection())
        self.files = [path for index, path in enumerate(self.files) if str(index) not in selected]
        self.files_by_mode[self.media_mode] = self.files
        self._refresh_list()

    def _clear_files(self) -> None:
        self.files.clear()
        self.files_by_mode[self.media_mode] = self.files
        self._refresh_list()

    def _refresh_list(self) -> None:
        for item in self.file_list.get_children():
            self.file_list.delete(item)
        for index, path in enumerate(self.files):
            try:
                size = f"{path.stat().st_size / 1024:.1f} KB"
            except OSError:
                size = "Indisponível"
            self.file_list.insert("", "end", iid=str(index), values=(path.name, path.suffix[1:].upper(), size))
        count = len(self.files)
        self.count_label.configure(text=f"{count} arquivo(s)" if count else "Nenhum arquivo")

    def _choose_output(self) -> None:
        folder = filedialog.askdirectory(title="Escolha a pasta de destino", initialdir=self.output_var.get())
        if folder:
            self.output_var.set(folder)

    def _start_conversion(self) -> None:
        if not self.files:
            label = {
                "image": "imagens",
                "video": "vídeos",
                "audio": "vídeo para extrair o áudio",
            }[self.media_mode]
            messagebox.showwarning("Fila vazia", f"Adicione pelo menos um arquivo de {label}.")
            return
        output_dir = Path(self.output_var.get()).expanduser()
        if not output_dir.is_dir():
            messagebox.showerror("Pasta inválida", "Escolha uma pasta de destino existente.")
            return

        files = self.files.copy()
        target_format = self.format_var.get()
        mode = self.media_mode
        if mode in ("video", "audio"):
            try:
                find_ffmpeg()
            except FileNotFoundError as error:
                messagebox.showerror(
                    "FFmpeg necessário",
                    f"{error}\n\nDownloads para Windows: https://ffmpeg.org/download.html",
                )
                return
        self.progress.configure(value=0, maximum=len(files))
        self.status_label.configure(text="Iniciando conversão...")
        self._set_busy(True)
        threading.Thread(
            target=self._convert_in_background,
            args=(files, output_dir, target_format, mode),
            daemon=True,
        ).start()

    def _convert_in_background(
        self,
        files: list[Path],
        output_dir: Path,
        target_format: str,
        mode: str,
    ) -> None:
        results = []
        for index, source in enumerate(files, start=1):
            self.events.put(("file_start", index, len(files), source.name))
            try:
                if mode == "image":
                    destination = convert_image(source, output_dir, target_format)
                elif mode == "audio":
                    destination = extract_audio_from_video(
                        source,
                        output_dir,
                        target_format,
                        progress_callback=lambda fraction, item=index, total=len(files), name=source.name: (
                            self.events.put(("progress", item, total, name, fraction))
                        ),
                    )
                else:
                    destination = convert_video(
                        source,
                        output_dir,
                        target_format,
                        progress_callback=lambda fraction, item=index, total=len(files), name=source.name: (
                            self.events.put(("progress", item, total, name, fraction))
                        ),
                    )
                results.append((source.name, str(destination), None))
            except (OSError, ValueError, VideoConversionError) as error:
                results.append((source.name, None, str(error)))
            self.events.put(("progress", index, len(files), source.name, 1.0))
        self.events.put(("complete", results))

    def _process_events(self) -> None:
        self._event_poll_id = None
        try:
            while True:
                event = self.events.get_nowait()
                if event[0] == "file_start":
                    _, current, total, name = event
                    self.progress.configure(value=current - 1, maximum=total)
                    self.status_label.configure(text=f"{current}/{total} · {name}")
                elif event[0] == "progress":
                    _, current, total, name, fraction = event
                    self.progress.configure(value=current - 1 + fraction, maximum=total)
                    percent = int(fraction * 100)
                    self.status_label.configure(text=f"{current}/{total} · {name} · {percent}%")
                elif event[0] == "complete":
                    self._show_results(event[1])
        except queue.Empty:
            pass
        if self.root.winfo_exists():
            self._event_poll_id = self.root.after(100, self._process_events)

    def _cancel_event_poll(self, event: tk.Event) -> None:
        if event.widget is self.root and self._event_poll_id is not None:
            self.root.after_cancel(self._event_poll_id)
            self._event_poll_id = None

    def _show_results(self, results: list[Tuple[str, Optional[str], Optional[str]]]) -> None:
        self._set_busy(False)
        succeeded = [result for result in results if result[1]]
        failed = [result for result in results if result[2]]
        self.status_label.configure(text=f"Concluído: {len(succeeded)} convertido(s), {len(failed)} erro(s).")
        if failed:
            details = "\n".join(f"{name}: {error}" for name, _, error in failed[:8])
            if len(failed) > 8:
                details += f"\n... e mais {len(failed) - 8} erro(s)."
            messagebox.showwarning(
                "Conversão concluída com erros",
                f"{len(succeeded)} arquivo(s) convertido(s).\n\nFalhas:\n{details}",
            )
        else:
            messagebox.showinfo("Conversão concluída", f"{len(succeeded)} arquivo(s) salvo(s) na pasta escolhida.")

    def _set_busy(self, busy: bool) -> None:
        state = "disabled" if busy else "normal"
        for widget in (
            self.add_button,
            self.remove_button,
            self.clear_button,
            self.browse_button,
            self.format_picker,
            self.image_mode_button,
            self.video_mode_button,
            self.audio_mode_button,
            self.convert_button,
        ):
            widget.configure(state=state)


def main() -> None:
    root = TkinterDnD.Tk()
    ConversorXApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()

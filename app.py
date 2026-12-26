import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Iterable, Optional, Tuple

from PIL import Image, ImageTk
import ttkbootstrap as ttkb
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


def resource_path(relative_path: str) -> Path:
    base_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base_path / relative_path


class ConversorXApp:
    def __init__(self, root: TkinterDnD.Tk) -> None:
        self.root = root
        self.root.title("ConversorX")
        self.root.geometry("980x700")
        self.root.minsize(820, 620)
        self.root.resizable(True, True)
        self.root.configure(bg="#f5f7fb")
        self.files: list[Path] = []
        self.files_by_mode = {"image": [], "video": [], "audio": []}
        self.media_mode = "image"
        self.events: queue.Queue = queue.Queue()
        self._event_poll_id = None

        logo_path = resource_path("assets/conversorx_logo.png")
        with Image.open(logo_path) as logo:
            self.brand_logo = ImageTk.PhotoImage(
                logo.resize((180, 48), Image.Resampling.LANCZOS), master=self.root
            )
        icon_path = resource_path("assets/conversorx_mark.png")
        with Image.open(icon_path) as icon:
            self.window_icon = ImageTk.PhotoImage(
                icon.resize((64, 64), Image.Resampling.LANCZOS), master=self.root
            )
        self.root.iconphoto(True, self.window_icon)
        self.root.iconbitmap(str(resource_path("assets/conversorx.ico")))

        self._configure_style()
        self._build_interface()
        self._event_poll_id = self.root.after(100, self._process_events)
        self.root.bind("<Destroy>", self._cancel_event_poll, add="+")

    def _configure_style(self) -> None:
        style = ttkb.Style(theme="flatly")
        style.configure("TFrame", background="#f5f7fb")
        style.configure("App.TFrame", background="#f5f7fb")
        style.configure("Sidebar.TFrame", background="#18283f")
        style.configure("SidebarCard.TFrame", background="#223650")
        style.configure("Panel.TFrame", background="#ffffff")
        style.configure("Drop.TFrame", background="#ffffff", borderwidth=1, relief="solid")
        style.configure("TLabel", background="#f5f7fb", foreground="#182230", font=("Segoe UI", 10))
        style.configure("Sidebar.TLabel", background="#18283f", foreground="#f2f4f7", font=("Segoe UI", 10))
        style.configure("SidebarMuted.TLabel", background="#18283f", foreground="#98a8bd", font=("Segoe UI", 9))
        style.configure("SidebarCard.TLabel", background="#223650", foreground="#e6edf5", font=("Segoe UI", 9))
        style.configure("Eyebrow.TLabel", foreground="#667085", font=("Segoe UI", 8, "bold"))
        style.configure("Title.TLabel", font=("Segoe UI", 23, "bold"), foreground="#182230")
        style.configure("Subtitle.TLabel", foreground="#667085", font=("Segoe UI", 10))
        style.configure("Section.TLabel", font=("Segoe UI", 11, "bold"), foreground="#344054")
        style.configure("EmptyState.TLabel", background="#ffffff", foreground="#667085",
                        font=("Segoe UI", 10), justify="center")
        style.configure("PanelMuted.TLabel", background="#ffffff", foreground="#667085", font=("Segoe UI", 9))
        style.configure("PanelTitle.TLabel", background="#ffffff", foreground="#182230",
                        font=("Segoe UI", 11, "bold"))
        style.configure("Count.TLabel", background="#eaf2ff", foreground="#175cd3",
                        font=("Segoe UI", 9, "bold"), padding=(9, 4))
        style.configure("Privacy.TLabel", background="#e9f7ef", foreground="#067647",
                        font=("Segoe UI", 8, "bold"), padding=(10, 6))
        style.configure("TButton", font=("Segoe UI", 9), padding=(11, 7))
        style.configure("SidebarNav.TButton", background="#18283f", foreground="#c4d0df",
                        anchor="w", font=("Segoe UI", 10), padding=(12, 10), borderwidth=0)
        style.map("SidebarNav.TButton", background=[("active", "#223650")],
                  foreground=[("active", "#ffffff")])
        style.configure("SidebarActive.TButton", background="#2b4261", foreground="#ffffff",
                        anchor="w", font=("Segoe UI", 10, "bold"), padding=(12, 10), borderwidth=0)
        style.map("SidebarActive.TButton", background=[("active", "#334d70")])
        style.configure("Primary.TButton", background="#1769aa", foreground="#ffffff",
                        font=("Segoe UI", 10, "bold"), padding=(17, 10), borderwidth=0)
        style.map("Primary.TButton", background=[("active", "#145a91"), ("disabled", "#9db9cf")])
        style.configure("Secondary.TButton", background="#ffffff", foreground="#344054",
                        padding=(10, 6))
        style.configure("Treeview", rowheight=38, font=("Segoe UI", 9), background="#ffffff",
                        fieldbackground="#ffffff", borderwidth=0, relief="flat")
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"),
                        background="#f2f4f7", foreground="#475467", padding=(10, 8))
        style.map("Treeview", background=[("selected", "#eaf2ff")],
                  foreground=[("selected", "#1849a9")])
        style.configure("Horizontal.TProgressbar", troughcolor="#e4e7ec", background="#1769aa")
        style.configure("TEntry", padding=(8, 8))
        style.configure("TCombobox", padding=(6, 6))

    def _build_interface(self) -> None:
        shell = ttk.Frame(self.root, style="App.TFrame")
        shell.pack(fill="both", expand=True)

        sidebar = ttk.Frame(shell, style="Sidebar.TFrame", width=218, padding=(18, 22))
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        brand = ttk.Frame(sidebar, style="Sidebar.TFrame")
        brand.pack(fill="x", pady=(0, 26))
        ttk.Label(brand, image=self.brand_logo, style="Sidebar.TLabel").pack(anchor="w")
        ttk.Separator(sidebar).pack(fill="x", pady=(0, 22))
        ttk.Label(sidebar, text="FERRAMENTAS", style="SidebarMuted.TLabel",
                  font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=8, pady=(0, 8))

        self.image_mode_button = ttk.Button(
            sidebar, text="01   Imagens", style="SidebarActive.TButton",
            command=lambda: self._set_mode("image"),
        )
        self.image_mode_button.pack(fill="x", pady=2)
        self.video_mode_button = ttk.Button(
            sidebar, text="02   Vídeos", style="SidebarNav.TButton",
            command=lambda: self._set_mode("video"),
        )
        self.video_mode_button.pack(fill="x", pady=2)
        self.audio_mode_button = ttk.Button(
            sidebar, text="03   Extrair áudio", style="SidebarNav.TButton",
            command=lambda: self._set_mode("audio"),
        )
        self.audio_mode_button.pack(fill="x", pady=2)

        ttk.Frame(sidebar, style="Sidebar.TFrame").pack(fill="both", expand=True)
        privacy_card = ttk.Frame(sidebar, style="SidebarCard.TFrame", padding=12)
        privacy_card.pack(fill="x", pady=(20, 0))
        ttk.Label(privacy_card, text="PRIVACIDADE", style="SidebarCard.TLabel",
                  font=("Segoe UI", 8, "bold")).pack(anchor="w")
        ttk.Label(
            privacy_card,
            text="Os arquivos permanecem no seu computador. Nada é enviado para a nuvem.",
            style="SidebarCard.TLabel",
            wraplength=166,
            justify="left",
        ).pack(anchor="w", pady=(6, 0))

        page = ttk.Frame(shell, style="App.TFrame", padding=(28, 22, 28, 20))
        page.pack(side="left", fill="both", expand=True)
        page.columnconfigure(0, weight=1)
        page.rowconfigure(3, weight=1, minsize=130)

        header = ttk.Frame(page, style="App.TFrame")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 18))
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text="WORKSPACE   /   CONVERSÃO LOCAL", style="Eyebrow.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(header, text="O que vamos converter?", style="Title.TLabel").grid(
            row=1, column=0, sticky="w", pady=(5, 2)
        )
        ttk.Label(
            header,
            text="Adicione seus arquivos, escolha um formato e salve o resultado.",
            style="Subtitle.TLabel",
        ).grid(row=2, column=0, sticky="w")
        ttk.Label(header, text="●  LOCAL E PRIVADO", style="Privacy.TLabel").grid(
            row=1, column=1, rowspan=2, sticky="e", padx=(16, 0)
        )

        self.drop_frame = ttk.Frame(page, style="Drop.TFrame", padding=(20, 17))
        self.drop_frame.grid(row=1, column=0, sticky="ew", pady=(0, 17))
        self.drop_frame.columnconfigure(0, weight=1)
        self.drop_label = ttk.Label(self.drop_frame, text="", style="PanelTitle.TLabel")
        self.drop_label.grid(row=0, column=0, sticky="w")
        self.drop_hint = ttk.Label(self.drop_frame, text="", style="PanelMuted.TLabel")
        self.drop_hint.grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.add_button = ttk.Button(
            self.drop_frame, text="Procurar arquivos", style="Secondary.TButton", command=self._add_files
        )
        self.add_button.grid(row=0, column=1, rowspan=2, sticky="e", padx=(14, 0))
        for widget in (self.root, self.drop_frame, self.drop_label, self.drop_hint, self.add_button):
            widget.drop_target_register(DND_FILES)
            widget.dnd_bind("<<Drop>>", self._handle_drop)

        files_header = ttk.Frame(page, style="App.TFrame")
        files_header.grid(row=2, column=0, sticky="ew", pady=(0, 8))
        ttk.Label(files_header, text="Arquivos adicionados", style="Section.TLabel").pack(side="left")
        self.count_label = ttk.Label(files_header, text="0 arquivos", style="Count.TLabel")
        self.count_label.pack(side="right")

        list_frame = ttk.Frame(page, style="Panel.TFrame", padding=1)
        list_frame.grid(row=3, column=0, sticky="nsew")
        list_frame.rowconfigure(0, weight=1)
        list_frame.columnconfigure(0, weight=1)
        self.file_list = ttk.Treeview(
            list_frame,
            columns=("name", "format", "size"),
            show="headings",
            selectmode="extended",
            height=5,
        )
        self.file_list.heading("name", text="Nome do arquivo", anchor="w")
        self.file_list.heading("format", text="Tipo", anchor="center")
        self.file_list.heading("size", text="Tamanho", anchor="e")
        self.file_list.column("name", width=420, minwidth=160, stretch=True, anchor="w")
        self.file_list.column("format", width=85, minwidth=65, stretch=False, anchor="center")
        self.file_list.column("size", width=105, minwidth=80, stretch=False, anchor="e")
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.file_list.yview)
        self.file_list.configure(yscrollcommand=scrollbar.set)
        self.file_list.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.empty_state = ttk.Label(
            list_frame,
            text="Sua fila está vazia\nAdicione arquivos acima para começar.",
            style="EmptyState.TLabel",
        )
        self.empty_state.place(relx=0.5, rely=0.5, anchor="center")
        self.file_list.drop_target_register(DND_FILES)
        self.file_list.dnd_bind("<<Drop>>", self._handle_drop)

        file_buttons = ttk.Frame(page)
        file_buttons.grid(row=4, column=0, sticky="ew", pady=(8, 14))
        self.remove_button = ttk.Button(
            file_buttons, text="Remover selecionado", style="Secondary.TButton", command=self._remove_selected
        )
        self.remove_button.pack(side="left")
        self.clear_button = ttk.Button(
            file_buttons, text="Limpar fila", style="Secondary.TButton", command=self._clear_files
        )
        self.clear_button.pack(side="right")

        settings = ttk.Frame(page, style="Panel.TFrame", padding=(16, 13))
        settings.grid(row=5, column=0, sticky="ew")
        settings.columnconfigure(3, weight=1)
        self.format_var = tk.StringVar(value="PNG")
        ttk.Label(settings, text="FORMATO DE SAÍDA", style="Eyebrow.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 6)
        )
        self.format_picker = ttk.Combobox(
            settings,
            textvariable=self.format_var,
            values=list(SUPPORTED_FORMATS),
            state="readonly",
            width=12,
        )
        self.format_picker.grid(row=1, column=0, sticky="ew", padx=(0, 16))
        ttk.Label(settings, text="PASTA DE DESTINO", style="Eyebrow.TLabel").grid(
            row=0, column=1, sticky="w", pady=(0, 6)
        )
        self.output_var = tk.StringVar(value=str(Path.home() / "Desktop"))
        output_entry = ttk.Entry(settings, textvariable=self.output_var)
        output_entry.grid(row=1, column=1, columnspan=3, sticky="ew", padx=(0, 8))
        self.browse_button = ttk.Button(
            settings, text="Escolher pasta", style="Secondary.TButton", command=self._choose_output
        )
        self.browse_button.grid(row=1, column=4, sticky="ew")

        bottom = ttk.Frame(page, style="Panel.TFrame", padding=(14, 12))
        bottom.grid(row=6, column=0, sticky="ew", pady=(14, 0))
        bottom.columnconfigure(0, weight=1)
        self.progress = ttk.Progressbar(bottom, mode="determinate", maximum=100)
        self.progress.grid(row=0, column=0, sticky="ew", padx=(0, 16), pady=(0, 8))
        self.status_label = ttk.Label(bottom, text="Pronto para começar", style="PanelMuted.TLabel")
        self.status_label.grid(row=1, column=0, sticky="w")
        self.convert_button = ttk.Button(
            bottom,
            text="Iniciar conversão",
            style="Primary.TButton",
            command=self._start_conversion,
        )
        self.convert_button.grid(row=0, column=1, rowspan=2, sticky="e")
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
        self.status_label.configure(text="Pronto para começar")

    def _update_mode_controls(self) -> None:
        is_image = self.media_mode == "image"
        self.image_mode_button.configure(style="SidebarActive.TButton" if is_image else "SidebarNav.TButton")
        self.video_mode_button.configure(
            style="SidebarActive.TButton" if self.media_mode == "video" else "SidebarNav.TButton"
        )
        self.audio_mode_button.configure(
            style="SidebarActive.TButton" if self.media_mode == "audio" else "SidebarNav.TButton"
        )
        if is_image:
            self.drop_label.configure(text="Adicionar imagens à fila")
            self.drop_hint.configure(text="Arraste e solte aqui • PNG, JPG, WEBP, BMP ou TIFF")
            self.format_picker.configure(values=list(SUPPORTED_FORMATS))
            self.convert_button.configure(text="Converter imagens")
        elif self.media_mode == "video":
            self.drop_label.configure(text="Adicionar vídeos à fila")
            self.drop_hint.configure(text="Arraste e solte aqui • MP4, MKV, MOV, AVI, WEBM e mais")
            self.format_picker.configure(values=list(SUPPORTED_VIDEO_FORMATS))
            self.convert_button.configure(text="Converter vídeos")
        else:
            self.drop_label.configure(text="Extrair áudio dos vídeos")
            self.drop_hint.configure(text="Arraste vídeos com áudio • MP3, M4A, WAV, FLAC, OGG ou OPUS")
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
        if self.files:
            self.empty_state.place_forget()
        else:
            self.empty_state.place(relx=0.5, rely=0.5, anchor="center")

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

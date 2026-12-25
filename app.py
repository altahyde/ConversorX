import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Optional, Tuple

from converter import SUPPORTED_FORMATS, SUPPORTED_INPUT_EXTENSIONS, convert_image


class ConversorXApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("ConversorX")
        self.root.geometry("760x570")
        self.root.minsize(620, 480)
        self.root.configure(bg="#f4f6fb")
        self.files: list[Path] = []
        self.events: queue.Queue = queue.Queue()

        self._configure_style()
        self._build_interface()
        self.root.after(100, self._process_events)

    def _configure_style(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("TFrame", background="#f4f6fb")
        style.configure("TLabel", background="#f4f6fb", foreground="#172033", font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Segoe UI", 22, "bold"), foreground="#172033")
        style.configure("Subtitle.TLabel", foreground="#667085")
        style.configure("Section.TLabel", font=("Segoe UI", 11, "bold"))
        style.configure("TButton", font=("Segoe UI", 10), padding=(12, 8))
        style.configure("Accent.TButton", background="#4f46e5", foreground="white", font=("Segoe UI", 10, "bold"))
        style.map("Accent.TButton", background=[("active", "#4338ca"), ("disabled", "#a5a3d8")])
        style.configure("Treeview", rowheight=30, font=("Segoe UI", 9), background="white", fieldbackground="white")
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))
        style.configure("Horizontal.TProgressbar", troughcolor="#e4e7ec", background="#4f46e5")

    def _build_interface(self) -> None:
        page = ttk.Frame(self.root, padding=24)
        page.pack(fill="both", expand=True)

        ttk.Label(page, text="ConversorX", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            page,
            text="Converta suas imagens com praticidade, direto no seu computador.",
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(2, 20))

        files_header = ttk.Frame(page)
        files_header.pack(fill="x")
        ttk.Label(files_header, text="Arquivos para converter", style="Section.TLabel").pack(side="left")
        self.count_label = ttk.Label(files_header, text="Nenhum arquivo selecionado", style="Subtitle.TLabel")
        self.count_label.pack(side="right")

        list_frame = ttk.Frame(page)
        list_frame.pack(fill="both", expand=True, pady=(8, 8))
        self.file_list = ttk.Treeview(list_frame, columns=("name", "size"), show="headings", selectmode="extended")
        self.file_list.heading("name", text="Nome do arquivo")
        self.file_list.heading("size", text="Tamanho")
        self.file_list.column("name", width=480, anchor="w")
        self.file_list.column("size", width=120, anchor="e")
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.file_list.yview)
        self.file_list.configure(yscrollcommand=scrollbar.set)
        self.file_list.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        file_buttons = ttk.Frame(page)
        file_buttons.pack(fill="x", pady=(0, 18))
        self.add_button = ttk.Button(file_buttons, text="Adicionar arquivos", command=self._add_files)
        self.add_button.pack(side="left")
        self.remove_button = ttk.Button(file_buttons, text="Remover selecionados", command=self._remove_selected)
        self.remove_button.pack(side="left", padx=(8, 0))
        self.clear_button = ttk.Button(file_buttons, text="Limpar lista", command=self._clear_files)
        self.clear_button.pack(side="right")

        settings = ttk.LabelFrame(page, text="Configurações", padding=12)
        settings.pack(fill="x")
        ttk.Label(settings, text="Converter para").grid(row=0, column=0, sticky="w")
        self.format_var = tk.StringVar(value="PNG")
        self.format_picker = ttk.Combobox(
            settings,
            textvariable=self.format_var,
            values=list(SUPPORTED_FORMATS),
            state="readonly",
            width=12,
        )
        self.format_picker.grid(row=1, column=0, sticky="w", pady=(5, 0))

        ttk.Label(settings, text="Pasta de destino").grid(row=0, column=1, sticky="w", padx=(24, 0))
        self.output_var = tk.StringVar(value=str(Path.home() / "Desktop"))
        output_entry = ttk.Entry(settings, textvariable=self.output_var)
        output_entry.grid(row=1, column=1, sticky="ew", padx=(24, 8), pady=(5, 0))
        self.browse_button = ttk.Button(settings, text="Procurar", command=self._choose_output)
        self.browse_button.grid(row=1, column=2, pady=(5, 0))
        settings.columnconfigure(1, weight=1)

        bottom = ttk.Frame(page)
        bottom.pack(fill="x", pady=(16, 0))
        self.progress = ttk.Progressbar(bottom, mode="determinate", maximum=100)
        self.progress.pack(fill="x", pady=(0, 10))
        self.status_label = ttk.Label(bottom, text="Pronto para converter.", style="Subtitle.TLabel")
        self.status_label.pack(side="left")
        self.convert_button = ttk.Button(
            bottom,
            text="Converter arquivos",
            style="Accent.TButton",
            command=self._start_conversion,
        )
        self.convert_button.pack(side="right")

    def _add_files(self) -> None:
        selected = filedialog.askopenfilenames(
            title="Selecione imagens",
            filetypes=[
                ("Imagens suportadas", "*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff"),
                ("Todos os arquivos", "*.*"),
            ],
        )
        known = {path.resolve() for path in self.files}
        for item in selected:
            path = Path(item)
            if path.suffix.lower() in SUPPORTED_INPUT_EXTENSIONS and path.resolve() not in known:
                self.files.append(path)
                known.add(path.resolve())
        self._refresh_list()

    def _remove_selected(self) -> None:
        selected = set(self.file_list.selection())
        self.files = [path for index, path in enumerate(self.files) if str(index) not in selected]
        self._refresh_list()

    def _clear_files(self) -> None:
        self.files.clear()
        self._refresh_list()

    def _refresh_list(self) -> None:
        for item in self.file_list.get_children():
            self.file_list.delete(item)
        for index, path in enumerate(self.files):
            try:
                size = f"{path.stat().st_size / 1024:.1f} KB"
            except OSError:
                size = "Indisponível"
            self.file_list.insert("", "end", iid=str(index), values=(path.name, size))
        count = len(self.files)
        self.count_label.configure(text=f"{count} arquivo(s) selecionado(s)" if count else "Nenhum arquivo selecionado")

    def _choose_output(self) -> None:
        folder = filedialog.askdirectory(title="Escolha a pasta de destino", initialdir=self.output_var.get())
        if folder:
            self.output_var.set(folder)

    def _start_conversion(self) -> None:
        if not self.files:
            messagebox.showwarning("Nenhum arquivo", "Adicione pelo menos uma imagem para converter.")
            return
        output_dir = Path(self.output_var.get()).expanduser()
        if not output_dir.is_dir():
            messagebox.showerror("Pasta inválida", "Escolha uma pasta de destino existente.")
            return

        files = self.files.copy()
        target_format = self.format_var.get()
        self.progress.configure(value=0, maximum=len(files))
        self.status_label.configure(text="Convertendo...")
        self._set_busy(True)
        threading.Thread(
            target=self._convert_in_background,
            args=(files, output_dir, target_format),
            daemon=True,
        ).start()

    def _convert_in_background(self, files: list[Path], output_dir: Path, target_format: str) -> None:
        results = []
        for index, source in enumerate(files, start=1):
            try:
                destination = convert_image(source, output_dir, target_format)
                results.append((source.name, str(destination), None))
            except (OSError, ValueError) as error:
                results.append((source.name, None, str(error)))
            self.events.put(("progress", index, len(files)))
        self.events.put(("complete", results))

    def _process_events(self) -> None:
        try:
            while True:
                event = self.events.get_nowait()
                if event[0] == "progress":
                    _, current, total = event
                    self.progress.configure(value=current, maximum=total)
                    self.status_label.configure(text=f"Convertendo {current} de {total}...")
                elif event[0] == "complete":
                    self._show_results(event[1])
        except queue.Empty:
            pass
        self.root.after(100, self._process_events)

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
            self.convert_button,
        ):
            widget.configure(state=state)


def main() -> None:
    root = tk.Tk()
    ConversorXApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()

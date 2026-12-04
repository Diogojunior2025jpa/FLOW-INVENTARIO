from datetime import datetime
import ctypes
import os
from pathlib import Path
import re
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable


OUTPUT_ROOT = Path(r"C:\INVENTARIO TRT13")

SECTORS = (
    "1ª TURMA",
    "2ª TURMA",
    "ACS",
    "AJP",
    "CAEMA",
    "CLC - CONTRATOS",
    "CMP",
    "CPREC",
    "CSI",
    "GDAC",
    "GDG",
    "GDES",
    "GDHM",
    "GDMA",
    "GDPM",
    "GDTA",
    "GDUD",
    "GES",
    "GDRR",
    "GDLT",
    "GDWM",
    "GVP",
    "LABOR",
    "NUSA",
    "NUSA - CSAÚDE 1º ANDAR",
    "NUMA",
    "NUPI",
    "OUVIDORIA",
    "PLENO",
    "PORTARIA",
    "SADM",
    "SALA DE REUNIÃO",
    "SALA DOS ADVOGADOS",
    "SCD",
    "SCR - CORREGEDORIA",
    "SECAUD",
    "SEGEJUD",
    "SEGEPE",
    "SEGGEST",
    "SETIC",
    "SETIC - ILHA SERVICE",
    "SETIC - MANUTENÇÃO",
    "SETIC - TODOS - ANTIGO",
    "SGP - PRESIDÊNCIA",
    "SOF",
)

COLORS = {
    "background": "#07111f",
    "panel": "#0d1b2a",
    "panel_alt": "#10243a",
    "accent": "#25d9ff",
    "accent_hover": "#72e8ff",
    "text": "#e6f4ff",
    "muted": "#91a9bd",
    "border": "#17415b",
    "danger": "#ff647c",
}


def sanitize_asset_tag(value: str) -> str:
    """Remove caracteres inválidos em nomes de arquivo do Windows."""
    return re.sub(r'[\\/:*?"<>|]', "", value).strip().rstrip(". ")


def format_computer_description(
    cpu_tag: str, monitors: list[str], printer: str
) -> str:
    parts = [f"CPU {cpu_tag}"]
    monitor_tags = [tag.strip() for tag in monitors if tag.strip()]
    if monitor_tags:
        parts.append(f"MON {' '.join(monitor_tags)}")
    if printer.strip():
        parts.append(f"IMP {printer.strip()}")
    return " ".join(parts)


def format_inventory(sector: str, cpu_tag: str, monitors: list[str], printer: str) -> str:
    collected_at = datetime.now().astimezone().strftime("%d/%m/%Y %H:%M:%S")
    computer_description = format_computer_description(cpu_tag, monitors, printer)
    lines = [
        "INVENTÁRIO DE EQUIPAMENTOS - TRT13",
        f"Setor/pasta: {sector}",
        f"Data/hora da coleta: {collected_at}",
        f"Tombo da CPU: {cpu_tag}",
        f"Descrição do computador: {computer_description}",
    ]
    lines.extend(
        f"Monitor {number}: {value or 'Não informado'}"
        for number, value in enumerate(monitors, start=1)
    )
    lines.append(f"Impressora: {printer or 'Não informada'}")
    return "\n".join(lines) + "\n"


class _ServerInfo1005(ctypes.Structure):
    _fields_ = [("comment", ctypes.c_wchar_p)]


class _ServerInfo101(ctypes.Structure):
    _fields_ = [
        ("platform_id", ctypes.c_uint32),
        ("name", ctypes.c_wchar_p),
        ("version_major", ctypes.c_uint32),
        ("version_minor", ctypes.c_uint32),
        ("server_type", ctypes.c_uint32),
        ("comment", ctypes.c_wchar_p),
    ]


def is_windows_platform() -> bool:
    return os.name == "nt"


def is_user_admin() -> bool:
    windows_dll = getattr(ctypes, "windll", None)
    if windows_dll is None:
        return False
    try:
        check_admin = windows_dll.shell32.IsUserAnAdmin
    except AttributeError as error:
        raise OSError("Não foi possível verificar a elevação UAC.") from error
    check_admin.argtypes = []
    check_admin.restype = ctypes.c_int
    return bool(check_admin())


def _netapi32():
    loader = getattr(ctypes, "WinDLL", None)
    if loader is None:
        raise OSError("A descrição do computador só pode ser acessada no Windows.")
    return loader("Netapi32.dll")


def _netapi_function(netapi32, name: str):
    try:
        return getattr(netapi32, name)
    except AttributeError as error:
        raise OSError(f"A função do Windows {name} não está disponível.") from error


def _raise_netapi_error(operation: str, status: int) -> None:
    if status == 5:
        details = "Acesso negado. Execute o aplicativo como administrador."
    elif status == 2114:
        details = "O serviço Servidor do Windows não está iniciado."
    else:
        details = f"Erro do Windows {status}."
    raise OSError(f"{operation}: {details}")


def set_computer_description(description: str) -> None:
    """Set the local Windows computer description (server comment)."""
    netapi32 = _netapi32()
    set_info = _netapi_function(netapi32, "NetServerSetInfo")
    set_info.argtypes = [
        ctypes.c_wchar_p,
        ctypes.c_uint32,
        ctypes.c_void_p,
        ctypes.c_void_p,
    ]
    set_info.restype = ctypes.c_uint32

    info = _ServerInfo1005(description)
    status = set_info(None, 1005, ctypes.byref(info), None)
    if status != 0:
        _raise_netapi_error("Não foi possível atualizar a descrição do computador", status)


def get_computer_description() -> str:
    """Read the local Windows computer description (server comment)."""
    netapi32 = _netapi32()
    get_info = _netapi_function(netapi32, "NetServerGetInfo")
    get_info.argtypes = [
        ctypes.c_wchar_p,
        ctypes.c_uint32,
        ctypes.POINTER(ctypes.POINTER(_ServerInfo101)),
    ]
    get_info.restype = ctypes.c_uint32
    free_buffer = _netapi_function(netapi32, "NetApiBufferFree")
    free_buffer.argtypes = [ctypes.c_void_p]
    free_buffer.restype = ctypes.c_uint32

    buffer = ctypes.POINTER(_ServerInfo101)()
    status = get_info(None, 101, ctypes.byref(buffer))
    if status != 0:
        _raise_netapi_error("Não foi possível consultar a descrição do computador", status)
    try:
        return buffer.contents.comment or ""
    finally:
        free_status = free_buffer(ctypes.cast(buffer, ctypes.c_void_p))
        if free_status != 0:
            _raise_netapi_error("Não foi possível liberar a resposta do Windows", free_status)


def extract_computer_description(contents: str) -> str | None:
    for line in contents.splitlines():
        label, separator, value = line.partition(":")
        if separator and label.strip().casefold() == "descrição do computador":
            return value.strip()
    return None


def find_inventories(root: Path, tombamento: str) -> list[tuple[Path, str]]:
    """Find saved inventory records containing an exact equipment tag."""
    if not root.exists():
        return []

    needle = tombamento.strip().casefold()
    matches = []

    def raise_walk_error(error: OSError) -> None:
        raise error

    for folder, _, filenames in os.walk(root, onerror=raise_walk_error):
        for filename in filenames:
            if Path(filename).suffix.casefold() != ".txt":
                continue
            path = Path(folder) / filename
            contents = path.read_text(encoding="utf-8")
            for line in contents.splitlines():
                label, separator, value = line.partition(":")
                if separator and label.strip().casefold() in {
                    "tombo da cpu",
                    "monitor 1",
                    "monitor 2",
                    "monitor 3",
                    "impressora",
                }:
                    if value.strip().casefold() == needle:
                        matches.append((path, contents))
                        break
    return matches


class InventoryApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("TRT13 | Inventário de Equipamentos")
        self.root.geometry("760x590")
        self.root.minsize(680, 520)
        self.root.configure(bg=COLORS["background"])
        self._configure_style()
        self._build_main()

    def _configure_style(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(
            "TRT.TCombobox",
            fieldbackground=COLORS["panel_alt"],
            background=COLORS["panel_alt"],
            foreground=COLORS["text"],
            arrowcolor=COLORS["accent"],
            bordercolor=COLORS["border"],
            padding=10,
        )
        style.map(
            "TRT.TCombobox",
            fieldbackground=[("readonly", COLORS["panel_alt"])],
            foreground=[("readonly", COLORS["text"])],
            selectbackground=[("readonly", COLORS["panel_alt"])],
            selectforeground=[("readonly", COLORS["text"])],
        )

    def _label(
        self,
        parent: tk.Widget,
        text: str,
        *,
        size: int = 11,
        color: str | None = None,
        bold: bool = False,
    ) -> tk.Label:
        return tk.Label(
            parent,
            text=text,
            bg=parent.cget("bg"),
            fg=color or COLORS["text"],
            font=("Segoe UI", size, "bold" if bold else "normal"),
            anchor="w",
        )

    def _button(
        self,
        parent: tk.Widget,
        text: str,
        command: Callable[[], object],
        *,
        primary: bool = False,
        danger: bool = False,
    ) -> tk.Button:
        background = (
            COLORS["accent"]
            if primary
            else COLORS["panel_alt"]
        )
        foreground = (
            COLORS["background"]
            if primary
            else COLORS["danger"]
            if danger
            else COLORS["text"]
        )
        return tk.Button(
            parent,
            text=text,
            command=command,
            bg=background,
            fg=foreground,
            activebackground=COLORS["accent_hover"],
            activeforeground=COLORS["background"],
            disabledforeground=COLORS["muted"],
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            bd=0,
            padx=18,
            pady=12,
            cursor="hand2",
        )

    def _build_main(self) -> None:
        header = tk.Frame(self.root, bg=COLORS["background"])
        header.pack(fill="x", padx=32, pady=(28, 12))

        self._label(header, "TRT13", size=13, color=COLORS["accent"], bold=True).pack(
            anchor="w"
        )
        self._label(
            header,
            "INVENTÁRIO DE EQUIPAMENTOS",
            size=22,
            color=COLORS["text"],
            bold=True,
        ).pack(anchor="w", pady=(5, 2))
        self._label(
            header,
            "Coleta padrão de CPU, monitores e impressora",
            size=10,
            color=COLORS["muted"],
        ).pack(anchor="w")

        card = tk.Frame(
            self.root,
            bg=COLORS["panel"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        card.pack(fill="x", padx=32, pady=18)
        card.columnconfigure(0, weight=1)

        self._label(card, "PASTA DO SETOR", color=COLORS["accent"], bold=True).grid(
            row=0, column=0, sticky="w", padx=22, pady=(20, 8)
        )
        self._label(
            card,
            "Escolha onde salvar este inventário antes de informar os tombamentos.",
            size=10,
            color=COLORS["muted"],
        ).grid(row=1, column=0, sticky="w", padx=22, pady=(0, 10))

        self.sector_var = tk.StringVar()
        self.sector_picker = ttk.Combobox(
            card,
            textvariable=self.sector_var,
            values=SECTORS,
            state="readonly",
            style="TRT.TCombobox",
        )
        self.sector_picker.grid(row=2, column=0, sticky="ew", padx=22, pady=(0, 20))
        self.sector_picker.set("")

        actions = tk.Frame(self.root, bg=COLORS["background"])
        actions.pack(fill="x", padx=32, pady=(2, 14))
        self._button(
            actions,
            "INICIAR COLETA PADRÃO",
            self.open_collection,
            primary=True,
        ).pack(fill="x", pady=(0, 10))
        self._button(
            actions,
            "CONSULTAR PC POR TOMBAMENTO",
            self.open_lookup,
        ).pack(fill="x")
        self._button(
            actions,
            "CONSULTAR NA DESCRIÇÃO DO PC",
            self.show_computer_description,
            danger=True,
        ).pack(fill="x", pady=(10, 0))

        footer = tk.Frame(
            self.root,
            bg=COLORS["panel"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        footer.pack(fill="x", side="bottom", padx=32, pady=(10, 22))
        self._label(footer, "DIRETÓRIO DE REDE", color=COLORS["accent"], bold=True).pack(
            anchor="w", padx=18, pady=(13, 3)
        )
        self._label(
            footer,
            str(OUTPUT_ROOT),
            size=10,
            color=COLORS["muted"],
        ).pack(anchor="w", padx=18, pady=(0, 13))

    def _entry(self, parent: tk.Widget) -> tk.Entry:
        return tk.Entry(
            parent,
            bg=COLORS["panel_alt"],
            fg=COLORS["text"],
            insertbackground=COLORS["accent"],
            relief="flat",
            font=("Segoe UI", 11),
            highlightthickness=1,
            highlightbackground=COLORS["border"],
            highlightcolor=COLORS["accent"],
        )

    def open_collection(self) -> None:
        sector = self.sector_var.get().strip()
        if not sector:
            messagebox.showwarning(
                "Setor obrigatório",
                "Escolha a pasta do setor antes de iniciar a coleta.",
                parent=self.root,
            )
            return

        window = tk.Toplevel(self.root)
        window.title("TRT13 | Nova coleta")
        window.configure(bg=COLORS["background"])
        window.transient(self.root)
        window.grab_set()
        window.resizable(False, False)

        content = tk.Frame(window, bg=COLORS["background"])
        content.pack(fill="both", expand=True, padx=24, pady=20)
        self._label(
            content,
            f"Coleta padrão  •  {sector}",
            size=15,
            color=COLORS["accent"],
            bold=True,
        ).pack(anchor="w", pady=(0, 15))

        fields: dict[str, tk.Entry] = {}
        labels = (
            ("cpu", "Tombo da CPU (obrigatório)"),
            ("monitor1", "Tombo do Monitor 1 (opcional)"),
            ("monitor2", "Tombo do Monitor 2 (opcional)"),
            ("monitor3", "Tombo do Monitor 3 (opcional)"),
            ("printer", "Tombo da impressora (opcional)"),
        )
        for key, label in labels:
            self._label(content, label, size=10, color=COLORS["muted"]).pack(
                anchor="w", pady=(5, 5)
            )
            entry = self._entry(content)
            entry.pack(fill="x", ipady=8, pady=(0, 4))
            fields[key] = entry

        fields["cpu"].focus_set()

        def save() -> None:
            cpu_tag = sanitize_asset_tag(fields["cpu"].get())
            if not cpu_tag:
                messagebox.showwarning(
                    "Tombo obrigatório",
                    "Informe um tombo de CPU válido.",
                    parent=window,
                )
                fields["cpu"].focus_set()
                return

            monitors = [
                fields[f"monitor{number}"].get().strip()
                for number in range(1, 4)
            ]
            printer = fields["printer"].get().strip()
            output_dir = OUTPUT_ROOT / sector
            output_path = output_dir / f"{cpu_tag}.txt"
            if output_path.exists() and not messagebox.askyesno(
                "Registro existente",
                f"Já existe um inventário para {cpu_tag} neste setor.\n"
                "Deseja substituí-lo?",
                parent=window,
            ):
                return

            try:
                output_dir.mkdir(parents=True, exist_ok=True)
                output_path.write_text(
                    format_inventory(sector, cpu_tag, monitors, printer),
                    encoding="utf-8",
                )
            except OSError as error:
                messagebox.showerror(
                    "Erro ao salvar",
                    f"Não foi possível criar a pasta ou salvar o arquivo:\n"
                    f"{output_path}\n\n{error}",
                    parent=window,
                )
                return

            computer_description = format_computer_description(
                cpu_tag, monitors, printer
            )
            try:
                set_computer_description(computer_description)
            except OSError as error:
                window.destroy()
                messagebox.showwarning(
                    "TXT salvo; descrição não atualizada",
                    f"O inventário foi salvo em:\n{output_path}\n\n"
                    "Não foi possível atualizar a descrição do computador:\n"
                    f"{error}",
                    parent=self.root,
                )
                return

            try:
                actual_description = get_computer_description()
            except OSError as error:
                window.destroy()
                messagebox.showwarning(
                    "TXT salvo; atualização não confirmada",
                    f"O inventário foi salvo em:\n{output_path}\n\n"
                    "A descrição foi enviada ao Windows, mas não pôde ser "
                    "confirmada:\n"
                    f"{error}",
                    parent=self.root,
                )
                return

            if actual_description != computer_description:
                window.destroy()
                messagebox.showwarning(
                    "TXT salvo; descrição divergente",
                    f"O inventário foi salvo em:\n{output_path}\n\n"
                    "O Windows retornou uma descrição diferente da solicitada:\n"
                    f"{actual_description}",
                    parent=self.root,
                )
                return

            window.destroy()
            messagebox.showinfo(
                "Inventário salvo",
                f"O arquivo foi salvo em:\n{output_path}\n\n"
                "Descrição do computador atualizada para:\n"
                f"{computer_description}",
                parent=self.root,
            )

        button_row = tk.Frame(content, bg=COLORS["background"])
        button_row.pack(fill="x", pady=(18, 0))
        self._button(button_row, "SALVAR INVENTÁRIO", save, primary=True).pack(
            side="left"
        )
        self._button(button_row, "CANCELAR", window.destroy).pack(
            side="right"
        )
        window.bind("<Return>", lambda _event: save())
        window.bind("<Escape>", lambda _event: window.destroy())

    def show_computer_description(self) -> None:
        try:
            description = get_computer_description()
        except OSError as error:
            messagebox.showerror(
                "Descrição do computador",
                f"Não foi possível consultar a descrição do Windows:\n\n{error}",
                parent=self.root,
            )
            return

        messagebox.showinfo(
            "Descrição do computador",
            f"Descrição atual do PC:\n\n{description or '(Descrição vazia)'}",
            parent=self.root,
        )

    def open_lookup(self) -> None:
        window = tk.Toplevel(self.root)
        window.title("TRT13 | Consulta local")
        window.geometry("700x520")
        window.configure(bg=COLORS["background"])
        window.transient(self.root)

        content = tk.Frame(window, bg=COLORS["background"])
        content.pack(fill="both", expand=True, padx=22, pady=20)
        self._label(
            content,
            "CONSULTA LOCAL POR TOMBAMENTO",
            size=15,
            color=COLORS["accent"],
            bold=True,
        ).pack(anchor="w", pady=(0, 6))
        self._label(
            content,
            "Localiza registros salvos e mostra a descrição para conferência manual.",
            size=10,
            color=COLORS["muted"],
        ).pack(anchor="w", pady=(0, 12))

        search_row = tk.Frame(content, bg=COLORS["background"])
        search_row.pack(fill="x", pady=(0, 12))
        search_entry = self._entry(search_row)
        search_entry.pack(side="left", fill="x", expand=True, ipady=8, padx=(0, 10))

        result = tk.Text(
            content,
            bg=COLORS["panel"],
            fg=COLORS["text"],
            insertbackground=COLORS["accent"],
            relief="flat",
            font=("Consolas", 10),
            wrap="word",
            padx=12,
            pady=12,
            highlightthickness=1,
            highlightbackground=COLORS["border"],
        )
        result.pack(fill="both", expand=True)
        result.insert(
            "1.0",
            f"Origem: {OUTPUT_ROOT}\n"
            "Digite um tombamento para ver o registro e conferir a descrição atual do Windows.\n",
        )
        result.configure(state="disabled")

        def show_result() -> None:
            query = search_entry.get().strip()
            if not query:
                messagebox.showwarning(
                    "Tombo obrigatório",
                    "Digite o tombamento que deseja consultar.",
                    parent=window,
                )
                return
            try:
                records = find_inventories(OUTPUT_ROOT, query)
            except OSError as error:
                messagebox.showerror(
                    "Erro na consulta",
                    f"Não foi possível consultar os arquivos em:\n"
                    f"{OUTPUT_ROOT}\n\n{error}",
                    parent=window,
                )
                return

            try:
                current_description = get_computer_description()
                description_error = None
            except OSError as error:
                current_description = None
                description_error = str(error)

            result.configure(state="normal")
            result.delete("1.0", "end")
            report_lines = []
            if description_error is None:
                report_lines.append(
                    f"Descrição atual do PC: {current_description or '(vazia)'}"
                )
            else:
                report_lines.append(
                    f"Não foi possível consultar a descrição do Windows: "
                    f"{description_error}"
                )

            if not records:
                report_lines.append(
                    f"Nenhum registro encontrado para “{query}”. "
                    "A busca inclui tombos de CPU, monitores e impressoras."
                )
            else:
                report_lines.append(
                    f"{len(records)} registro(s) encontrado(s) para “{query}”."
                )
                sections = []
                for path, contents in records:
                    expected_description = extract_computer_description(contents)
                    if expected_description is None:
                        verification = "O TXT não contém uma descrição esperada."
                    elif description_error is not None:
                        verification = "Não foi possível comparar com o Windows."
                    elif current_description == expected_description:
                        verification = "CONFERE: a descrição atual corresponde ao TXT."
                    else:
                        verification = (
                            "DIVERGÊNCIA: a descrição atual não corresponde ao TXT.\n"
                            f"Descrição esperada: {expected_description}"
                        )
                    sections.append(
                        f"ARQUIVO: {path}\n{verification}\n{contents.rstrip()}"
                    )
                report_lines.extend(sections)
            result.insert(
                "1.0",
                "\n\n" + ("\n\n" + ("-" * 64) + "\n\n").join(report_lines),
            )
            result.configure(state="disabled")

        self._button(search_row, "CONSULTAR", show_result, primary=True).pack(
            side="right"
        )
        search_entry.bind("<Return>", lambda _event: show_result())
        search_entry.focus_set()


if __name__ == "__main__":
    app_root = tk.Tk()
    if is_windows_platform():
        try:
            elevated = is_user_admin()
        except OSError as error:
            elevated = False
            admin_error = str(error)
        else:
            admin_error = ""
        if not elevated:
            app_root.withdraw()
            messagebox.showerror(
                "Permissão administrativa necessária",
                admin_error
                or "O aplicativo não foi elevado pelo UAC.\n"
                "Execute o inventario.exe como administrador.",
                parent=app_root,
            )
            app_root.destroy()
            raise SystemExit(1)
    InventoryApp(app_root)
    app_root.mainloop()

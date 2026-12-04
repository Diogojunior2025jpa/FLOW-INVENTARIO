from datetime import datetime
from pathlib import Path
import re
import tkinter as tk
from tkinter import messagebox, simpledialog


# Altere este caminho para usar, por exemplo, uma pasta de rede.
OUTPUT_DIR = Path.home() / "Desktop" / "Inventario_TXT"


def sanitize_cpu_tag(value: str) -> str:
    """Remove caracteres inválidos em nomes de arquivo do Windows."""
    return re.sub(r'[\\/:*?"<>|]', "", value).strip().rstrip(". ")


def collect_inventory() -> None:
    root = tk.Tk()
    root.withdraw()

    try:
        cpu_input = simpledialog.askstring(
            "Inventário - CPU",
            "Informe o tombo (patrimônio) da CPU:",
            parent=root,
        )
        if cpu_input is None or not cpu_input.strip():
            messagebox.showwarning(
                "Inventário cancelado",
                "O tombo da CPU é obrigatório. Nenhum arquivo foi criado.",
                parent=root,
            )
            return

        cpu_tag = sanitize_cpu_tag(cpu_input)
        if not cpu_tag:
            messagebox.showwarning(
                "Tombo inválido",
                "O tombo da CPU não contém caracteres válidos para um nome de arquivo.",
                parent=root,
            )
            return

        monitors = []
        for number in range(1, 4):
            value = simpledialog.askstring(
                f"Inventário - Monitor {number}",
                f"Informe o tombo do Monitor {number} (opcional):",
                parent=root,
            )
            monitors.append(value.strip() if value and value.strip() else "")

        printer_input = simpledialog.askstring(
            "Inventário - Impressora",
            "Informe o tombo da impressora (opcional):",
            parent=root,
        )
        printer = printer_input.strip() if printer_input and printer_input.strip() else ""

        collected_at = datetime.now().astimezone().strftime("%d/%m/%Y %H:%M:%S")
        lines = [
            f"Data/hora da coleta: {collected_at}",
            f"Tombo da CPU: {cpu_tag}",
        ]
        lines.extend(
            f"Monitor {number}: {value or 'Não informado'}"
            for number, value in enumerate(monitors, start=1)
        )
        lines.append(f"Impressora: {printer or 'Não informada'}")

        output_path = OUTPUT_DIR / f"{cpu_tag}.txt"
        try:
            OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
            output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        except OSError as error:
            messagebox.showerror(
                "Erro ao salvar inventário",
                f"Não foi possível salvar o arquivo:\n{output_path}\n\n{error}",
                parent=root,
            )
            return

        messagebox.showinfo(
            "Inventário salvo",
            f"O arquivo foi salvo em:\n{output_path}",
            parent=root,
        )
    finally:
        root.destroy()


if __name__ == "__main__":
    collect_inventory()

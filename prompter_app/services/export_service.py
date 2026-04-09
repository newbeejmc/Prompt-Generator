from pathlib import Path

from docx import Document


class ExportService:
    def export(self, output_path: str, content: str, fmt: str) -> None:
        fmt = fmt.lower()
        path = Path(output_path)
        if fmt in {"md", "txt", "doc"}:
            path.write_text(content, encoding="utf-8")
            return
        if fmt == "docx":
            doc = Document()
            for line in content.splitlines():
                doc.add_paragraph(line)
            doc.save(path)
            return
        raise ValueError(f"Unsupported output format: {fmt}")

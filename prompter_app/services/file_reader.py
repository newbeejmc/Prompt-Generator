from pathlib import Path

from docx import Document


class FileReader:
    SUPPORTED_EXTENSIONS = {".txt", ".md", ".docx", ".doc"}

    def read_text(self, file_path: str) -> str:
        path = Path(file_path)
        ext = path.suffix.lower()
        if ext not in self.SUPPORTED_EXTENSIONS:
            raise ValueError(f"Unsupported file type: {ext}")
        if ext in {".txt", ".md"}:
            return self._read_plain_text(path)
        if ext == ".docx":
            return self._read_docx(path)
        return self._read_doc_compatible(path)

    def _read_plain_text(self, path: Path) -> str:
        for encoding in ("utf-8", "gbk", "utf-16"):
            try:
                return path.read_text(encoding=encoding)
            except UnicodeDecodeError:
                continue
        return path.read_text(encoding="utf-8", errors="replace")

    def _read_docx(self, path: Path) -> str:
        document = Document(path)
        blocks = [p.text.strip() for p in document.paragraphs if p.text.strip()]
        return "\n".join(blocks)

    def _read_doc_compatible(self, path: Path) -> str:
        # .doc legacy format is hard to parse without external binaries.
        # We keep a best-effort fallback so workflow can proceed.
        raw = path.read_bytes()
        for encoding in ("utf-8", "gbk", "utf-16"):
            try:
                text = raw.decode(encoding)
                if text.strip():
                    return (
                        "[提示] 这是兼容模式读取的 .doc 内容，建议转为 .docx 可获得更高准确度。\n\n"
                        + text
                    )
            except UnicodeDecodeError:
                continue
        raise ValueError("无法解析 .doc 文件，请先转换为 .docx")

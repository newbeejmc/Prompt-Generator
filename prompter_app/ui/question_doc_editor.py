from __future__ import annotations

try:
    from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLabel, QTextEdit, QPushButton, QHBoxLayout
except ImportError:
    from PyQt5.QtWidgets import QDialog, QVBoxLayout, QLabel, QTextEdit, QPushButton, QHBoxLayout


class QuestionDocEditorDialog(QDialog):
    def __init__(self, initial_text: str, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("问题树文档编辑")
        self.setMinimumSize(900, 620)
        self._build_ui(initial_text)

    def _build_ui(self, initial_text: str) -> None:
        layout = QVBoxLayout(self)
        title = QLabel("你可以直接编辑问题树文档，确认后会回填到主界面。")
        layout.addWidget(title)

        self.editor = QTextEdit()
        self.editor.setPlainText(initial_text)
        layout.addWidget(self.editor)

        row = QHBoxLayout()
        row.addStretch(1)
        self.btn_cancel = QPushButton("取消")
        self.btn_cancel.clicked.connect(self.reject)
        self.btn_apply = QPushButton("应用修改")
        self.btn_apply.clicked.connect(self.accept)
        row.addWidget(self.btn_cancel)
        row.addWidget(self.btn_apply)
        layout.addLayout(row)

    def content(self) -> str:
        return self.editor.toPlainText().strip()


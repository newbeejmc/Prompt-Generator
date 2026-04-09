from __future__ import annotations

from dataclasses import dataclass

try:
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QDialog, QLabel, QPushButton, QTextEdit, QVBoxLayout, QHBoxLayout
    USING_QT6 = True
except ImportError:
    from PyQt5.QtCore import Qt
    from PyQt5.QtWidgets import QDialog, QLabel, QPushButton, QTextEdit, QVBoxLayout, QHBoxLayout
    USING_QT6 = False


@dataclass
class QuestionItem:
    index: int
    text: str
    default_answer: str


class QuestionWizardDialog(QDialog):
    def __init__(self, items: list[QuestionItem], parent=None) -> None:
        super().__init__(parent)
        self.items = items
        self.answers = [item.default_answer for item in items]
        self.current = 0
        self._build_ui()
        self._render_current()

    def _build_ui(self) -> None:
        self.setWindowTitle("问题补全")
        self.setMinimumSize(760, 360)
        layout = QVBoxLayout(self)

        self.progress_label = QLabel("")
        if USING_QT6:
            self.progress_label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        else:
            self.progress_label.setAlignment(Qt.AlignLeft)
        layout.addWidget(self.progress_label)

        self.question_label = QLabel("")
        self.question_label.setWordWrap(True)
        self.question_label.setStyleSheet("font-size: 15px; font-weight: 600;")
        layout.addWidget(self.question_label)

        answer_title = QLabel("回答（可修改默认回答）")
        layout.addWidget(answer_title)

        self.answer_edit = QTextEdit()
        self.answer_edit.setPlaceholderText("请输入你的回答...")
        layout.addWidget(self.answer_edit)

        btn_row = QHBoxLayout()
        self.btn_prev = QPushButton("上一项")
        self.btn_prev.clicked.connect(self._prev_item)
        btn_row.addWidget(self.btn_prev)
        btn_row.addStretch(1)
        self.btn_skip = QPushButton("跳过")
        self.btn_skip.clicked.connect(self._skip_remaining)
        self.btn_next = QPushButton("下一项")
        self.btn_next.clicked.connect(self._next_item)
        btn_row.addWidget(self.btn_skip)
        btn_row.addWidget(self.btn_next)
        layout.addLayout(btn_row)

    def _render_current(self) -> None:
        total = len(self.items)
        item = self.items[self.current]
        self.progress_label.setText(f"问题 {self.current + 1}/{total}")
        self.question_label.setText(f"{item.index}. {item.text}")
        self.answer_edit.setPlainText(self.answers[self.current] or item.default_answer)
        self.btn_prev.setEnabled(self.current > 0)
        if self.current == total - 1:
            self.btn_next.setText("完成")
        else:
            self.btn_next.setText("下一项")

    def _save_current(self) -> None:
        text = self.answer_edit.toPlainText().strip()
        if not text:
            text = self.items[self.current].default_answer
        self.answers[self.current] = text

    def _next_item(self) -> None:
        self._save_current()
        if self.current >= len(self.items) - 1:
            self.accept()
            return
        self.current += 1
        self._render_current()

    def _prev_item(self) -> None:
        if self.current <= 0:
            return
        self._save_current()
        self.current -= 1
        self._render_current()

    def _skip_remaining(self) -> None:
        self._save_current()
        for i in range(self.current + 1, len(self.items)):
            self.answers[i] = self.items[i].default_answer
        self.accept()

from __future__ import annotations

from pathlib import Path

try:
    from PyQt6.QtGui import QFont
    from PyQt6.QtWidgets import (
        QFileDialog,
        QGridLayout,
        QGroupBox,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QMainWindow,
        QMessageBox,
        QPushButton,
        QComboBox,
        QTextEdit,
        QVBoxLayout,
        QWidget,
    )
except ImportError:
    from PyQt5.QtGui import QFont
    from PyQt5.QtWidgets import (
        QFileDialog,
        QGridLayout,
        QGroupBox,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QMainWindow,
        QMessageBox,
        QPushButton,
        QComboBox,
        QTextEdit,
        QVBoxLayout,
        QWidget,
    )

from prompter_app.models import AppConfig
from prompter_app.services.ai_service import AIService
from prompter_app.services.config_store import ConfigStore
from prompter_app.services.export_service import ExportService
from prompter_app.services.file_reader import FileReader
from prompter_app.services.generation_cache import GenerationCache
from prompter_app.services.question_builder import BuildOptions, QuestionBuilder
from prompter_app.services.skill_manager import SkillManager
from prompter_app.ui.question_doc_editor import QuestionDocEditorDialog


I18N = {
    "zh": {
        "window_title": "Prompter Studio",
        "title": "Prompter Studio",
        "subtitle": "上传需求文档 -> 生成问题树文档 -> 编辑确认 -> 生成稳定最终提示词",
        "group_input": "项目输入与模型配置",
        "label_source_file": "源文件",
        "label_template": "模板",
        "label_language": "语言",
        "label_base_url": "Base URL",
        "label_model": "模型",
        "label_api_key": "API Key",
        "btn_browse": "选择文件",
        "btn_parse": "识别内容",
        "btn_test": "测试连接",
        "btn_gen_questions": "生成问题树文档",
        "btn_gen_final": "生成最终提示词",
        "btn_export": "导出",
        "label_format": "格式",
        "group_source": "源内容",
        "group_question_doc": "问题树文档",
        "group_final_prompt": "最终提示词",
        "ph_file": "选择 TXT/MD/DOC/DOCX 文件",
        "ph_source": "文件识别内容显示在这里",
        "ph_questions": "问题树文档（可在弹窗编辑后回填）",
        "ph_final": "最终提示词",
        "msg_error": "错误",
        "msg_info": "提示",
        "msg_pick_file": "请先选择文件",
        "msg_no_source": "没有可用的需求文本",
        "msg_no_qdoc": "请先生成问题树文档",
        "msg_no_export": "没有可导出的内容",
        "msg_gen_q_fail": "生成问题失败",
        "msg_gen_final_fail": "生成最终提示词失败",
        "msg_export_ok": "导出成功",
        "msg_export_fail": "导出失败",
        "file_dialog_choose": "选择源文件",
        "file_dialog_export": "导出文件",
    },
    "en": {
        "window_title": "Prompter Studio",
        "title": "Prompter Studio",
        "subtitle": "Upload -> Generate question doc -> Edit -> Generate final prompt",
        "group_input": "Project Input & Model Config",
        "label_source_file": "Source File",
        "label_template": "Template",
        "label_language": "Language",
        "label_base_url": "Base URL",
        "label_model": "Model",
        "label_api_key": "API Key",
        "btn_browse": "Choose File",
        "btn_parse": "Parse Content",
        "btn_test": "Test API",
        "btn_gen_questions": "Generate Question Doc",
        "btn_gen_final": "Generate Final Prompt",
        "btn_export": "Export",
        "label_format": "Format",
        "group_source": "Source",
        "group_question_doc": "Question Tree Document",
        "group_final_prompt": "Final Prompt",
        "ph_file": "Choose TXT/MD/DOC/DOCX file",
        "ph_source": "Parsed content appears here",
        "ph_questions": "Question document (editable in popup)",
        "ph_final": "Final prompt",
        "msg_error": "Error",
        "msg_info": "Info",
        "msg_pick_file": "Please choose a file first.",
        "msg_no_source": "No source text available.",
        "msg_no_qdoc": "Please generate the question document first.",
        "msg_no_export": "No content to export.",
        "msg_gen_q_fail": "Failed to generate question doc",
        "msg_gen_final_fail": "Failed to generate final prompt",
        "msg_export_ok": "Exported",
        "msg_export_fail": "Export failed",
        "file_dialog_choose": "Choose source file",
        "file_dialog_export": "Export file",
    },
}


PROVIDER_OPTIONS = [
    {"name": "OpenAI", "base_url": "https://api.openai.com/v1", "models": ["GPT-5.4", "GPT-5.4-Mini", "GPT-5.3-Codex"]},
    {"name": "MiniMax", "base_url": "https://api.minimax.io/v1", "models": ["MiniMax-M2.7", "MiniMax-M2.7-highspeed", "MiniMax-M2.5"]},
    {"name": "MiniMax(chat-legacy)", "base_url": "https://api.minimax.chat/v1", "models": ["MiniMax-M2.7", "MiniMax-M2.7-highspeed", "MiniMax-M2.5"]},
    {"name": "DeepSeek", "base_url": "https://api.deepseek.com/v1", "models": ["deepseek-chat", "deepseek-reasoner"]},
    {"name": "Moonshot", "base_url": "https://api.moonshot.cn/v1", "models": ["kimi-k2.5", "moonshot-v1-128k"]},
    {"name": "Qwen", "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1", "models": ["qwen3-max", "qwen-plus-latest"]},
    {"name": "Custom", "base_url": "", "models": ["gpt-4.1-mini"]},
]


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.root = Path.cwd()
        self.config_store = ConfigStore(self.root)
        self.file_reader = FileReader()
        self.builder = QuestionBuilder()
        self.exporter = ExportService()
        self.cache = GenerationCache(self.root)
        self.skill_manager = SkillManager(self.root)
        self.config = self.config_store.load()
        self.source_text = ""
        self.current_file = ""
        self._building_url_model = False
        self._build_ui()

    def _build_ui(self) -> None:
        self.setWindowTitle("Prompter Studio")
        self.setMinimumSize(1240, 800)

        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)

        self.title = QLabel("Prompter Studio")
        self.title.setFont(QFont("Microsoft YaHei", 16, QFont.Weight.Bold if hasattr(QFont, "Weight") else 75))
        self.subtitle = QLabel("")
        self.subtitle.setStyleSheet("color:#64748b;")
        layout.addWidget(self.title)
        layout.addWidget(self.subtitle)

        self.top_group = QGroupBox("")
        g = QGridLayout(self.top_group)
        g.setHorizontalSpacing(10)
        g.setVerticalSpacing(10)

        self.file_path = QLineEdit()
        self.btn_browse = QPushButton()
        self.btn_browse.clicked.connect(self._choose_file)
        self.btn_parse = QPushButton()
        self.btn_parse.clicked.connect(self._parse_source)

        self.template_box = QComboBox()
        self.template_box.addItems(["前端工程师", "后端工程师", "产品经理", "测试工程师", "架构师", "演讲者"])

        self.language_box = QComboBox()
        self.language_box.addItems(["zh", "en"])
        self.language_box.setCurrentText(self.config.language)
        self.language_box.currentTextChanged.connect(self._on_language_changed)

        self.base_url_box = QComboBox()
        self.base_url_box.setEditable(True)
        self.model_box = QComboBox()
        self.model_box.setEditable(True)
        self._init_provider_controls()

        self.api_key = QLineEdit(self.config.api_key)
        self.api_key.setEchoMode(QLineEdit.EchoMode.Password if hasattr(QLineEdit, "EchoMode") else QLineEdit.Password)
        self.btn_test = QPushButton()
        self.btn_test.clicked.connect(self._test_api)

        self.lbl_source_file = QLabel()
        self.lbl_template = QLabel()
        self.lbl_language = QLabel()
        self.lbl_base_url = QLabel()
        self.lbl_model = QLabel()
        self.lbl_api_key = QLabel()

        g.addWidget(self.lbl_source_file, 0, 0)
        g.addWidget(self.file_path, 0, 1, 1, 5)
        g.addWidget(self.btn_browse, 0, 6)
        g.addWidget(self.btn_parse, 0, 7)

        g.addWidget(self.lbl_template, 1, 0)
        g.addWidget(self.template_box, 1, 1)
        g.addWidget(self.lbl_language, 1, 2)
        g.addWidget(self.language_box, 1, 3)
        g.addWidget(self.lbl_base_url, 1, 4)
        g.addWidget(self.base_url_box, 1, 5, 1, 3)

        g.addWidget(self.lbl_model, 2, 0)
        g.addWidget(self.model_box, 2, 1, 1, 2)
        g.addWidget(self.lbl_api_key, 2, 3)
        g.addWidget(self.api_key, 2, 4, 1, 3)
        g.addWidget(self.btn_test, 2, 7)
        layout.addWidget(self.top_group)

        action_row = QHBoxLayout()
        self.btn_generate_questions = QPushButton()
        self.btn_generate_questions.clicked.connect(self._generate_questions)
        self.btn_generate_final = QPushButton()
        self.btn_generate_final.clicked.connect(self._generate_final_prompt)
        self.output_format = QComboBox()
        self.output_format.addItems(["md", "txt", "doc", "docx"])
        self.btn_export = QPushButton()
        self.btn_export.clicked.connect(self._export_output)
        self.lbl_format = QLabel()
        action_row.addWidget(self.btn_generate_questions)
        action_row.addWidget(self.btn_generate_final)
        action_row.addStretch(1)
        action_row.addWidget(self.lbl_format)
        action_row.addWidget(self.output_format)
        action_row.addWidget(self.btn_export)
        layout.addLayout(action_row)

        views = QHBoxLayout()
        views.setSpacing(12)

        self.left_card = QGroupBox("")
        lv = QVBoxLayout(self.left_card)
        self.source_view = QTextEdit()
        lv.addWidget(self.source_view)

        self.mid_card = QGroupBox("")
        mv = QVBoxLayout(self.mid_card)
        self.questions_view = QTextEdit()
        mv.addWidget(self.questions_view)

        self.right_card = QGroupBox("")
        rv = QVBoxLayout(self.right_card)
        self.final_view = QTextEdit()
        rv.addWidget(self.final_view)

        views.addWidget(self.left_card, 1)
        views.addWidget(self.mid_card, 1)
        views.addWidget(self.right_card, 1)
        layout.addLayout(views)

        self.setCentralWidget(root)
        self._apply_theme()
        self._apply_language(self.language_box.currentText())

    def _apply_theme(self) -> None:
        self.setStyleSheet(
            """
            QWidget { background: #f4f7fb; color:#0f172a; font-family: 'Microsoft YaHei'; font-size: 13px; }
            QGroupBox {
                border: 1px solid #dbe5f0;
                border-radius: 14px;
                margin-top: 10px;
                padding: 12px;
                background: #ffffff;
                font-weight: 600;
            }
            QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 4px; color:#334155; }
            QLineEdit, QComboBox, QTextEdit {
                border: 1px solid #cbd5e1;
                border-radius: 10px;
                padding: 8px;
                background: #ffffff;
            }
            QLineEdit:focus, QComboBox:focus, QTextEdit:focus { border: 1px solid #2563eb; }
            QPushButton {
                border: none;
                border-radius: 10px;
                background: #2563eb;
                color: white;
                padding: 8px 14px;
                font-weight: 600;
            }
            QPushButton:hover { background: #1d4ed8; }
            """
        )

    def _on_language_changed(self, language: str) -> None:
        self.config.language = language
        self._save_config()
        self._apply_language(language)

    def _apply_language(self, language: str) -> None:
        t = I18N.get(language, I18N["zh"])
        self.setWindowTitle(t["window_title"])
        self.title.setText(t["title"])
        self.subtitle.setText(t["subtitle"])
        self.top_group.setTitle(t["group_input"])
        self.lbl_source_file.setText(t["label_source_file"])
        self.lbl_template.setText(t["label_template"])
        self.lbl_language.setText(t["label_language"])
        self.lbl_base_url.setText(t["label_base_url"])
        self.lbl_model.setText(t["label_model"])
        self.lbl_api_key.setText(t["label_api_key"])
        self.btn_browse.setText(t["btn_browse"])
        self.btn_parse.setText(t["btn_parse"])
        self.btn_test.setText(t["btn_test"])
        self.btn_generate_questions.setText(t["btn_gen_questions"])
        self.btn_generate_final.setText(t["btn_gen_final"])
        self.btn_export.setText(t["btn_export"])
        self.lbl_format.setText(t["label_format"])
        self.left_card.setTitle(t["group_source"])
        self.mid_card.setTitle(t["group_question_doc"])
        self.right_card.setTitle(t["group_final_prompt"])
        self.file_path.setPlaceholderText(t["ph_file"])
        self.source_view.setPlaceholderText(t["ph_source"])
        self.questions_view.setPlaceholderText(t["ph_questions"])
        self.final_view.setPlaceholderText(t["ph_final"])

    def _init_provider_controls(self) -> None:
        self._building_url_model = True
        self.base_url_box.clear()
        for provider in PROVIDER_OPTIONS:
            label = provider["name"]
            url = provider["base_url"]
            self.base_url_box.addItem(f"{label} | {url}" if url else label, userData=provider)

        if self.config.base_url.strip():
            self.base_url_box.setCurrentText(self.config.base_url.strip())
        else:
            self.base_url_box.setCurrentIndex(0)

        self.base_url_box.currentTextChanged.connect(self._on_base_url_changed)
        self._refresh_models_for_url(self.base_url_box.currentText(), preferred_model=self.config.model)
        self._building_url_model = False

    def _normalize_url(self, value: str) -> str:
        return value.strip().rstrip("/").lower()

    def _detect_provider_by_url(self, url_text: str) -> dict | None:
        normalized = self._normalize_url(url_text.split("|", 1)[1].strip() if "|" in url_text else url_text)
        for provider in PROVIDER_OPTIONS:
            p = self._normalize_url(provider["base_url"])
            if p and p == normalized:
                return provider
        return None

    def _effective_base_url(self) -> str:
        text = self.base_url_box.currentText().strip()
        return text.split("|", 1)[1].strip() if "|" in text else text

    def _refresh_models_for_url(self, url_text: str, preferred_model: str | None) -> None:
        provider = self._detect_provider_by_url(url_text)
        models = provider["models"] if provider else ["gpt-4.1-mini", "deepseek-chat"]
        self.model_box.blockSignals(True)
        self.model_box.clear()
        self.model_box.addItems(models)
        if preferred_model:
            if self.model_box.findText(preferred_model) == -1:
                self.model_box.addItem(preferred_model)
            self.model_box.setCurrentText(preferred_model)
        self.model_box.blockSignals(False)

    def _on_base_url_changed(self, url_text: str) -> None:
        if self._building_url_model:
            return
        self._refresh_models_for_url(url_text, preferred_model=None)
        self._save_config()

    def _save_config(self) -> None:
        self.config_store.save(
            AppConfig(
                base_url=self._effective_base_url(),
                model=self.model_box.currentText().strip(),
                api_key=self.api_key.text().strip(),
                language=self.language_box.currentText(),
            )
        )

    def _current_ai(self) -> AIService:
        self._save_config()
        return AIService(self._effective_base_url(), self.api_key.text().strip(), self.model_box.currentText().strip())

    def _choose_file(self) -> None:
        t = I18N.get(self.language_box.currentText(), I18N["zh"])
        path, _ = QFileDialog.getOpenFileName(self, t["file_dialog_choose"], str(self.root), "Supported Files (*.txt *.md *.doc *.docx)")
        if path:
            self.file_path.setText(path)
            self.current_file = path

    def _parse_source(self) -> None:
        t = I18N.get(self.language_box.currentText(), I18N["zh"])
        path = self.file_path.text().strip()
        if not path:
            return self._show_error(t["msg_pick_file"])
        try:
            self.source_text = self.file_reader.read_text(path)
            self.source_view.setPlainText(self.source_text)
            self.current_file = path
        except Exception as exc:
            self._show_error(str(exc))

    def _test_api(self) -> None:
        ok, msg = self._current_ai().test_connection()
        self._show_info(msg) if ok else self._show_error(msg)

    def _generate_questions(self) -> None:
        t = I18N.get(self.language_box.currentText(), I18N["zh"])
        if not self.source_text.strip():
            self.source_text = self.source_view.toPlainText().strip()
        if not self.source_text:
            return self._show_error(t["msg_no_source"])

        selection = self.skill_manager.resolve(self.template_box.currentText())
        options = BuildOptions(
            language=self.language_box.currentText(),
            template=self.template_box.currentText(),
            skill_context=selection.skill_context,
            skill_hash=selection.skill_hash,
        )
        ai = self._current_ai()
        base = f"{options.language}|{options.template}|{options.skill_hash}|{self.cache.normalize(self.source_text)}"
        key = self.cache.make_key(base)
        cached = self.cache.get("questions", key) or self.cache.get_similar("questions", self.cache.normalize(base), threshold=0.9)
        try:
            doc = cached if cached else self.builder.build_questions(self.source_text, options, ai)
            if not cached:
                self.cache.put("questions", key, self.cache.normalize(base), doc)
            doc = self._inject_answer_slots(doc)
            editor = QuestionDocEditorDialog(doc, self)
            editor.setModal(True)
            editor.raise_()
            editor.activateWindow()
            accepted = editor.exec_() if hasattr(editor, "exec_") else editor.exec()
            self.questions_view.setPlainText(editor.content() if accepted else doc)
        except Exception as exc:
            self._show_error(f"{t['msg_gen_q_fail']}: {exc}")

    def _inject_answer_slots(self, doc: str) -> str:
        lines = doc.splitlines()
        out: list[str] = []
        i = 0
        while i < len(lines):
            line = lines[i]
            out.append(line)
            stripped = line.strip()
            is_question = stripped.lower().startswith("q:") or stripped.lower().startswith("q：")
            if is_question:
                # Skip insertion if next non-empty line is already an answer slot.
                j = i + 1
                while j < len(lines) and not lines[j].strip():
                    j += 1
                next_line = lines[j].strip() if j < len(lines) else ""
                if j >= len(lines) or (not next_line.startswith("A:") and not next_line.startswith("【A:】")):
                    out.append("A:")
                    out.append("")
            i += 1
        return "\n".join(out).strip()

    def _generate_final_prompt(self) -> None:
        t = I18N.get(self.language_box.currentText(), I18N["zh"])
        if not self.source_text.strip():
            self.source_text = self.source_view.toPlainText().strip()
        qdoc = self.questions_view.toPlainText().strip()
        if not self.source_text:
            return self._show_error(t["msg_no_source"])
        if not qdoc:
            return self._show_error(t["msg_no_qdoc"])

        selection = self.skill_manager.resolve(self.template_box.currentText())
        options = BuildOptions(
            language=self.language_box.currentText(),
            template=self.template_box.currentText(),
            skill_context=selection.skill_context,
            skill_hash=selection.skill_hash,
        )
        ai = self._current_ai()
        base = (
            f"{options.language}|{options.template}|{options.skill_hash}|"
            f"{self.cache.normalize(self.source_text)}|{self.cache.normalize(qdoc)}"
        )
        key = self.cache.make_key(base)
        cached = self.cache.get("final_prompt", key) or self.cache.get_similar("final_prompt", self.cache.normalize(base), threshold=0.9)
        try:
            final_prompt = cached if cached else self.builder.build_final_prompt(self.source_text, qdoc, options, ai)
            if not cached:
                self.cache.put("final_prompt", key, self.cache.normalize(base), final_prompt)
            self.final_view.setPlainText(final_prompt)
        except Exception as exc:
            self._show_error(f"{t['msg_gen_final_fail']}: {exc}")

    def _export_output(self) -> None:
        t = I18N.get(self.language_box.currentText(), I18N["zh"])
        content = self.final_view.toPlainText().strip()
        if not content:
            return self._show_error(t["msg_no_export"])
        fmt = self.output_format.currentText()
        path, _ = QFileDialog.getSaveFileName(self, t["file_dialog_export"], str(self.root / f"prompter_output.{fmt}"), f"*.{fmt}")
        if not path:
            return
        if not path.lower().endswith(f".{fmt}"):
            path = f"{path}.{fmt}"
        try:
            self.exporter.export(path, content, fmt)
            self._show_info(f"{t['msg_export_ok']}: {path}")
        except Exception as exc:
            self._show_error(f"{t['msg_export_fail']}: {exc}")

    def _show_error(self, message: str) -> None:
        t = I18N.get(self.language_box.currentText(), I18N["zh"])
        QMessageBox.critical(self, t["msg_error"], message)

    def _show_info(self, message: str) -> None:
        t = I18N.get(self.language_box.currentText(), I18N["zh"])
        QMessageBox.information(self, t["msg_info"], message)

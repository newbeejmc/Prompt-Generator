try:
    from PyQt6.QtWidgets import QApplication
except ImportError:
    from PyQt5.QtWidgets import QApplication

from prompter_app.ui.main_window import MainWindow


def main() -> None:
    app = QApplication([])
    window = MainWindow()
    window.show()
    if hasattr(app, "exec"):
        app.exec()
    else:
        app.exec_()


if __name__ == "__main__":
    main()

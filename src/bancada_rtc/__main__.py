"""Desktop application entry point."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from bancada_rtc.bootstrap import build_main_window


def main() -> int:
    application = QApplication(sys.argv)
    application.setOrganizationName("BancadaRTC")
    application.setApplicationName("BancadaRTC")
    window = build_main_window()
    window.show()
    return application.exec()


if __name__ == "__main__":
    raise SystemExit(main())

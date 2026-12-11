"""Asynchronous lifecycle management for Java engine processes started by this app."""

from __future__ import annotations

import socket
from urllib.parse import urlsplit

from PySide6.QtCore import QObject, QProcess, Signal

from bancada_rtc.configuration import EngineSettings


class EngineProcessManager(QObject):
    process_output = Signal(str, str)
    process_finished = Signal(str, int, QProcess.ExitStatus)
    process_error = Signal(str, str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._processes: dict[str, QProcess] = {}

    def start(self, engine_name: str, settings: EngineSettings) -> bool:
        if not settings.java_executable or not settings.jar_path:
            self.process_error.emit(engine_name, "Java e JAR precisam estar configurados.")
            return False
        if not settings.java_executable.is_file() or not settings.jar_path.is_file():
            self.process_error.emit(engine_name, "O executável Java ou o JAR não foi encontrado.")
            return False
        current = self._processes.get(engine_name)
        if current and current.state() != QProcess.ProcessState.NotRunning:
            return True

        process = QProcess(self)
        if settings.working_directory:
            process.setWorkingDirectory(str(settings.working_directory))
        process.setProgram(str(settings.java_executable))
        process.setArguments(["-jar", str(settings.jar_path), "--spring.profiles.active=offline"])
        process.readyReadStandardOutput.connect(
            lambda name=engine_name, proc=process: self.process_output.emit(
                name, bytes(proc.readAllStandardOutput()).decode(errors="replace")
            )
        )
        process.readyReadStandardError.connect(
            lambda name=engine_name, proc=process: self.process_output.emit(
                name, bytes(proc.readAllStandardError()).decode(errors="replace")
            )
        )
        process.finished.connect(
            lambda code, status, name=engine_name: self.process_finished.emit(name, code, status)
        )
        process.errorOccurred.connect(
            lambda error, name=engine_name: self.process_error.emit(name, error.name)
        )
        self._processes[engine_name] = process
        process.start()
        return True

    def start_configured(self, engine_name: str, settings: EngineSettings) -> bool:
        """Start a configured offline engine only when its local port is not listening."""
        if not settings.base_url or not settings.java_executable or not settings.jar_path:
            return False
        if self._endpoint_is_listening(settings.base_url):
            return True
        return self.start(engine_name, settings)

    def stop_owned_processes(self) -> None:
        for process in self._processes.values():
            if process.state() != QProcess.ProcessState.NotRunning:
                process.terminate()
                if not process.waitForFinished(3000):
                    process.kill()
                    process.waitForFinished(1000)

    @staticmethod
    def _endpoint_is_listening(base_url: str) -> bool:
        parsed = urlsplit(base_url)
        if not parsed.hostname:
            return False
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        try:
            with socket.create_connection((parsed.hostname, port), timeout=0.15):
                return True
        except OSError:
            return False

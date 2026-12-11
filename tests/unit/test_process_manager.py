import socket

from PySide6.QtCore import QProcess

import bancada_rtc.infrastructure.engines.process_manager as process_manager_module
from bancada_rtc.configuration import EngineSettings
from bancada_rtc.infrastructure.engines.process_manager import EngineProcessManager


class FakeSignal:
    def connect(self, _callback) -> None:
        pass


class FakeProcess:
    ProcessState = QProcess.ProcessState

    def __init__(self, _parent=None) -> None:
        self.readyReadStandardOutput = FakeSignal()
        self.readyReadStandardError = FakeSignal()
        self.finished = FakeSignal()
        self.errorOccurred = FakeSignal()
        self.arguments = []
        self.program = None
        self.working_directory = None
        self._state = self.ProcessState.NotRunning
        self.terminated = False

    def setWorkingDirectory(self, path) -> None:
        self.working_directory = path

    def setProgram(self, path) -> None:
        self.program = path

    def setArguments(self, arguments) -> None:
        self.arguments = arguments

    def start(self) -> None:
        self._state = self.ProcessState.Running

    def state(self):
        return self._state

    def terminate(self) -> None:
        self.terminated = True
        self._state = self.ProcessState.NotRunning

    def waitForFinished(self, _timeout) -> bool:
        return True


def test_start_configured_reuses_an_already_listening_local_endpoint(tmp_path) -> None:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        port = listener.getsockname()[1]
        java = tmp_path / "java.exe"
        jar = tmp_path / "engine.jar"
        java.touch()
        jar.touch()
        settings = EngineSettings(f"http://127.0.0.1:{port}/api", java, jar, tmp_path)
        manager = EngineProcessManager()

        assert manager.start_configured("test engine", settings) is True
        assert manager._processes == {}


def test_start_uses_offline_profile_and_stop_terminates_only_owned_processes(
    monkeypatch, tmp_path
) -> None:
    java = tmp_path / "java.exe"
    jar = tmp_path / "engine.jar"
    java.touch()
    jar.touch()
    settings = EngineSettings("http://localhost:54321/api", java, jar, tmp_path)
    monkeypatch.setattr(process_manager_module, "QProcess", FakeProcess)
    manager = EngineProcessManager()

    assert manager.start("owned engine", settings) is True
    process = manager._processes["owned engine"]
    assert process.program == str(java)
    assert process.arguments == ["-jar", str(jar), "--spring.profiles.active=offline"]

    manager.stop_owned_processes()

    assert process.terminated is True
    assert process.state() == QProcess.ProcessState.NotRunning

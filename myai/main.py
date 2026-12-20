"""NovaMind standalone Windows desktop application entry point."""

from __future__ import annotations

import io
import socket
import sys
import threading
import time
import traceback

# Windowed PyInstaller builds (`console=False`) set sys.stdout / sys.stderr to None.
# Provide safe no-op streams before importing uvicorn / logging libraries.
if sys.stdout is None:
    sys.stdout = io.StringIO()
if sys.stderr is None:
    sys.stderr = io.StringIO()

import httpx
import uvicorn
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from myai.api.server import create_app
from myai.config import (
    API_BASE_URL,
    API_HOST,
    API_PORT,
    APP_ICON_PATH,
    APP_NAME,
    APP_TAGLINE,
    LOG_FILE_PATH,
    ensure_data_dir,
)
from myai.core.logger import setup_logging
from myai.core.ollama_manager import ensure_ollama_ready
from myai.core.single_instance import SingleInstanceGuard

logger = setup_logging()


def _is_port_in_use(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((host, port)) == 0


def _start_backend_thread() -> tuple[uvicorn.Server | None, threading.Thread | None]:
    if _is_port_in_use(API_HOST, API_PORT):
        logger.info("Local backend already listening on %s:%s", API_HOST, API_PORT)
        return None, None
    app = create_app()
    config = uvicorn.Config(
        app,
        host=API_HOST,
        port=API_PORT,
        log_level="warning",
        access_log=False,
        log_config=None,  # Prevent uvicorn from probing tty formatters in windowed mode.
    )
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, name="novamind-backend", daemon=True)
    thread.start()
    return server, thread


def _wait_for_backend(timeout: float = 12.0) -> bool:
    deadline = time.monotonic() + timeout
    with httpx.Client(trust_env=False, timeout=1.0) as client:
        while time.monotonic() < deadline:
            try:
                res = client.get(f"{API_BASE_URL}/api/health")
                if res.status_code == 200:
                    return True
            except httpx.HTTPError:
                pass
            time.sleep(0.15)
    return False


def _install_exception_hook(qt_app: QApplication) -> None:
    def _handle(exc_type, exc_value, exc_tb) -> None:
        details = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        logger.error("Unhandled exception:\n%s", details)
        QMessageBox.critical(
            None,
            f"{APP_NAME} — Unexpected Error",
            f"An unexpected error occurred:\n\n{exc_value}\n\n"
            f"Details were saved to:\n{LOG_FILE_PATH}",
        )

    sys.excepthook = _handle


def main() -> int:
    ensure_data_dir()
    logger.info("Starting %s (%s)", APP_NAME, APP_TAGLINE)

    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    qt_app = QApplication(sys.argv)
    qt_app.setApplicationName(APP_NAME)
    qt_app.setOrganizationName(APP_NAME)
    if APP_ICON_PATH.exists():
        qt_app.setWindowIcon(QIcon(str(APP_ICON_PATH)))

    _install_exception_hook(qt_app)

    guard = SingleInstanceGuard()
    if not guard.try_acquire():
        logger.info("Another NovaMind instance is already running; focusing existing window.")
        return 0

    server, thread = _start_backend_thread()
    if not _wait_for_backend():
        logger.error("Local backend failed to start on %s", API_BASE_URL)
        QMessageBox.critical(
            None,
            f"{APP_NAME} — Startup Error",
            f"NovaMind could not start its local service on {API_BASE_URL}.\n\n"
            f"Check the log file for details:\n{LOG_FILE_PATH}",
        )
        guard.release()
        return 1

    from myai.ui.main_window import MainWindow

    window = MainWindow()

    def _activate_window() -> None:
        window.showNormal()
        window.raise_()
        window.activateWindow()

    # Re-bind activation callback to bring this window to the front on second launch.
    if guard._server is not None:
        guard._server.newConnection.disconnect()

        def _on_second_launch() -> None:
            while guard._server and guard._server.hasPendingConnections():
                conn = guard._server.nextPendingConnection()
                if conn is not None:
                    conn.readAll()
                    conn.close()
            _activate_window()

        guard._server.newConnection.connect(_on_second_launch)

    window.show()

    def _check_ollama_background() -> None:
        try:
            settings = window._settings or {}
            ollama_url = settings.get("ollama_url", "http://localhost:11434")
            target_model = settings.get("model", "qwen3:4b")
            report = ensure_ollama_ready(ollama_url=ollama_url, target_model=target_model)
            logger.info(
                "Ollama startup check: installed=%s running=%s started=%s model_ok=%s",
                report.installed,
                report.running,
                report.started_by_app,
                report.target_model_installed,
            )

            def _apply_report() -> None:
                window.refresh_status()
                if not report.running or not report.target_model_installed:
                    window.chat_view.show_error(report.message.replace("\n\n", "  "))
                    QMessageBox.information(
                        window,
                        f"{APP_NAME} — Local AI Setup",
                        report.message,
                    )

            QTimer.singleShot(0, _apply_report)
        except Exception as exc:
            logger.exception("Ollama startup check failed: %s", exc)

    threading.Thread(
        target=_check_ollama_background,
        name="novamind-ollama-check",
        daemon=True,
    ).start()

    try:
        return qt_app.exec()
    finally:
        logger.info("Shutting down %s gracefully.", APP_NAME)
        if server is not None:
            server.should_exit = True
        if thread is not None:
            thread.join(timeout=2.0)
        guard.release()


if __name__ == "__main__":
    raise SystemExit(main())

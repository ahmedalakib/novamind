"""Single-instance desktop lock using Qt local IPC."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtNetwork import QLocalServer, QLocalSocket

_SERVER_NAME = "NovaMind_SingleInstance_IPC"


class SingleInstanceGuard:
    """Prevents multiple NovaMind windows from launching simultaneously."""

    def __init__(self, server_name: str = _SERVER_NAME) -> None:
        self.server_name = server_name
        self._server: QLocalServer | None = None

    def try_acquire(self, on_activate: Callable[[], None] | None = None) -> bool:
        """Return True if this process owns the instance lock, False if already running."""
        probe = QLocalSocket()
        probe.connectToServer(self.server_name)
        if probe.waitForConnected(250):
            probe.write(b"ACTIVATE")
            probe.waitForBytesWritten(250)
            probe.disconnectFromServer()
            return False

        # Clean up any stale socket left by an abnormal termination.
        QLocalServer.removeServer(self.server_name)
        server = QLocalServer()
        if not server.listen(self.server_name):
            return False

        if on_activate is not None:
            def _handle_connection() -> None:
                while server.hasPendingConnections():
                    conn = server.nextPendingConnection()
                    if conn is not None:
                        conn.readAll()
                        conn.close()
                on_activate()

            server.newConnection.connect(_handle_connection)

        self._server = server
        return True

    def release(self) -> None:
        if self._server is not None:
            self._server.close()
            QLocalServer.removeServer(self.server_name)
            self._server = None

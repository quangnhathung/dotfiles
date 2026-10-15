"""Exercise the local IPC handoff without GTK or an X server."""
from contextlib import redirect_stdout
import io
from pathlib import Path
import runpy
import socket
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

CLIENT = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'local/.local/bin/radial-menu-toggle'))


class ClientTests(unittest.TestCase):
    def request(self, args, expected, response, delay=0, unlink=False):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'radial-menu.sock'
            server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            server.bind(str(path))
            server.listen(1)
            server.settimeout(2)
            commands = []

            def serve():
                connection, _ = server.accept()
                with connection:
                    commands.append(connection.recv(1))
                    time.sleep(delay)
                    connection.sendall(response)
                server.close()
                if unlink:
                    time.sleep(0.02)
                    path.unlink()

            worker = threading.Thread(target=serve, daemon=True)
            worker.start()
            started = time.monotonic()
            output = io.StringIO()
            try:
                with patch.dict(CLIENT['os'].environ, XDG_RUNTIME_DIR=directory):
                    with patch.object(CLIENT['sys'], 'argv', ['radial-menu-toggle', *args]):
                        with redirect_stdout(output):
                            result = CLIENT['main']()
                self.assertEqual(result, 0)
                self.assertGreaterEqual(time.monotonic() - started, delay)
            finally:
                worker.join(timeout=2)
                server.close()
            self.assertEqual(commands, [expected])
            self.assertFalse(worker.is_alive())
            if unlink:
                self.assertFalse(path.exists())
            return output.getvalue()

    def test_sxhkd_waits_for_focus_handoff(self):
        self.request(['--sxhkd'], b'S', b'OK\n', delay=0.04)

    def test_status_does_not_toggle(self):
        self.assertIn('ready', self.request(['--status'], b'P', b'READY\n'))

    def test_stop_waits_for_socket_cleanup(self):
        self.request(['--stop'], b'Q', b'OK\n', unlink=True)

    def test_stop_missing_daemon_does_not_start_a_process(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(CLIENT['os'].environ, XDG_RUNTIME_DIR=directory):
                with patch.object(CLIENT['sys'], 'argv', ['radial-menu-toggle', '--stop']):
                    self.assertEqual(CLIENT['main'](), 0)


if __name__ == '__main__':
    unittest.main()

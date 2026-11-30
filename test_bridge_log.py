import logging
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from bridge_log import redact

BASE = Path(__file__).resolve().parent


class BridgeLogTest(unittest.TestCase):
    def test_redacts_credentials_without_removing_request_details(self):
        line = (
            'INFO httpx HTTP Request: POST https://api.telegram.org/bot123:fake-token/sendMessage '
            'https://api.telegram.org/bot456%3Afake_token/getMe '
            'https://graph.instagram.com/me?fields=id&access_token=fake%2Btoken&limit=1 "HTTP/1.1 200 OK"\n'
        )
        self.assertEqual(
            redact(line),
            'INFO httpx HTTP Request: POST https://api.telegram.org/bot[REDACTED]/sendMessage '
            'https://api.telegram.org/bot[REDACTED]/getMe '
            'https://graph.instagram.com/me?fields=id&access_token=[REDACTED]&limit=1 "HTTP/1.1 200 OK"\n',
        )
        self.assertEqual(redact("heartbeat: HTTP 200\n"), "heartbeat: HTTP 200\n")

    def test_pipeline_redacts_stderr_and_preserves_failure(self):
        result = subprocess.run(
            [
                "bash", "-e", "-o", "pipefail", "-c",
                'bash -c \'echo "erro access_token=fake" >&2; exit 7\' 2>&1 | "$1" -u bridge_log.py',
                "test", sys.executable,
            ],
            cwd=BASE,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 7)
        self.assertEqual(result.stdout, "erro access_token=[REDACTED]\n")
        self.assertEqual(result.stderr, "")

    def test_bootstrap_quiets_http_loggers_before_running_the_app(self):
        loggers = [logging.getLogger(name) for name in ("httpx", "httpcore")]
        levels = [logger.level for logger in loggers]
        for logger, level in zip(loggers, levels):
            self.addCleanup(logger.setLevel, level)
            logger.setLevel(logging.NOTSET)

        def check_levels(*args, **kwargs):
            for logger in loggers:
                self.assertFalse(logger.isEnabledFor(logging.INFO))
                self.assertTrue(logger.isEnabledFor(logging.WARNING))

        cwd = Path.cwd()
        with tempfile.TemporaryDirectory() as path:
            env_file = Path(path) / "app.env"
            env_file.touch()
            uvicorn = Mock()
            uvicorn.run.side_effect = check_levels
            with (
                patch.dict(os.environ, {"APP_ENV_FILE": str(env_file), "APP_REPO": path}),
                patch.dict(sys.modules, {"uvicorn": uvicorn}),
                patch.object(sys, "path", sys.path.copy()),
            ):
                try:
                    runpy.run_path(str(BASE / "bridge_app.py"))
                finally:
                    os.chdir(cwd)
            uvicorn.run.assert_called_once()


if __name__ == "__main__":
    unittest.main()

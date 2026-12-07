import os
import runpy
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from textwrap import dedent
from unittest import TestCase
from unittest.mock import MagicMock, patch

BASE = Path(__file__).resolve().parent
WORKFLOW = BASE / ".github" / "workflows" / "bridge.yml"


class BridgeRenderTest(TestCase):
    def test_exige_http_200_e_booleano_true_sem_exibir_a_resposta(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        probe = dedent(workflow.split("<<'PY'\n", 1)[1].split("\n          PY", 1)[0])
        with TemporaryDirectory() as workdir, patch("urllib.request.urlopen") as urlopen:
            probe_path = Path(workdir) / "render_health.py"
            probe_path.write_text(probe, encoding="utf-8")
            response = MagicMock()
            urlopen.return_value.__enter__.return_value = response
            for status, body, expected in [
                (200, b'{"scheduler": true}', 0),
                (200, b'{"scheduler": false}', 1),
                (200, b'{"scheduler": "true"}', 1),
                (200, b'{"scheduler": 1}', 1),
                (200, b"{}", 1),
                (200, b"unexpected body", 1),
                (503, b'{"scheduler": true}', 1),
            ]:
                with self.subTest(status=status, body=body):
                    response.status = status
                    response.read.return_value = body
                    with self.assertRaises(SystemExit) as result:
                        runpy.run_path(str(probe_path))
                    self.assertEqual(result.exception.code, expected)
            urlopen.side_effect = TimeoutError
            with self.assertRaises(SystemExit) as result:
                runpy.run_path(str(probe_path))
            self.assertEqual(result.exception.code, 1)

    def test_render_ativo_pula_todos_os_passos_apos_a_sondagem(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        first, *remaining = workflow.split("\n      - name: ")[1:]
        self.assertIn("id: render", first)
        self.assertIn("for attempt in 1 2 3", first)
        self.assertGreaterEqual(len(remaining), 7)
        for step in remaining:
            self.assertIn("if: steps.render.outputs.active == 'false'", step)

    def test_bridge_encerra_app_com_sigterm_quando_render_retorna(self):
        with TemporaryDirectory() as workdir:
            result = subprocess.run(
                [
                    "bash",
                    "-c",
                    """
                        python() {
                          case "$1" in
                            probe)
                              if [ -f readiness-checked ]; then return 0; fi
                              touch readiness-checked
                              return 1 ;;
                            bridge_app.py)
                              trap 'touch app-stopped; exit 0' TERM
                              touch app-started
                              while :; do /bin/sleep 0.01; done ;;
                          esac
                        }
                        sleep() { /bin/sleep 0.02; }
                        curl() {
                          while [ ! -f app-started ]; do /bin/sleep 0.01; done
                        }
                        export -f python sleep curl
                        exec bash "$1"
                        """,
                    "test",
                    str(BASE / "bridge.sh"),
                ],
                cwd=workdir,
                env={
                    **os.environ,
                    "RENDER_HEALTH_PROBE": "probe",
                    "BRIDGE_WA": "0",
                    "TEST_CHANNEL": "",
                },
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("encerrando contingência", result.stdout)
            self.assertTrue((Path(workdir) / "app-stopped").exists())

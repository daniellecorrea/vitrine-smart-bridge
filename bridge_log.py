"""Oculta credenciais em URLs antes de enviar a saída ao GitHub Actions."""

import re
import sys

TELEGRAM_TOKEN = re.compile(r"(\bbot)\d+(?::|%3a)[a-z0-9_-]+", re.IGNORECASE)
ACCESS_TOKEN = re.compile(r"""(\baccess_token=)[^\s&"'#<>]+""", re.IGNORECASE)


def redact(line: str) -> str:
    line = TELEGRAM_TOKEN.sub(r"\g<1>[REDACTED]", line)
    return ACCESS_TOKEN.sub(r"\g<1>[REDACTED]", line)


if __name__ == "__main__":
    for line in sys.stdin:
        sys.stdout.write(redact(line))

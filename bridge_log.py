"""Oculta credenciais antes de enviar a saída ao GitHub Actions."""

import re
import sys

TELEGRAM_TOKEN = re.compile(r"(\bbot)\d+(?::|%3a)[a-z0-9_-]+", re.IGNORECASE)
BARE_TELEGRAM_TOKEN = re.compile(r"(?<!\d)\d{5,15}(?::|%3a)[a-z0-9_-]{35}(?![a-z0-9_-])", re.IGNORECASE)
URL_SECRET = re.compile(
    r"""(\b(?:access_token|api[_-]?key|password)=)[^\s&"'#<>]+""", re.IGNORECASE
)
POSTGRES_PASSWORD = re.compile(
    r"""(\bpostgres(?:ql)?(?:\+[\w-]+)?://[^:/@\s]+:)[^@\s"'<>]+(@)""", re.IGNORECASE
)
AUTHORIZATION = re.compile(
    r"""(\bAuthorization['"]?\s*[:=]\s*['"]?(?:Bearer|Basic)\s+)[\w.~+/\-=]+""",
    re.IGNORECASE,
)


def redact(line: str) -> str:
    line = TELEGRAM_TOKEN.sub(r"\g<1>[REDACTED]", line)
    line = BARE_TELEGRAM_TOKEN.sub("[REDACTED]", line)
    line = URL_SECRET.sub(r"\g<1>[REDACTED]", line)
    line = POSTGRES_PASSWORD.sub(r"\g<1>[REDACTED]\g<2>", line)
    return AUTHORIZATION.sub(r"\g<1>[REDACTED]", line)


if __name__ == "__main__":
    for line in sys.stdin:
        sys.stdout.write(redact(line))

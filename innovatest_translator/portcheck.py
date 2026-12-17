"""portcheck.py: does an HTTPS address answer? `python -m innovatest_translator.portcheck <url>` (innot-start.cmd's check
on the tester, where Windows has no curl.exe). Any HTTP status is an answer (the session's page may answer 403 to a
request without its code); no answer is a connection refused or a timeout. The certificate is not checked: innot's
session has its own, and this only asks whether something answers. Exit 0 on an answer, 1 otherwise.
"""
from __future__ import annotations

import ssl
import sys
import urllib.error
import urllib.request


def answers(url: str, timeout: float = 5.0) -> tuple[bool, str]:
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    try:
        with urllib.request.urlopen(url, context=ctx, timeout=timeout) as r:
            return True, f"HTTP {r.status}"
    except urllib.error.HTTPError as e:
        return True, f"HTTP {e.code}"
    except (urllib.error.URLError, OSError) as e:
        reason = getattr(e, "reason", e)
        return False, f"{type(reason).__name__}: {reason}"


def main(argv: list[str] | None = None) -> int:
    url = (argv if argv is not None else sys.argv[1:])[0]
    ok, what = answers(url)
    print(f"{url}: {'answers' if ok else 'no answer'} ({what})")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

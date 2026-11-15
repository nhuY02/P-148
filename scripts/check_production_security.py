"""Read-only HTTP smoke checks. No login credentials or external dependencies."""
import argparse
import sys
from urllib.error import HTTPError, URLError
from urllib.request import urlopen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frontend-url", required=True)
    parser.add_argument("--backend-url", required=True)
    args = parser.parse_args()
    failures = []

    def check(base, path, expected):
        url = base.rstrip("/") + path
        try:
            try:
                response = urlopen(url, timeout=15)
            except HTTPError as error:
                response = error
            with response:
                code, headers = response.status, response.headers
            problems = []
            if code != expected:
                problems.append(f"HTTP {code}, expected {expected}")
            for key, value in {
                "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
                "Referrer-Policy": "strict-origin-when-cross-origin",
                "Strict-Transport-Security": "max-age=31536000",
            }.items():
                if headers.get(key) != value:
                    problems.append(f"{key} missing/unexpected")
            if "frame-ancestors 'none'" not in headers.get("Content-Security-Policy", ""):
                problems.append("CSP frame-ancestors missing")
            if "geolocation=(self)" not in headers.get("Permissions-Policy", ""):
                problems.append("same-origin geolocation missing")
            if problems:
                failures.append(url)
            print(f"{'FAIL' if problems else 'PASS'} {url}: " + ("; ".join(problems) or str(code)))
        except (URLError, TimeoutError, OSError) as error:
            failures.append(url)
            print(f"FAIL {url}: {type(error).__name__}")

    check(args.frontend_url, "/", 200)
    for path, status in [("/health", 200), ("/docs", 404), ("/redoc", 404),
                         ("/openapi.json", 404), ("/api/v1/auth/me", 401)]:
        check(args.backend_url, path, status)
    print(f"{len(failures)} failed checks")
    return bool(failures)


if __name__ == "__main__":
    sys.exit(main())

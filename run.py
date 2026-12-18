"""Launch MĒTIS on a free local port and open the default browser."""

import argparse
import webbrowser

from metis.server import Handler, ThreadingHTTPServer
from metis.lab import opening


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--port", type=int, default=0)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        opening()
        url = f"http://127.0.0.1:{server.server_port}"
        print(f"MĒTIS · {url} · Ctrl+C to stop", flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()

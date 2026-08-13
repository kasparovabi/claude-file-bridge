#!/usr/bin/env python3
import argparse
import http.server
import os
import socketserver
import sys


def build_handler(directory):
    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=directory, **k)

        def end_headers(self):
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "*")
            self.send_header("Access-Control-Allow-Private-Network", "true")
            self.send_header("Access-Control-Max-Age", "86400")
            self.send_header("Cross-Origin-Resource-Policy", "cross-origin")
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def do_OPTIONS(self):
            self.send_response(204)
            self.end_headers()

        def log_message(self, fmt, *args):
            if os.environ.get("FILE_BRIDGE_VERBOSE"):
                sys.stderr.write("%s\n" % (fmt % args))

    return Handler


def main():
    p = argparse.ArgumentParser(description="Serve a directory to the browser over loopback.")
    p.add_argument("--dir", required=True)
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--host", default="127.0.0.1")
    args = p.parse_args()

    directory = os.path.abspath(args.dir)
    if not os.path.isdir(directory):
        sys.exit("not a directory, %s" % directory)

    class Server(socketserver.ThreadingTCPServer):
        daemon_threads = True
        allow_reuse_address = True

    with Server((args.host, args.port), build_handler(directory)) as httpd:
        print("serving %s on http://%s:%d" % (directory, args.host, args.port), flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("stopped", flush=True)


if __name__ == "__main__":
    main()

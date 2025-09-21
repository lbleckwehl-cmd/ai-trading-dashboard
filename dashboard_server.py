from http.server import SimpleHTTPRequestHandler
from socketserver import TCPServer
import webbrowser
import os
import argparse

def main():
    parser = argparse.ArgumentParser(description="Offline Dashboard Server")
    parser.add_argument("--port", type=int, default=8080, help="Port (default 8080)")
    parser.add_argument("--file", type=str, default="dashboard_offline_full.html", help="Dashboard HTML file")
    args = parser.parse_args()

    # serve from current directory
    os.chdir(os.path.dirname(os.path.abspath(__file__)) or ".")
    url = f"http://localhost:{args.port}/{args.file}"

    class Handler(SimpleHTTPRequestHandler):
        def log_message(self, format, *args):
            # quieter logs
            pass

    with TCPServer(("", args.port), Handler) as httpd:
        print(f"[Dashboard] Running at {url}")
        try:
            webbrowser.open(url)
        except Exception:
            print("[Dashboard] Open the URL manually if the browser didn't start.")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n[Dashboard] Stopping...")
            httpd.server_close()

if __name__ == "__main__":
    main()

# one-shot local receiver (http://127.0.0.1:8765/#<rows as JSON>): the eBay tab hands its rows over
# in the address bar. Writes ../forsale/raw.json, then exits.
import http.server, pathlib, sys
PAGE = b"<script>fetch('/save',{method:'POST',body:decodeURIComponent(location.hash.slice(1))}).then(()=>document.body.textContent='saved')</script><body>"
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(s):
        s.send_response(200); s.send_header("Content-Type", "text/html"); s.end_headers(); s.wfile.write(PAGE)
    def do_POST(s):
        (pathlib.Path(__file__).resolve().parent.parent / "forsale" / "raw.json").write_bytes(s.rfile.read(int(s.headers["Content-Length"])))
        s.send_response(200); s.end_headers(); sys.exit(0)
    def log_message(s, *a): pass
srv = http.server.HTTPServer(("127.0.0.1", 8765), H)
while True: srv.handle_request()

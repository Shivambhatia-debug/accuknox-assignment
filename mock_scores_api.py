"""A small local REST API with made-up test scores, so that q2_scores.py has something real to call.

    python mock_scores_api.py        serves http://127.0.0.1:8765/scores
"""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SCORES = [
    {"student": "Asha", "subject": "Maths", "score": 91},
    {"student": "Asha", "subject": "Physics", "score": 84},
    {"student": "Asha", "subject": "English", "score": 77},
    {"student": "Rohan", "subject": "Maths", "score": 58},
    {"student": "Rohan", "subject": "Physics", "score": 66},
    {"student": "Rohan", "subject": "English", "score": 71},
    {"student": "Meena", "subject": "Maths", "score": 88},
    {"student": "Meena", "subject": "Physics", "score": 93},
    {"student": "Meena", "subject": "English", "score": 95},
    {"student": "Kabir", "subject": "Maths", "score": 47},
    {"student": "Kabir", "subject": "Physics", "score": 52},
    {"student": "Kabir", "subject": "English", "score": None},  # absent
    {"student": "Fatima", "subject": "Maths", "score": 73},
    {"student": "Fatima", "subject": "Physics", "score": 69},
    {"student": "Fatima", "subject": "English", "score": 80},
]


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        found = self.path == "/scores"
        body = json.dumps(SCORES if found else {"error": "not found"}).encode()
        self.send_response(200 if found else 404)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def make_server(port=8765):
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


if __name__ == "__main__":
    print("Serving http://127.0.0.1:8765/scores (Ctrl+C to stop)")
    make_server().serve_forever()

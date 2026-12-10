"""Låtsas-API som efterliknar Traderas svar, för att testa hämtaren utan riktiga nycklar."""
import json, sys
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer

CATS = [{"id": 1, "name": "Sport", "childCategories": [{"id": 343077, "name": "Alpint", "childCategories": [
    {"id": 11, "name": "Slalom", "childCategories": [{"id": 111, "name": "Skidor", "childCategories": []}, {"id": 112, "name": "Pjäxor", "childCategories": []}]},
    {"id": 12, "name": "Snowboard", "childCategories": []},
    {"id": 13, "name": "Hjälmar & skidglasögon", "childCategories": []}]}]}]
now = datetime.now(timezone.utc)
TITLES = [("Atomic Redster G9 172 cm", 111, 2500, None), ("Völkl Deacon 7.2 165cm med bindning", 111, None, 1200),
          ("Head pjäxor mondo 27.5", 112, 900, None), ("Burton Custom 158 cm snowboard", 12, 2200, 1800),
          ("Sweet Protection hjälm stl M", 13, 450, None), ("Barnskidor Elan 110 cm", 111, 300, None)]

def items(page):
    out = []
    for i, (t, c, bin_, bid) in enumerate(TITLES):
        out.append({"id": page * 100 + i, "shortDescription": t, "categoryId": c, "buyItNowPrice": bin_, "maxBid": bid,
                    "bidCount": 2 if bid else 0, "endDate": (now + timedelta(hours=5 + i * 20)).isoformat(),
                    "itemUrl": f"https://www.tradera.com/item/{page*100+i}", "isEnded": False,
                    "imageLinks": [{"url": f"https://example.com/{i}.jpg", "format": "jpg"}], "thumbnailLink": None})
    return out

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, obj):
        b = json.dumps(obj).encode(); self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        assert self.headers["X-App-Id"] and self.headers["X-App-Key"]
        self.send(CATS)
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert body["categoryId"] == 343077
        p = body["pageNumber"]
        self.send({"totalNumberOfItems": 12, "totalNumberOfPages": 2, "items": items(p), "errors": []})

HTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()

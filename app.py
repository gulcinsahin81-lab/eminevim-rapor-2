from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs
from email.parser import BytesParser
from email.policy import default
from docxtpl import DocxTemplate
from google import genai
from google.genai import types
import json, traceback, os

class RaporHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/html; charset=utf-8")
        self.end_headers()
        with open("arayuz.html", "rb") as f:
            self.wfile.write(f.read())

    def do_POST(self):
        if self.path == "/ocr-oku":
            try:
                api_key = os.environ.get("GEMINI_API_KEY")
                if not api_key:
                    raise ValueError("GEMINI_API_KEY tanimli degil!")
                cl = int(self.headers["Content-Length"])
                raw = self.rfile.read(cl)
                nl = chr(13) + chr(10)
                hdr = ("Content-Type: " + self.headers["Content-Type"] + nl + nl).encode("utf-8")
                msg = BytesParser(policy=default).parsebytes(hdr + raw)
                client = genai.Client(api_key=api_key)
                prompt = 'Belgeleri analiz et ve sadece su anahtarlara sahip JSON dondur: {"il":"","ilce":"","mahalle":"","ada":"","parsel":"","parsel_alani":"","blok":"","bb_no":"","arsa_payi":"","tasinmaz_id":"","uavt_no":"","malik_hisse":"","enlem":"","boylam":"","brut_alan":""}'
                icerik = [prompt]
                for part in msg.iter_parts():
                    if part.get_filename():
                        icerik.append(types.Part.from_bytes(data=part.get_payload(decode=True), mime_type=part.get_content_type() or "application/pdf"))
                res = client.models.generate_content(model="gemini-3.5-flash-lite", contents=icerik, config=types.GenerateContentConfig(response_mime_type="application/json"))
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.end_headers()
                self.wfile.write(res.text.encode("utf-8"))
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        try:
            cl = int(self.headers["Content-Length"])
            form = {k: v[0] for k, v in parse_qs(self.rfile.read(cl).decode("utf-8"), keep_blank_values=True).items()}
            doc = DocxTemplate("sablon.docx")
            form["musteri_bilgisi"] = f"{form.get('musteri_adi', '')}-{form.get('musteri_basvuru_no', '')}"
            dosya = f"Rapor_{form.get('ada', '0')}_{form.get('parsel', '0')}_BB{form.get('bb_no', '0')}.docx"
            doc.render(form)
            doc.save(dosya)
            with open(dosya, "rb") as f:
                icerik = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
            self.send_header("Content-Disposition", f'attachment; filename="{dosya}"')
            self.end_headers()
            self.wfile.write(icerik)
        except Exception:
            self.send_response(500)
            self.send_header("Content-type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(f"<pre>{traceback.format_exc()}</pre>".encode("utf-8"))

port = int(os.environ.get("PORT", 10000))
HTTPServer(("0.0.0.0", port), RaporHandler).serve_forever()

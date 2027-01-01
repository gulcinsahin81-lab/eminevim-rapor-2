from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs
from email.parser import BytesParser
from email.policy import default
from docxtpl import DocxTemplate, InlineImage
from docx.shared import Mm
from google import genai
from google.genai import types
from eminevim_kurallari import hazirla
from PIL import Image
import json, traceback, os, html, io

OCR_PROMPT = "Tum belgelerin TUM SAYFALARINI (Talep Kapagi, Tahsisat Talep Dilekcesi, TAKBIS, Ruhsat, Iskan, EKB, Imar, UAVT, Zemin) eksiksiz oku. Tarihler GG.AA.YYYY olsun, SN kodlarini sil. Talep Kapagindan TALEP NO alanini rapor_ref_no, TALEP TARIHI alanini talep_tarihi, MUSTERI ADI alanini musteri_adi olarak oku. Tahsisat Talep Dilekcesinden nolu uyenizim ifadesindeki uye numarasini musteri_basvuru_no olarak oku. UAVT ekranindan uavt_no, uavt_mahalle, uavt_sokak, uavt_dis_kapi ayir. TKGM Parsel Sorgu gorselinden enlem ve boylam oku. JSON anahtarlari: rapor_ref_no, musteri_basvuru_no, musteri_adi, talep_tarihi, il, ilce, mahalle, mevkii, pafta, ada, parsel, parsel_alani, tasinmaz_id, uavt_no, uavt_mahalle, uavt_sokak, uavt_dis_kapi, enlem, boylam, ana_tasinmaz_vasfi, bb_niteligi, blok, kat, bb_no, arsa_payi, cilt_sayfa, yevmiye_tapu_tarihi, edinme_sebebi, hisse_orani, malik_hisse, takbis_sorgu_tarihi, beyanlar_listesi, serhler_listesi, irtifaklar_listesi, ipotekler_listesi, eklenti, ruhsatlar_listesi, proje_onay_tarihi, iskan_tarihi, iskan_no, ekb_sinifi, ekb_no, ekb_verilis_tarihi, ekb_gecerlilik_tarihi, ykb_tarihi, ykb_no, encumen_ozeti, imar_belge_tarihi, imar_belge_sayisi, imar_plan_tarihi, imar_lejanti, insaat_nizami, taks, kaks, hmax."

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.send_header("Content-type", "text/html; charset=utf-8"); self.end_headers()
        with open("arayuz.html", "rb") as f: self.wfile.write(f.read())
    def do_POST(self):
        ct, raw, nl = self.headers["Content-Type"], self.rfile.read(int(self.headers["Content-Length"])), chr(13) + chr(10)
        if self.path == "/ocr-oku":
            try:
                client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
                msg = BytesParser(policy=default).parsebytes(("Content-Type: " + ct + nl + nl).encode("utf-8") + raw)
                icerik = [OCR_PROMPT] + [types.Part.from_bytes(data=p.get_payload(decode=True), mime_type=p.get_content_type() or "application/pdf") for p in msg.iter_parts() if p.get_filename()]
                res = client.models.generate_content(model="gemini-3.5-flash-lite", contents=icerik, config=types.GenerateContentConfig(response_mime_type="application/json"))
                self.send_response(200); self.send_header("Content-Type", "application/json; charset=utf-8"); self.end_headers()
                self.wfile.write(json.dumps(hazirla(json.loads(res.text)), ensure_ascii=False).encode("utf-8"))
            except Exception as e:
                self.send_response(500); self.send_header("Content-Type", "application/json; charset=utf-8"); self.end_headers(); self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return
        try:
            form, kapak_bytes = {}, None
            if "multipart/form-data" in ct:
                msg = BytesParser(policy=default).parsebytes(("Content-Type: " + ct + nl + nl).encode("utf-8") + raw)
                for p in msg.iter_parts():
                    n = p.get_param("name", header="content-disposition")
                    if p.get_filename() and n == "kapak_foto_dosya": kapak_bytes = p.get_payload(decode=True)
                    elif n: form[n] = p.get_payload(decode=True).decode("utf-8", errors="ignore")
            else: form = {k: v[0] for k, v in parse_qs(raw.decode("utf-8"), keep_blank_values=True).items()}
            form = hazirla(form)
            doc = DocxTemplate("sablon.docx")
            if kapak_bytes:
                Image.open(io.BytesIO(kapak_bytes)).convert("RGB").save("temp_kapak.jpg", "JPEG", quality=92)
                form["kapak_foto"] = InlineImage(doc, "temp_kapak.jpg", width=Mm(170))
            else: form["kapak_foto"] = ""
            form["musteri_bilgisi"] = f"{form.get('musteri_adi','')} -{form.get('musteri_basvuru_no','')}"
            dosya = f"Rapor_{form.get('ada','0')}_{form.get('parsel','0')}_BB{form.get('bb_no','0')}.docx"
            doc.render(form); doc.save(dosya)
            with open(dosya, "rb") as f: data = f.read()
            self.send_response(200); self.send_header("Content-Type", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"); self.send_header("Content-Disposition", f'attachment; filename="{dosya}"'); self.end_headers(); self.wfile.write(data)
        except Exception:
            self.send_response(500); self.send_header("Content-type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(f"<pre>{html.escape(traceback.format_exc())}</pre>".encode("utf-8"))

HTTPServer(("0.0.0.0", int(os.environ.get("PORT", 10000))), Handler).serve_forever()

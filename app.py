from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs
from email import message_from_bytes
from docxtpl import DocxTemplate, InlineImage
from docx.shared import Mm
from google import genai
from google.genai import types
from eminevim_kurallari import hazirla
from PIL import Image
import json, traceback, os, html, io, time, subprocess, sys

try:
    from pypdf import PdfReader
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pypdf"])
    from pypdf import PdfReader

OCR_PROMPT = "Asagida yuklenen belgenin hem dosyasi hem de PDF icinden sokulen HAM METNI verilmistir. Belgenin TUM SAYFALARINI eksiksiz oku. Tarihler GG.AA.YYYY olsun, SN kodlarini sil. Talep Kapagindan TALEP NO alanini rapor_ref_no, TALEP TARIHI alanini talep_tarihi, MUSTERI ADI alanini musteri_adi olarak oku. Tahsisat Talep Dilekcesinden nolu uyenizim ifadesindeki uye numarasini musteri_basvuru_no olarak oku. TAKBIS TAPU KAYIT ORNEGI belgesinin TUM SATIRLARINI eksiksiz oku: il, ilce, mahalle, mevkii, pafta, ada, parsel, parsel_alani (Yuzolcumu m2), tasinmaz_id (Zemin/Tasinmaz No), ana_tasinmaz_vasfi (Ana Tasinmaz Niteligi), bb_niteligi (Bagimsiz Bolum Niteligi), blok (SADECE TAKBIS Blok sutunundan harf/rakam olarak al, yoksa bos birak), kat, bb_no (Bagimsiz Bolum No), arsa_payi, cilt_sayfa (Cilt/Sayfa No), malik_hisse (Malik Adi Soyadi), hisse_orani (Hisse Pay/Payda), edinme_sebebi, yevmiye_tapu_tarihi (Tapu Tarihi ve Yevmiye No), takbis_sorgu_tarihi (Belge uzerindeki sorgu/olusturma tarihi), beyanlar_listesi ([{aciklama, tarih, yevmiye}]), serhler_listesi ([{aciklama, tarih, yevmiye}]), irtifaklar_listesi ([{aciklama, tarih, yevmiye}]), ipotekler_listesi ([{alacakli, bedel, derece, tarih, yevmiye}]). UAVT ekranindan uavt_no, uavt_mahalle, uavt_sokak, uavt_dis_kapi ayir. TKGM Parsel Sorgu gorselinden enlem ve boylam oku. Sadece bu belgede bulunan alanlari doldur, bulamadiklarini bos string veya bos liste birak. JSON anahtarlari: rapor_ref_no, musteri_basvuru_no, musteri_adi, talep_tarihi, il, ilce, mahalle, mevkii, pafta, ada, parsel, parsel_alani, tasinmaz_id, uavt_no, uavt_mahalle, uavt_sokak, uavt_dis_kapi, enlem, boylam, ana_tasinmaz_vasfi, bb_niteligi, blok, kat, bb_no, arsa_payi, cilt_sayfa, yevmiye_tapu_tarihi, edinme_sebebi, hisse_orani, malik_hisse, takbis_sorgu_tarihi, beyanlar_listesi, serhler_listesi, irtifaklar_listesi, ipotekler_listesi, eklenti, ruhsatlar_listesi, proje_onay_tarihi, iskan_tarihi, iskan_no, ekb_sinifi, ekb_no, ekb_verilis_tarihi, ekb_gecerlilik_tarihi, ykb_tarihi, ykb_no, encumen_ozeti, imar_belge_tarihi, imar_belge_sayisi, imar_plan_tarihi, imar_lejanti, insaat_nizami, taks, kaks, hmax."

def pdf_metin_cikar(data, fn):
    if not fn.lower().endswith(".pdf"): return ""
    try:
        r = PdfReader(io.BytesIO(data))
        txt = "\n".join(p.extract_text() or "" for p in r.pages[:8]).strip()
        return f"\n--- {fn} HAM METNI ---\n{txt}\n" if txt else ""
    except Exception: return ""

def gemini_oku(client, icerik):
    son_hata = None
    for _ in range(3):
        try: return client.models.generate_content(model="gemini-3.5-flash-lite", contents=icerik, config=types.GenerateContentConfig(response_mime_type="application/json"))
        except Exception as e: son_hata = e; time.sleep(2)
    raise son_hata

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.send_header("Content-type", "text/html; charset=utf-8"); self.end_headers()
        with open("arayuz.html", "rb") as f: self.wfile.write(f.read())
    def do_POST(self):
        ct, raw = self.headers.get("Content-Type", ""), self.rfile.read(int(self.headers.get("Content-Length", 0)))
        msg = message_from_bytes(b"Content-Type: " + ct.encode("utf-8") + b"\r\n\r\n" + raw) if "multipart/form-data" in ct else None
        if self.path == "/ocr-oku":
            try:
                client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
                icerik, ham_metinler = [OCR_PROMPT], ""
                for p in msg.walk():
                    fn = p.get_filename()
                    if fn:
                        b = p.get_payload(decode=True)
                        ham_metinler += pdf_metin_cikar(b, fn)
                        icerik.append(types.Part.from_bytes(data=b, mime_type=p.get_content_type() or "application/pdf"))
                if ham_metinler: icerik.append(ham_metinler)
                res = gemini_oku(client, icerik)
                out = json.dumps(hazirla(json.loads(res.text)), ensure_ascii=False).encode("utf-8")
                self.send_response(200); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(out))); self.end_headers(); self.wfile.write(out)
            except Exception as e:
                out = json.dumps({"error": str(e)}, ensure_ascii=False).encode("utf-8")
                self.send_response(200); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(out))); self.end_headers(); self.wfile.write(out)
            return
        try:
            form, kapak_bytes = {}, None
            if msg:
                for p in msg.walk():
                    n = p.get_param("name", header="content-disposition")
                    if p.get_filename() and n == "kapak_foto_dosya": kapak_bytes = p.get_payload(decode=True)
                    elif n and not p.is_multipart(): form[n] = p.get_payload(decode=True).decode("utf-8", errors="ignore")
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
            self.send_response(200); self.send_header("Content-Type", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"); self.send_header("Content-Disposition", f'attachment; filename="{dosya}"'); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
        except Exception:
            self.send_response(500); self.send_header("Content-type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(f"<pre>{html.escape(traceback.format_exc())}</pre>".encode("utf-8"))

HTTPServer(("0.0.0.0", int(os.environ.get("PORT", 10000))), Handler).serve_forever()

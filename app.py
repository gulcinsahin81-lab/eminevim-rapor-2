from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs
from email import message_from_bytes
from docxtpl import DocxTemplate, InlineImage
from docx.shared import Mm
from google import genai
from google.genai import types
from eminevim_kurallari import hazirla
from PIL import Image
import json, traceback, os, html, io, time

OCR_PROMPT = """Yuklenen belgenin TUM SAYFALARINI eksiksiz oku. Tarihler GG.AA.YYYY olsun, SN kodlarini sil.

KRITIK KURAL - KAYNAK AYRIMI:
Asagidaki TAPU ve TAKYIDAT alanlarini SADECE uzerinde 'TAKBIS' veya 'TAPU KAYIT ORNEGI' yazan sayfalardan oku. Talep formu, dilekce, ruhsat, iskan veya diger belgelerdeki bilgileri bu alanlara ASLA karistirma!
[SADECE TAKBIS BELGESINDEN ALINACAK ALANLAR]:
- il, ilce, mahalle, mevkii, pafta, ada, parsel
- parsel_alani: Ana Tasinmaz Bilgileri tablosundaki 'Yuzolcumu' (m2) degeri
- tasinmaz_id: Tasinmaz Kimlik No / Zemin No
- ana_tasinmaz_vasfi: 'Ana Tasinmaz Nitelik' satiri
- bb_niteligi: 'Bagimsiz Bolum Nitelik' satiri (orn: MESKEN, KONUT, DUKKAN)
- blok_kat_giris_bb: 'Blok/Kat/Giris/BBNo' satirinin karsisindaki metni birebir al (orn: A2/ZEMIN/-/4)
- blok: 'Blok/Kat/Giris/BBNo' satirindaki BLOK degeri (yoksa bos birak)
- kat: 'Blok/Kat/Giris/BBNo' satirindaki KAT degeri
- giris: 'Blok/Kat/Giris/BBNo' satirindaki GIRIS degeri (yoksa -)
- bb_no: 'Blok/Kat/Giris/BBNo' satirindaki BBNo degeri
- arsa_payi: 'Arsa Pay/Payda' satiri
- cilt_sayfa: 'Cilt / Sayfa No' satiri
- malik_hisse: Malik Adi Soyadi, hisse_orani: Hisse Orani
- edinme_sebebi: Edinme Sebebi, yevmiye_tapu_tarihi: Tapu Tarihi ve Yevmiye No
- takbis_sorgu_tarihi: TAKBIS belgesinin sorgu/olusturma tarihi
- beyanlar_listesi, serhler_listesi, irtifaklar_listesi: [{"aciklama": "...", "tarih": "...", "yevmiye": "..."}] (tekrar eden satirlari bir kez yaz)
- ipotekler_listesi: [{"alacakli": "...", "bedel": "...", "derece": "...", "tarih": "...", "yevmiye": "..."}]
- eklenti: TAKBIS'te Eklenti bolumu varsa yaz, yoksa bos birak.

[DIGER BELGELERDEN ALINACAK ALANLAR]:
- Talep Kapagindan: TALEP NO -> rapor_ref_no, TALEP TARIHI -> talep_tarihi, MUSTERI ADI -> musteri_adi.
- Tahsisat Talep Dilekcesinden: 'nolu uyenizim' ifadesindeki uye numarasi -> musteri_basvuru_no.
- UAVT ekranindan: uavt_no, uavt_mahalle, uavt_sokak, uavt_dis_kapi.
- TKGM Parsel Sorgu ekranindan: enlem, boylam.
- Yapi Ruhsati, Iskan, EKB, Imar Durumu belgelerinden ilgili tarih, sayi, sinif, lejand, nizam, taks, kaks, hmax alanlari.

Sadece ilgili belgede bulunan alanlari doldur, bulunmayanlari bos string veya bos liste birak.
JSON anahtarlari: rapor_ref_no, musteri_basvuru_no, musteri_adi, talep_tarihi, il, ilce, mahalle, mevkii, pafta, ada, parsel, parsel_alani, tasinmaz_id, uavt_no, uavt_mahalle, uavt_sokak, uavt_dis_kapi, enlem, boylam, ana_tasinmaz_vasfi, bb_niteligi, blok_kat_giris_bb, blok, kat, giris, bb_no, arsa_payi, cilt_sayfa, yevmiye_tapu_tarihi, edinme_sebebi, hisse_orani, malik_hisse, takbis_sorgu_tarihi, beyanlar_listesi, serhler_listesi, irtifaklar_listesi, ipotekler_listesi, eklenti, ruhsatlar_listesi, proje_onay_tarihi, iskan_tarihi, iskan_no, ekb_sinifi, ekb_no, ekb_verilis_tarihi, ekb_gecerlilik_tarihi, ykb_tarihi, ykb_no, encumen_ozeti, imar_belge_tarihi, imar_belge_sayisi, imar_plan_tarihi, imar_lejanti, insaat_nizami, taks, kaks, hmax."""

def gemini_oku(client, icerik):
    son_hata = None
    for _ in range(3):
        try:
            return client.models.generate_content(
                model="gemini-3.5-flash",
                contents=icerik,
                config=types.GenerateContentConfig(response_mime_type="application/json")
            )
        except Exception as e:
            son_hata = e
            time.sleep(2)
    raise son_hata

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/html; charset=utf-8")
        self.end_headers()
        with open("arayuz.html", "rb") as f:
            self.wfile.write(f.read())

    def do_POST(self):
        ct = self.headers.get("Content-Type", "")
        raw = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        msg = message_from_bytes(b"Content-Type: " + ct.encode("utf-8") + b"\r\n\r\n" + raw) if "multipart/form-data" in ct else None

        if self.path == "/ocr-oku":
            try:
                client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
                icerik = [OCR_PROMPT]
                for p in msg.walk():
                    if p.get_filename():
                        icerik.append(types.Part.from_bytes(data=p.get_payload(decode=True), mime_type=p.get_content_type() or "application/pdf"))
                res = gemini_oku(client, icerik)
                out = json.dumps(hazirla(json.loads(res.text)) or {}, ensure_ascii=False).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(out)))
                self.end_headers()
                self.wfile.write(out)
            except Exception as e:
                out = json.dumps({"error": str(e)}, ensure_ascii=False).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(out)))
                self.end_headers()
                self.wfile.write(out)
            return

        try:
            form, kapak_bytes = {}, None
            if msg:
                for p in msg.walk():
                    n = p.get_param("name", header="content-disposition")
                    if p.get_filename() and n == "kapak_foto_dosya":
                        kapak_bytes = p.get_payload(decode=True)
                    elif n and not p.is_multipart():
                        form[n] = p.get_payload(decode=True).decode("utf-8", errors="ignore")
            else:
                form = {k: v[0] for k, v in parse_qs(raw.decode("utf-8"), keep_blank_values=True).items()}

            form = hazirla(form) or {}
            doc = DocxTemplate("sablon.docx")
            if kapak_bytes:
                Image.open(io.BytesIO(kapak_bytes)).convert("RGB").save("temp_kapak.jpg", "JPEG", quality=92)
                form["kapak_foto"] = InlineImage(doc, "temp_kapak.jpg", width=Mm(170))
            else:
                form["kapak_foto"] = ""
            form["musteri_bilgisi"] = f"{form.get('musteri_adi','')} -{form.get('musteri_basvuru_no','')}"
            dosya = f"Rapor_{form.get('ada','0')}_{form.get('parsel','0')}_BB{form.get('bb_no','0')}.docx"
            doc.render(form)
            doc.save(dosya)
            with open(dosya, "rb") as f:
                data = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
            self.send_header("Content-Disposition", f'attachment; filename="{dosya}"')
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except Exception:
            self.send_response(500)
            self.send_header("Content-type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(f"<pre>{html.escape(traceback.format_exc())}</pre>".encode("utf-8"))

HTTPServer(("0.0.0.0", int(os.environ.get("PORT", 10000))), Handler).serve_forever()

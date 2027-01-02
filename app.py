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

OCR_PROMPT = """Yuklenen belgenin TUM SAYFALARINI gorsel tablo duzenini koruyarak eksiksiz oku. Tarihler GG.AA.YYYY olsun, SN kodlarini sil.
1) Talep Kapagindan: TALEP NO -> rapor_ref_no, TALEP TARIHI -> talep_tarihi, MUSTERI ADI -> musteri_adi.
2) Tahsisat Talep Dilekcesinden: 'nolu uyenizim' ifadesindeki uye numarasi -> musteri_basvuru_no.
3) TAKBIS TAPU KAYIT ORNEGI belgesinden (etiket isimlerini birebir oku):
- Il, Ilce, Mahalle/Koy, Mevkii, Pafta No, Ada No, Parsel No -> il, ilce, mahalle, mevkii, pafta, ada, parsel
- Yuzolcumu (m2) -> parsel_alani (Sol ust tablodaki 'Yuzolcumu' degeri, orn: 1983.55)
- Tasinmaz Kimlik No -> tasinmaz_id
- Ana Tasinmaz Nitelik -> ana_tasinmaz_vasfi
- Bagimsiz Bolum Nitelik -> bb_niteligi (Sag ust tablodaki 'Bagimsiz Bolum Nitelik' satirinin karsisindaki deger, orn: KONUT veya MESKEN!)
- Blok/Kat/Giris/BBNo -> blok_kat_giris_bb (Sag ust tablodaki 'Blok/Kat/Giris/BBNo' satirinin karsisindaki metni birebir al, ornegin 'A2/ZEMIN/-/4')
- blok: 'Blok/Kat/Giris/BBNo' icindeki BLOK degeri (orn: A2)
- kat: 'Blok/Kat/Giris/BBNo' icindeki KAT degeri (orn: ZEMIN, 1, 2)
- giris: 'Blok/Kat/Giris/BBNo' icindeki GIRIS degeri (yoksa -)
- bb_no: 'Blok/Kat/Giris/BBNo' icindeki BBNo degeri (orn: 4)
- Arsa Pay/Payda -> arsa_payi
- Cilt / Sayfa No -> cilt_sayfa
- Malik Adi Soyadi -> malik_hisse, Hisse Orani -> hisse_orani
- Edinme Sebebi -> edinme_sebebi, Tapu Tarihi ve Yevmiye -> yevmiye_tapu_tarihi
- Belge sorgu/olusturma tarihi -> takbis_sorgu_tarihi
- beyanlar_listesi, serhler_listesi, irtifaklar_listesi: [{"aciklama": "...", "tarih": "...", "yevmiye": "..."}] (tekrar eden satirlari bir kez yaz)
- ipotekler_listesi: [{"alacakli": "...", "bedel": "...", "derece": "...", "tarih": "...", "yevmiye": "..."}]
4) UAVT ekranindan: uavt_no, uavt_mahalle, uavt_sokak, uavt_dis_kapi.
5) TKGM Parsel Sorgu ekranindan: enlem, boylam.
6) Yapi Ruhsati, Iskan, EKB, Imar Durumu belgelerinden ilgili tarih, sayi, sinif, lejand, nizam, taks, kaks, hmax alanlari.
Sadece bu belgede bulunan alanlari doldur, bulunmayanlari bos string veya bos liste birak.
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

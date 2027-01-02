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

OCR_PROMPT = """Bu TEK belgenin TUM SAYFALARINI eksiksiz oku. Tarihler GG.AA.YYYY olsun, SN kodlarini sil.
SADECE bu belgede acikca yazan bilgileri doldur; bu belgede bulunmayan her alani bos string ("") veya bos liste ([]) birak!

1) Eger bu belge EMINEVIM TALEP KAPAGI / BASVURU BELGESI ise:
- TALEP NO -> rapor_ref_no
- TALEP TARIHI -> talep_tarihi
- MUSTERI ADI SOYADI -> musteri_adi
- 'nolu uyenizim' veya Uye No / Musteri No -> musteri_basvuru_no

2) Eger bu belge TAKBIS / TAPU KAYIT ORNEGI ise:
- Il/Ilce satirindaki Il -> il, Ilce -> ilce
- Mahalle/Koy Adi -> mahalle
- Mevkii -> mevkii
- Pafta No -> pafta
- Ada/Parsel satirindaki Ada -> ada, Parsel -> parsel
- AT Yuzolcum(m2) -> parsel_alani (orn: 812.10 veya 1983.55)
- Tasinmaz Kimlik No -> tasinmaz_id
- Ana Tasinmaz Nitelik -> ana_tasinmaz_vasfi
- Bagimsiz Bolum Nitelik -> bb_niteligi (orn: Mesken, Konut, Dukkan)
- Blok/Kat/Giris/BBNo -> blok_kat_giris_bb (karsisindaki metni birebir al, orn: B/2//8 veya A2/ZEMIN/-/4)
- blok: Blok/Kat/Giris/BBNo icindeki 1. parca (BLOK, orn: B veya A2)
- kat: Blok/Kat/Giris/BBNo icindeki 2. parca (KAT, orn: 2 veya ZEMIN)
- giris: Blok/Kat/Giris/BBNo icindeki 3. parca (GIRIS, bossa -)
- bb_no: Blok/Kat/Giris/BBNo icindeki 4. parca (BBNo, orn: 8 veya 4)
- Arsa Pay/Payda -> arsa_payi (orn: 33600/974520)
- Cilt/Sayfa No -> cilt_sayfa (orn: 35/3386)
- Malik -> malik_hisse (SN kodunu sil, orn: YASEMIN OZYILDIZ : UFUK Kizi)
- Hisse Pay/Payda -> hisse_orani (orn: 1/1)
- Edinme Sebebi-Tarih-Yevmiye icindeki Sebep -> edinme_sebebi (orn: Satis)
- Edinme Sebebi-Tarih-Yevmiye icindeki Tarih ve Yevmiye -> yevmiye_tapu_tarihi (orn: 05.08.2026 - 32556)
- Belgenin sag ustundeki Tarih -> takbis_sorgu_tarihi (sadece GG.AA.YYYY kismini al)
- beyanlar_listesi, serhler_listesi, irtifaklar_listesi: [{"aciklama": "...", "tarih": "...", "yevmiye": "..."}] (tekrar eden satirlari tek yaz)
- ipotekler_listesi: [{"alacakli": "...", "bedel": "...", "derece": "...", "tarih": "...", "yevmiye": "..."}]
- eklenti: Eklenti varsa yaz

3) Eger bu belge UAVT / ADRES KODU belgesi ise:
- Adres Kodu / Kimlik No (10 haneli UAVT) -> uavt_no
- Mahalle -> uavt_mahalle, Cadde/Sokak -> uavt_sokak, Dis Kapi -> uavt_dis_kapi

4) Eger bu belge TKGM PARSEL SORGU ekrani ise:
- Enlem -> enlem, Boylam -> boylam

5) Eger bu belge YAPI RUHSATI, ISKAN, EKB veya IMAR DURUMU ise:
- ruhsatlar_listesi, proje_onay_tarihi, iskan_tarihi, iskan_no, ekb_sinifi, ekb_no, ekb_verilis_tarihi, ekb_gecerlilik_tarihi, ykb_tarihi, ykb_no, encumen_ozeti, imar_belge_tarihi, imar_belge_sayisi, imar_plan_tarihi, imar_lejanti, insaat_nizami, taks, kaks, hmax.

JSON anahtarlari: rapor_ref_no, musteri_basvuru_no, musteri_adi, talep_tarihi, il, ilce, mahalle, mevkii, pafta, ada, parsel, parsel_alani, tasinmaz_id, uavt_no, uavt_mahalle, uavt_sokak, uavt_dis_kapi, enlem, boylam, ana_tasinmaz_vasfi, bb_niteligi, blok_kat_giris_bb, blok, kat, giris, bb_no, arsa_payi, cilt_sayfa, yevmiye_tapu_tarihi, edinme_sebebi, hisse_orani, malik_hisse, takbis_sorgu_tarihi, beyanlar_listesi, serhler_listesi, irtifaklar_listesi, ipotekler_listesi, eklenti, ruhsatlar_listesi, proje_onay_tarihi, iskan_tarihi, iskan_no, ekb_sinifi, ekb_no, ekb_verilis_tarihi, ekb_gecerlilik_tarihi, ykb_tarihi, ykb_no, encumen_ozeti, imar_belge_tarihi, imar_belge_sayisi, imar_plan_tarihi, imar_lejanti, insaat_nizami, taks, kaks, hmax."""

TAPU_ALANLARI = {"il", "ilce", "mahalle", "mevkii", "pafta", "ada", "parsel", "parsel_alani", "tasinmaz_id", "ana_tasinmaz_vasfi", "bb_niteligi", "blok_kat_giris_bb", "blok", "kat", "giris", "bb_no", "arsa_payi", "cilt_sayfa", "yevmiye_tapu_tarihi", "edinme_sebebi", "hisse_orani", "malik_hisse", "takbis_sorgu_tarihi", "beyanlar_listesi", "serhler_listesi", "irtifaklar_listesi", "ipotekler_listesi", "eklenti"}

def gemini_oku(client, parca):
    son_hata = None
    for _ in range(3):
        try:
            return client.models.generate_content(
                model="gemini-3.5-flash",
                contents=[OCR_PROMPT, parca],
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
                birlesik_veri = {}
                for p in msg.walk():
                    if p.get_filename():
                        parca = types.Part.from_bytes(data=p.get_payload(decode=True), mime_type=p.get_content_type() or "application/pdf")
                        res = gemini_oku(client, parca)
                        tek_veri = json.loads(res.text)
                        takbis_mi = any(str(tek_veri.get(x, "")).strip() for x in ["tasinmaz_id", "arsa_payi", "takbis_sorgu_tarihi", "cilt_sayfa", "blok_kat_giris_bb", "malik_hisse"])
                        for k, val in tek_veri.items():
                            if k in TAPU_ALANLARI and not takbis_mi:
                                continue
                            if isinstance(val, list) and val:
                                birlesik_veri.setdefault(k, []).extend(val)
                            elif isinstance(val, str) and val.strip():
                                if takbis_mi and k in TAPU_ALANLARI:
                                    birlesik_veri[k] = val.strip()
                                elif not str(birlesik_veri.get(k, "")).strip():
                                    birlesik_veri[k] = val.strip()
                out = json.dumps(hazirla(birlesik_veri) or {}, ensure_ascii=False).encode("utf-8")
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


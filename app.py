from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs
from email.parser import BytesParser
from email.policy import default
from docxtpl import DocxTemplate
from google import genai
from google.genai import types
from eminevim_kurallari import eminevim_sartname_denetle
import json, traceback, os

STANDART_TAKYIDAT = {
    "beyanlar_metni": "- Herhangi bir Beyan Kaydı bulunmamaktadır.",
    "serhler_metni": "- Herhangi bir Şerh Kaydı bulunmamaktadır.",
    "irtifaklar_metni": "- Herhangi bir İrtifak Kaydı bulunmamaktadır.",
    "rehinler_metni": "- Herhangi bir Rehin (İpotek) Kaydı bulunmamaktadır.",
    "eklenti": "-"
}

def veriyi_hazirla(veri: dict) -> dict:
    for alan, varsayilan in STANDART_TAKYIDAT.items():
        deger = str(veri.get(alan, "")).strip()
        if not deger or deger.lower() in ["yok", "yoktur", "bulunmamaktadır", "bulunmamaktadir", "none", "null", "-"]:
            veri[alan] = varsayilan
    if not str(veri.get("mevkii", "")).strip():
        veri["mevkii"] = "-"
    
    # Eminevim 121 maddelik sartname denetimini calistir
    veri = eminevim_sartname_denetle(veri)
    return veri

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
                prompt = (
                    'Ekli WebTapu (TAKBIS) belgesini analiz et ve su kesin kurallara gore JSON dondur:\n'
                    '1. Il/Ilce bilgisini "il" ve "ilce" olarak ayir. Mevkii bos veya tire ise "-" yaz.\n'
                    '2. Ada/Parsel bilgisini "ada" ve "parsel" olarak ayir. AT Yuzolcum alanini virgul ile yaz (orn: 812,10).\n'
                    '3. Blok/Kat/Giris/BBNo (orn: A/1//14 veya B/2/1/8) 4 parcadir: Giris bossa "blok" alanina sadece bloku (orn: B), doluysa "B / 1" yaz. "kat" alanini "2. KAT" formatinda yaz. "bb_no" alanina 4. parcayi yaz.\n'
                    '4. Edinme Sebebi-Tarih-Yevmiye sutunundan yevmiye ve tarihi "yevmiye_tapu_tarihi" alanina "32556 / 05.08.2026" formatinda, edinme sebebini (Satis, Bagis vb.) "edinme_sebebi" alanina yaz.\n'
                    '5. Malik adinin basindaki (SN:...) kodunu sil, hisse oranini "hisse_orani" alanina (orn: 1/1), tam halini "malik_hisse" alanina yaz.\n'
                    '6. Takyidat bolumu icin:\n'
                    '   - "beyanlar_metni": Beyan kayitlarini "- Aciklama - GG.AA.YYYY tarih Yevmiye yevmiye" formatinda yaz. Yoksa "" birak.\n'
                    '   - "serhler_metni": Serh kaydi varsa listele, yoksa "" birak.\n'
                    '   - "irtifaklar_metni": Irtifak kaydi varsa listele, yoksa "" birak.\n'
                    '   - "rehinler_metni": Rehin/Ipotek kaydi varsa listele, yoksa "" birak.\n'
                    '   - "takyidat_aciklama": Belgenin sag ustundeki sorgu tarihini (GG.AA.YYYY) kullanarak: "[Tarih] tarihinde alinmis olan TAKBIS belgesine gore tasinmazin tapu kaydi uzerinde, yukarida belirtilen kayitlar disinda satisa veya teminata engel teskil eden herhangi bir serh, irtifak veya rehin kaydi bulunmadigi ogrenilmistir. Tasinmazin devrine veya teminata konu edilmesine engel teskil eden bir kayit mevcut degildir." cumlesini olustur (eger ipotek/haciz/tedbir varsa bunu acikca belirt).\n'
                    '   - "eklenti": Belgede eklenti kaydi varsa yaz, yoksa "-" yaz.\n'
                    'Sadece su anahtarlara sahip gecerli JSON dondur: '
                    '{"il":"","ilce":"","mahalle":"","mevkii":"-","pafta":"","ada":"","parsel":"","parsel_alani":"",'
                    '"tasinmaz_id":"","ana_tasinmaz_vasfi":"","bb_niteligi":"","blok":"","kat":"","bb_no":"",'
                    '"arsa_payi":"","cilt_sayfa":"","yevmiye_tapu_tarihi":"","edinme_sebebi":"","hisse_orani":"","malik_hisse":"",'
                    '"beyanlar_metni":"","serhler_metni":"","irtifaklar_metni":"","rehinler_metni":"","takyidat_aciklama":"","eklenti":"-"}'
                )
                icerik = [prompt]
                for part in msg.iter_parts():
                    if part.get_filename():
                        icerik.append(types.Part.from_bytes(data=part.get_payload(decode=True), mime_type=part.get_content_type() or "application/pdf"))
                res = client.models.generate_content(model="gemini-3.5-flash-lite", contents=icerik, config=types.GenerateContentConfig(response_mime_type="application/json"))
                
                sonuc_json = veriyi_hazirla(json.loads(res.text))

                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.end_headers()
                self.wfile.write(json.dumps(sonuc_json, ensure_ascii=False).encode("utf-8"))
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        try:
            cl = int(self.headers["Content-Length"])
            form = {k: v[0] for k, v in parse_qs(self.rfile.read(cl).decode("utf-8"), keep_blank_values=True).items()}
            form = veriyi_hazirla(form)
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

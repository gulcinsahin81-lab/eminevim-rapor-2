from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs
from email.parser import BytesParser
from email.policy import default
from docxtpl import DocxTemplate, InlineImage
from docx.shared import Mm
from google import genai
from google.genai import types
from eminevim_kurallari import sartname_denetle, ruhsat_olustur
import json, traceback, os, html, re

BOS = {"beyanlar_metni": "- Herhangi bir Beyan Kaydı bulunmamaktadır.", "serhler_metni": "- Herhangi bir Şerh Kaydı bulunmamaktadır.", "irtifaklar_metni": "- Herhangi bir İrtifak Kaydı bulunmamaktadır.", "rehinler_metni": "- Herhangi bir Rehin (İpotek) Kaydı bulunmamaktadır.", "eklenti": "-", "mevkii": "-", "taks": "-", "kaks": "-", "hmax": "-", "aykirilik_metni": "Taşınmazın mahallinde yapılan incelemelerde; taşınmazın kat ve alan olarak mimari projesine uygun olduğu tespit edilmiştir."}

def tr_up(s):
    return str(s).replace("i", "İ").replace("ı", "I").upper().strip()

def hazirla(v):
    r_no = tr_up(v.get("rapor_ref_no", "")).replace("EMİNEVİM", "EMN").replace("EMINEVIM", "EMN").replace("-", "").replace(" ", "")
    if r_no: v["rapor_ref_no"] = r_no
    u_no = re.sub(r"[^0-9]", "", str(v.get("musteri_basvuru_no", "")))
    if u_no: v["musteri_basvuru_no"] = u_no
    bel = (str(v.get("ilce", "")).strip().title() + " Belediyesi") if str(v.get("ilce", "")).strip() else "İlgili Belediye"
    v["ruhsat_metni"] = ruhsat_olustur(v, bel)
    it, ino = str(v.get("iskan_tarihi", "")).strip(), str(v.get("iskan_no", "")).strip()
    if it and ino: v["iskan_metni"] = f"Değerleme konusu bağımsız bölümün içerisinde yer aldığı yapının tamamı için düzenlenmiş olan {it} tarih ve {ino} sayılı yapı kullanma izin belgesi bulunmaktadır."
    elif not str(v.get("iskan_metni", "")).strip(): v["iskan_metni"] = "Yapı kullanma izin belgesi (iskan) bulunmamaktadır."
    pt = str(v.get("proje_onay_tarihi", "")).strip()
    if pt and not str(v.get("mimari_proje_metni", "")).strip(): v["mimari_proje_metni"] = f"Değerleme konusu taşınmaza ve yer aldığı binaya ait Tapu Müdürlüğünden ve {bel} imar servisinden alınan {pt} onay tarihli mimari projesi bulunmaktadır. Mimari projeye göre taşınmazın bulunduğu vaziyet planına ve kat planına uygun konumda olduğu tespit edilmiştir."
    elif not str(v.get("mimari_proje_metni", "")).strip(): v["mimari_proje_metni"] = "Onaylı mimari projesine ulaşım sağlanamamıştır."
    es, eno, ev, eson = str(v.get("ekb_sinifi", "")).strip(), str(v.get("ekb_no", "")).strip(), str(v.get("ekb_verilis_tarihi", "")).strip(), str(v.get("ekb_gecerlilik_tarihi", "")).strip()
    if eno: v["ekb_metni"] = f"{es} - {eno}" + (f" (Düzenleme: {ev}, Geçerlilik: {eson})" if ev and eson else "")
    elif not str(v.get("ekb_metni", "")).strip(): v["ekb_metni"] = "Enerji Kimlik Belgesi bulunmamaktadır."
    if str(v.get("ykb_tarihi", "")).strip() and str(v.get("ykb_no", "")).strip(): v["yapi_kayit_metni"] = f"Binaya ait {v['ykb_tarihi']} tarih ve {v['ykb_no']} belge numaralı Yapı Kayıt Belgesi bulunmaktadır."
    elif str(v.get("encumen_ozeti", "")).strip(): v["yapi_kayit_metni"] = str(v["encumen_ozeti"]).strip()
    elif not str(v.get("yapi_kayit_metni", "")).strip(): v["yapi_kayit_metni"] = "Yapı Kayıt Belgesi-encümen kararı bulunmamaktadır."
    v = sartname_denetle(v)
    for k, val in BOS.items():
        if not str(v.get(k, "")).strip() or str(v.get(k, "")).strip().lower() in ["yok", "yoktur", "none", "null"]: v[k] = val
    st = str(v.get("takbis_sorgu_tarihi", "")).strip() or str(v.get("talep_tarihi", "")).strip()
    if v.get("rbt_durumu") == "VAR": v["takyidat_aciklama"] = f"{st} tarihinde alınmış olan TAKBİS belgesine göre taşınmazın tapu kaydı üzerinde yukarıda belirtilen takyidat/yasal kayıtlar yer almaktadır. {v.get('sartname_zorunlu_notlar','')}"
    elif "bulunmamaktadır" in v.get("beyanlar_metni", "").lower(): v["takyidat_aciklama"] = f"{st} tarihinde alınmış olan TAKBİS belgesine göre taşınmazın tapu kaydı üzerinde herhangi bir beyan, şerh, irtifak veya rehin kaydı bulunmadığı öğrenilmiştir. Taşınmazın devrine veya teminata konu edilmesine engel teşkil eden bir kayıt mevcut değildir."
    else:
        bad = "Yönetim Planı beyanı" if "yönetim planı" in v.get("beyanlar_metni", "").lower() else "beyan kaydı"
        v["takyidat_aciklama"] = f"{st} tarihinde alınmış olan TAKBİS belgesine göre taşınmazın tapu kaydı üzerinde, yukarıda belirtilen {bad} dışında herhangi bir şerh, irtifak veya rehin kaydı bulunmadığı öğrenilmiştir. Taşınmazın devrine veya teminata konu edilmesine engel teşkil eden bir kayıt mevcut değildir."
    kat_raw = str(v.get("kat", "")).strip()
    kat_up = f"{kat_raw}. KAT" if kat_raw.isdigit() else (f"{tr_up(kat_raw)} KAT" if "KAT" not in tr_up(kat_raw) else tr_up(kat_raw))
    v["kat"] = kat_up
    blk_raw = tr_up(v.get("blok", ""))
    mah_up = tr_up(v.get("mahalle", ""))
    if mah_up and "MAHALLESİ" not in mah_up: mah_up += " MAHALLESİ"
    v["kapak_satir1"] = f"{tr_up(v.get('il',''))} İLİ / {tr_up(v.get('ilce',''))} İLÇESİ / {mah_up}"
    blk_k = f"{blk_raw} BLOK / " if blk_raw not in ["", "-", "YOK"] else ""
    v["kapak_satir2"] = f"{tr_up(v.get('ada',''))} ADA / {tr_up(v.get('parsel',''))} PARSEL / {blk_k}{kat_up} / {tr_up(v.get('bb_no',''))} NOLU {tr_up(v.get('bb_niteligi','KONUT'))}"
    return v

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.send_header("Content-type", "text/html; charset=utf-8"); self.end_headers()
        with open("arayuz.html", "rb") as f: self.wfile.write(f.read())
    def do_POST(self):
        if self.path == "/ocr-oku":
            try:
                client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
                raw = self.rfile.read(int(self.headers["Content-Length"]))
                nl = chr(13) + chr(10)
                msg = BytesParser(policy=default).parsebytes(("Content-Type: " + self.headers["Content-Type"] + nl + nl).encode("utf-8") + raw)
                prompt = 'Tum belgelerin TUM SAYFALARINI (Talep Kapagi, Tahsisat Talep Dilekcesi, TAKBIS, Ruhsat, Iskan, EKB, Imar, UAVT, Zemin) eksiksiz oku (tarihler GG.AA.YYYY, SN kodlarini sil). Talep Kapagindan TALEP NO (orn 2026-EMINEVIM-6526) alanini rapor_ref_no olarak, TALEP TARIHI alanini talep_tarihi olarak, MUSTERI ADI alanini musteri_adi olarak oku. Tahsisat Talep Dilekcesinden "... nolu uyenizim" ifadesindeki uye numarasini (orn 2.863.532) musteri_basvuru_no olarak oku. JSON dondur: {"rapor_ref_no":"","musteri_basvuru_no":"","musteri_adi":"","talep_tarihi":"","il":"","ilce":"","mahalle":"","mevkii":"-","pafta":"","ada":"","parsel":"","parsel_alani":"","tasinmaz_id":"","uavt_no":"","uavt_mahalle":"","uavt_sokak":"","uavt_dis_kapi":"","enlem":"","boylam":"","ana_tasinmaz_vasfi":"","bb_niteligi":"","blok":"","kat":"","bb_no":"","arsa_payi":"","cilt_sayfa":"","yevmiye_tapu_tarihi":"","edinme_sebebi":"","hisse_orani":"","malik_hisse":"","takbis_sorgu_tarihi":"","beyanlar_listesi":[{"aciklama":"","tarih":"","yevmiye":""}],"serhler_listesi":[{"aciklama":"","tarih":"","yevmiye":""}],"irtifaklar_listesi":[{"aciklama":"","tarih":"","yevmiye":""}],"ipotekler_listesi":[{"alacakli":"","bedel":"","derece":"","tarih":"","yevmiye":""}],"eklenti":"-","ruhsatlar_listesi":[{"tarih":"","no":"","tur":"","kat_detay":"","bb_sayisi":"","sinif":"","alan":"","gecerlilik":""}],"proje_onay_tarihi":"","iskan_tarihi":"","iskan_no":"","ekb_sinifi":"","ekb_no":"","ekb_verilis_tarihi":"","ekb_gecerlilik_tarihi":"","ykb_tarihi":"","ykb_no":"","encumen_ozeti":"","imar_belge_tarihi":"","imar_belge_sayisi":"","imar_plan_tarihi":"","imar_lejanti":"","insaat_nizami":"","taks":"-","kaks":"-","hmax":""}'
                icerik = [prompt] + [types.Part.from_bytes(data=p.get_payload(decode=True), mime_type=p.get_content_type() or "application/pdf") for p in msg.iter_parts() if p.get_filename()]
                res = client.models.generate_content(model="gemini-3.5-flash-lite", contents=icerik, config=types.GenerateContentConfig(response_mime_type="application/json"))
                self.send_response(200); self.send_header("Content-Type", "application/json; charset=utf-8"); self.end_headers()
                self.wfile.write(json.dumps(hazirla(json.loads(res.text)), ensure_ascii=False).encode("utf-8"))
            except Exception as e:
                self.send_response(500); self.send_header("Content-Type", "application/json; charset=utf-8"); self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return
        try:
            ct = self.headers["Content-Type"]
            raw = self.rfile.read(int(self.headers["Content-Length"]))
            form, kapak_bytes = {}, None
            if "multipart/form-data" in ct:
                nl = chr(13) + chr(10)
                msg = BytesParser(policy=default).parsebytes(("Content-Type: " + ct + nl + nl).encode("utf-8") + raw)
                for part in msg.iter_parts():
                    name = part.get_param("name", header="content-disposition")
                    if part.get_filename() and name == "kapak_foto_dosya": kapak_bytes = part.get_payload(decode=True)
                    elif name: form[name] = part.get_payload(decode=True).decode("utf-8", errors="ignore")
            else:
                form = {k: v[0] for k, v in parse_qs(raw.decode("utf-8"), keep_blank_values=True).items()}
            form = hazirla(form)
            doc = DocxTemplate("sablon.docx")
            if kapak_bytes:
                from PIL import Image
                import io
                Image.open(io.BytesIO(kapak_bytes)).convert("RGB").save("temp_kapak.jpg", "JPEG", quality=92)
                form["kapak_foto"] = InlineImage(doc, "temp_kapak.jpg", width=Mm(170))
            else: form["kapak_foto"] = ""
            form["musteri_bilgisi"] = f"{form.get('musteri_adi','')}-{form.get('musteri_basvuru_no','')}"
            dosya = f"Rapor_{form.get('ada','0')}_{form.get('parsel','0')}_BB{form.get('bb_no','0')}.docx"
            doc.render(form); doc.save(dosya)
            with open(dosya, "rb") as f: data = f.read()
            self.send_response(200); self.send_header("Content-Type", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"); self.send_header("Content-Disposition", f'attachment; filename="{dosya}"'); self.end_headers(); self.wfile.write(data)
        except Exception:
            self.send_response(500); self.send_header("Content-type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(f"<pre>{html.escape(traceback.format_exc())}</pre>".encode("utf-8"))

HTTPServer(("0.0.0.0", int(os.environ.get("PORT", 10000))), Handler).serve_forever()

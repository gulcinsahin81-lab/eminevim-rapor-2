from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs
from email.parser import BytesParser
from email.policy import default
from datetime import datetime
from docxtpl import DocxTemplate
from google import genai
from google.genai import types
from eminevim_kurallari import sartname_denetle
import json, traceback, os

BOS = {"beyanlar_metni": "- Herhangi bir Beyan Kaydı bulunmamaktadır.", "serhler_metni": "- Herhangi bir Şerh Kaydı bulunmamaktadır.", "irtifaklar_metni": "- Herhangi bir İrtifak Kaydı bulunmamaktadır.", "rehinler_metni": "- Herhangi bir Rehin (İpotek) Kaydı bulunmamaktadır.", "eklenti": "-", "mevkii": "-", "taks": "-", "kaks": "-", "hmax": "-", "aykirilik_metni": "Taşınmazın mahallinde yapılan incelemelerde; taşınmazın kat ve alan olarak mimari projesine uygun olduğu tespit edilmiştir."}

def ruhsat_metni_kur(v, bel):
    r_list = v.get("ruhsatlar_listesi")
    it = str(v.get("iskan_tarihi", "")).strip()
    if isinstance(r_list, list) and len(r_list) > 0:
        son_tarih = ""
        if len(r_list) == 1:
            r = r_list[0]
            rt, rn, tur = r.get("tarih", ""), r.get("no", ""), r.get("tur", "yeni yapı").lower()
            son_tarih = rt
            blok_ek = f" ({v.get('blok')} Blok)" if str(v.get("blok", "")).strip() not in ["", "-"] else ""
            metin = f"{bel} İmar Müdürlüğünde yapılan incelemelerde ana yapı{blok_ek} için düzenlenmiş {rt} tarih ve {rn} sayı numaralı {tur} ruhsatı belgesi bulunmaktadır."
            detay = []
            if r.get("kat_detay"): detay.append(f"Ruhsata göre yapı {r.get('kat_detay')} olmak üzere toplam {r.get('bb_sayisi','')} adet bağımsız bölüm içermektedir.")
            if r.get("sinif") or r.get("alan"):
                gec = r.get("gecerlilik", "")
                gec_ek = f" ve ruhsat geçerlilik tarihi {gec}" if gec else ""
                detay.append(f"Ruhsatta yapı sınıfı {r.get('sinif','-')}, toplam yapı inşaat alanı {r.get('alan','-')} m²{gec_ek} olarak belirtilmiştir.")
            if detay: metin += " " + " ".join(detay)
        else:
            parcalar = [f"{r.get('tarih','')} tarih ve {r.get('no','')} sayılı {r.get('tur','yapı')} ruhsatı" for r in r_list if r.get("tarih")]
            son_tarih = r_list[-1].get("tarih", "")
            metin = f"{bel} İmar Müdürlüğünde yapılan incelemelerde ana taşınmaza ait {', '.join(parcalar)} bulunmaktadır."
        if not it and son_tarih:
            try:
                rdt = datetime.strptime(son_tarih, "%d.%m.%Y")
                bitis = rdt.replace(year=rdt.year + 5).strftime("%d.%m.%Y")
                if (datetime.now() - rdt).days > 1826:
                    metin += f" {son_tarih} tarihli yapı ruhsatının 5 yıllık yasal süresi ({bitis}) dolmuş olmakla birlikte inşaatın tamamlandığı ve olumsuz tutanak bulunmadığı tespit edilmiştir (Eminevim Şartnamesi Md. 113)."
            except Exception: pass
        return metin
    return str(v.get("ruhsat_metni", "")).strip() or f"{bel} İmar Müdürlüğü arşivinde yapı ruhsatı belgesine rastlanmamıştır."

def hazirla(v):
    bel = (str(v.get("ilce", "")).strip().title() + " Belediyesi") if str(v.get("ilce", "")).strip() else "İlgili Belediye"
    v["ruhsat_metni"] = ruhsat_metni_kur(v, bel)
    it, ino = str(v.get("iskan_tarihi", "")).strip(), str(v.get("iskan_no", "")).strip()
    if it and ino: v["iskan_metni"] = f"Değerleme konusu bağımsız bölümün içerisinde yer aldığı yapının tamamı için düzenlenmiş olan {it} tarih ve {ino} sayılı yapı kullanma izin belgesi bulunmaktadır."
    elif not str(v.get("iskan_metni", "")).strip(): v["iskan_metni"] = "Yapı kullanma izin belgesi (iskan) bulunmamaktadır."
    pt = str(v.get("proje_onay_tarihi", "")).strip()
    if pt and not str(v.get("mimari_proje_metni", "")).strip(): v["mimari_proje_metni"] = f"Değerleme konusu taşınmaza ve yer aldığı binaya ait Tapu Müdürlüğünden ve {bel} imar servisinden alınan {pt} onay tarihli mimari projesi bulunmaktadır. Mimari projeye göre taşınmazın bulunduğu vaziyet planına ve kat planına uygun konumda olduğu tespit edilmiştir."
    elif not str(v.get("mimari_proje_metni", "")).strip(): v["mimari_proje_metni"] = "Onaylı mimari projesine ulaşım sağlanamamıştır."
    es, eno, ev, eson = str(v.get("ekb_sinifi", "")).strip(), str(v.get("ekb_no", "")).strip(), str(v.get("ekb_verilis_tarihi", "")).strip(), str(v.get("ekb_gecerlilik_tarihi", "")).strip()
    if eno: v["ekb_metni"] = f"{es} - {eno}" + (f" (Düzenleme: {ev}, Geçerlilik: {eson})" if ev and eson else "")
    elif not str(v.get("ekb_metni", "")).strip(): v["ekb_metni"] = "Enerji Kimlik Belgesi bulunmamaktadır."

    ykb_t, ykb_no = str(v.get("ykb_tarihi", "")).strip(), str(v.get("ykb_no", "")).strip()
    enc_not = str(v.get("encumen_ozeti", "")).strip()
    if ykb_t and ykb_no: v["yapi_kayit_metni"] = f"Binaya ait {ykb_t} tarih ve {ykb_no} belge numaralı Yapı Kayıt Belgesi bulunmaktadır."
    elif enc_not: v["yapi_kayit_metni"] = enc_not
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
                prompt = 'Tum belgelerin TUM SAYFALARINI eksiksiz oku (tarihler GG.AA.YYYY, SN kodlarini sil). JSON dondur: {"il":"","ilce":"","mahalle":"","mevkii":"-","pafta":"","ada":"","parsel":"","parsel_alani":"","tasinmaz_id":"","ana_tasinmaz_vasfi":"","bb_niteligi":"","blok":"","kat":"","bb_no":"","arsa_payi":"","cilt_sayfa":"","yevmiye_tapu_tarihi":"","edinme_sebebi":"","hisse_orani":"","malik_hisse":"","takbis_sorgu_tarihi":"","beyanlar_listesi":[{"aciklama":"","tarih":"","yevmiye":""}],"serhler_listesi":[{"aciklama":"","tarih":"","yevmiye":""}],"irtifaklar_listesi":[{"aciklama":"","tarih":"","yevmiye":""}],"ipotekler_listesi":[{"alacakli":"","bedel":"","derece":"","tarih":"","yevmiye":""}],"eklenti":"-","ruhsatlar_listesi":[{"tarih":"","no":"","tur":"Yeni Yapi / Tadilat / Isim Degisikligi","kat_detay":"","bb_sayisi":"","sinif":"","alan":"","gecerlilik":""}],"proje_onay_tarihi":"","iskan_tarihi":"","iskan_no":"","ekb_sinifi":"","ekb_no":"","ekb_verilis_tarihi":"","ekb_gecerlilik_tarihi":"","ykb_tarihi":"","ykb_no":"","encumen_ozeti":"","imar_belge_tarihi":"","imar_belge_sayisi":"","imar_plan_tarihi":"","imar_lejanti":"","insaat_nizami":"","taks":"-","kaks":"-","hmax":""}'
                icerik = [prompt] + [types.Part.from_bytes(data=p.get_payload(decode=True), mime_type=p.get_content_type() or "application/pdf") for p in msg.iter_parts() if p.get_filename()]
                res = client.models.generate_content(model="gemini-3.5-flash-lite", contents=icerik, config=types.GenerateContentConfig(response_mime_type="application/json"))
                self.send_response(200); self.send_header("Content-Type", "application/json; charset=utf-8"); self.end_headers()
                self.wfile.write(json.dumps(hazirla(json.loads(res.text)), ensure_ascii=False).encode("utf-8"))
            except Exception as e:
                self.send_response(500); self.send_header("Content-Type", "application/json; charset=utf-8"); self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return
        try:
            form = hazirla({k: v[0] for k, v in parse_qs(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"), keep_blank_values=True).items()})
            doc = DocxTemplate("sablon.docx")
            form["musteri_bilgisi"] = f"{form.get('musteri_adi','')}-{form.get('musteri_basvuru_no','')}"
            dosya = f"Rapor_{form.get('ada','0')}_{form.get('parsel','0')}_BB{form.get('bb_no','0')}.docx"
            doc.render(form); doc.save(dosya)
            with open(dosya, "rb") as f: data = f.read()
            self.send_response(200); self.send_header("Content-Type", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"); self.send_header("Content-Disposition", f'attachment; filename="{dosya}"'); self.end_headers(); self.wfile.write(data)
except Exception:
self.send_response(500); self.send_header("Content-type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(f"{traceback.format_exc()}".encode("utf-8"))
HTTPServer(("0.0.0.0", int(os.environ.get("PORT", 10000))), Handler).serve_forever()
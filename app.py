from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs
from email.parser import BytesParser
from email.policy import default
from docxtpl import DocxTemplate, InlineImage
from docx.shared import Mm
from google import genai
from google.genai import types
from eminevim_kurallari import sartname_denetle, ruhsat_olustur
import json, traceback, os

BOS = {"beyanlar_metni": "- Herhangi bir Beyan Kaydı bulunmamaktadır.", "serhler_metni": "- Herhangi bir Şerh Kaydı bulunmamaktadır.", "irtifaklar_metni": "- Herhangi bir İrtifak Kaydı bulunmamaktadır.", "rehinler_metni": "- Herhangi bir Rehin (İpotek) Kaydı bulunmamaktadır.", "eklenti": "-", "mevkii": "-", "taks": "-", "kaks": "-", "hmax": "-", "aykirilik_metni": "Taşınmazın mahallinde yapılan incelemelerde; taşınmazın kat ve alan olarak mimari projesine uygun olduğu tespit edilmiştir."}

def hazirla(v):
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
    il_t, ilce_t, mah_t = str(v.get("il", "")).strip().title(), str(v.get("ilce", "")).strip().title(), str(v.get("mahalle", "")).strip().title()
    kat_raw = str(v.get("kat", "")).strip()
    kat_t = f"{kat_raw}. Kat" if kat_raw.isdigit() else kat_raw.title()
    v["kat"] = kat_t.upper() if kat_raw.isdigit() else v["kat"]
    blk_raw = str(v.get("blok", "")).strip()
    blk_t = f"{blk_raw} Blok, " if blk_raw not in ["", "-"] else ""
    if not str(v.get("calisma_kapsami", "")).strip():
        v["calisma_kapsami"] = f"{il_t} ili, {ilce_t} ilçesi, {mah_t} Mahallesi, {blk_t}{kat_t}, {v.get('bb_no','')} bağımsız bölüm numaralı {str(v.get('bb_niteligi','mesken')).lower()}in güncel piyasa değer tespiti"
    if not str(v.get("acik_adres", "")).strip() and str(v.get("uavt_mahalle", "")).strip():
        u_mah = str(v.get("uavt_mahalle", "")).strip().title()
        u_sok = str(v.get("uavt_sokak", "")).strip().title()
        u_dis = str(v.get("uavt_dis_kapi", "")).strip()
        blk_adr = f"{blk_raw} Blok, " if blk_raw not in ["", "-"] else ""
        v["acik_adres"] = f"{u_mah} Mahallesi, (Tapuda: {mah_t}) {u_sok}, No: {u_dis}, {blk_adr}D: {v.get('bb_no','')} {ilce_t} / {il_t}"
    for ko in ["enlem", "boylam"]:
        if str(v.get(ko, "")).strip():
            try: v[ko] = f"{float(str(v[ko]).replace(',', '.')):.6f}".replace(".", ",")
            except Exception: pass
    v["ozet_ruhsat_x"] = "X" if "bulunmaktadır" in v["ruhsat_metni"] else ""
    v["ozet_iskan_x"] = "X" if "bulunmaktadır" in v["iskan_metni"] else ""
    v["ozet_ykb_x"] = "X" if ("bulunmaktadır" in v["yapi_kayit_metni"] and "bulunmamaktadır" not in v["yapi_kayit_metni"]) else ""
    v["ozet_encumen_x"] = "X" if ("encümen" in v["yapi_kayit_metni"].lower() and "bulunmamaktadır" not in v["yapi_kayit_metni"].lower()) else ""
    sk = v.get("satis_kabiliyeti", "Satılabilir")
    v["sk_satilabilir"], v["sk_alicisi_az"], v["sk_satisi_zor"], v["sk_satilamaz"] = ("☒" if sk=="Satılabilir" else "☐"), ("☒" if sk=="Alıcısı Az" else "☐"), ("☒" if sk=="Satışı Zor" else "☐"), ("☒" if sk=="Satılamaz" else "☐")
    if not str(v.get("ozet_imar_analiz", "")).strip():
        r_list = v.get("ruhsatlar_listesi")
        r_t = r_list[0].get("tarih", "") if isinstance(r_list, list) and r_list else ""
        i_t = str(v.get("iskan_tarihi", "")).strip()
        evrak_cumle = f"{r_t} tarihli yapı ruhsatı ve {i_t} tarihli yapı kullanma izin belgesi ile inşa edilmiştir. " if (r_t and i_t) else ""
        v["ozet_imar_analiz"] = f"Ana gayrimenkul {str(v.get('ana_tasinmaz_vasfi','')).lower()} olarak {evrak_cumle}Taşınmaz parseli mevcut durumda {v.get('insaat_nizami','-').title()}, {v.get('hmax','-').title()} – {v.get('imar_lejanti','-').title()} imarlı olması nedeniyle Ana Gayrimenkulün yeniden inşa edilmesi durumunda bina kat sayısında değişiklik olmayacaktır."
    v["ozet_uzman_gorusu"] = f"Taşınmazın değer tespitinde \"Emsal Karşılaştırma Yöntemi\" kullanılmıştır. Emsal taşınmazlar konu taşınmaza yakın olan ve yakın zamanda satışa söz konusu olmuş taşınmazlardan seçilmiştir. Değerlemeye konu taşınmaz ile emsal taşınmazların benzer özelliklerde ve birbirlerine baz alınabilecek nitelikte olduğu kanaatiyle taşınmaza değer takdirinde bulunmuştur. Değerleme konusu taşınmazın konumu, çevresel özellikleri, yasal ve güncel durumu, günün geçerli piyasa rayiç fiyatlarına göre oluşturulan satış kabiliyeti ve emsal fiyatları göz önüne alınarak değerlendirme yapılmıştır. {v.get('sartname_zorunlu_notlar','')}".strip()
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
                prompt = 'Tum belgelerin TUM SAYFALARINI (TAKBIS, Ruhsat, Iskan, EKB, Imar, UAVT, Zemin) eksiksiz oku (tarihler GG.AA.YYYY, SN kodlarini sil). Imar belgesinde ustteki el yazisini degil alt tablodaki Ins.Nizami (BLOK NIZAM), Kat Adedi (4 KAT) ve Imar Lejanti (KONUT ALANI) degerlerini oku. UAVT ekranindan uavt_no, uavt_mahalle, uavt_sokak, uavt_dis_kapi ayir. Zemin gorselinden enlem ve boylam oku. JSON dondur: {"il":"","ilce":"","mahalle":"","mevkii":"-","pafta":"","ada":"","parsel":"","parsel_alani":"","tasinmaz_id":"","uavt_no":"","uavt_mahalle":"","uavt_sokak":"","uavt_dis_kapi":"","enlem":"","boylam":"","ana_tasinmaz_vasfi":"","bb_niteligi":"","blok":"","kat":"","bb_no":"","arsa_payi":"","cilt_sayfa":"","yevmiye_tapu_tarihi":"","edinme_sebebi":"","hisse_orani":"","malik_hisse":"","takbis_sorgu_tarihi":"","beyanlar_listesi":[{"aciklama":"","tarih":"","yevmiye":""}],"serhler_listesi":[{"aciklama":"","tarih":"","yevmiye":""}],"irtifaklar_listesi":[{"aciklama":"","tarih":"","yevmiye":""}],"ipotekler_listesi":[{"alacakli":"","bedel":"","derece":"","tarih":"","yevmiye":""}],"eklenti":"-","ruhsatlar_listesi":[{"tarih":"","no":"","tur":"","kat_detay":"","bb_sayisi":"","sinif":"","alan":"","gecerlilik":""}],"proje_onay_tarihi":"","iskan_tarihi":"","iskan_no":"","ekb_sinifi":"","ekb_no":"","ekb_verilis_tarihi":"","ekb_gecerlilik_tarihi":"","ykb_tarihi":"","ykb_no":"","encumen_ozeti":"","imar_belge_tarihi":"","imar_belge_sayisi":"","imar_plan_tarihi":"","imar_lejanti":"","insaat_nizami":"","taks":"-","kaks":"-","hmax":""}'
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
                with open("temp_kapak.jpg", "wb") as kf: kf.write(kapak_bytes)
                form["kapak_foto"] = InlineImage(doc, "temp_kapak.jpg", width=Mm(170))
            else: form["kapak_foto"] = ""
            form["musteri_bilgisi"] = f"{form.get('musteri_adi','')}-{form.get('musteri_basvuru_no','')}"
            dosya = f"Rapor_{form.get('ada','0')}_{form.get('parsel','0')}_BB{form.get('bb_no','0')}.docx"
            doc.render(form); doc.save(dosya)
            with open(dosya, "rb") as f: data = f.read()
            self.send_response(200); self.send_header("Content-Type", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"); self.send_header("Content-Disposition", f'attachment; filename="{dosya}"'); self.end_headers(); self.wfile.write(data)
        except Exception:
            self.send_response(500); self.send_header("Content-type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(f"<pre>{traceback.format_exc()}</pre>".encode("utf-8"))

HTTPServer(("0.0.0.0", int(os.environ.get("PORT", 10000))), Handler).serve_forever()

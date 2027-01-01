from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs
from email.parser import BytesParser
from email.policy import default
from docxtpl import DocxTemplate, InlineImage
from docx.shared import Mm
from google import genai
from google.genai import types
from eminevim_kurallari import sartname_denetle, ruhsat_olustur
import json, traceback, os, html, re, io
from PIL import Image

BOS = {
    "beyanlar_metni": "- Herhangi bir Beyan Kaydı bulunmamaktadır.",
    "serhler_metni": "- Herhangi bir Şerh Kaydı bulunmamaktadır.",
    "irtifaklar_metni": "- Herhangi bir İrtifak Kaydı bulunmamaktadır.",
    "rehinler_metni": "- Herhangi bir Rehin (İpotek) Kaydı bulunmamaktadır.",
    "eklenti": "-",
    "mevkii": "-",
    "taks": "-",
    "kaks": "-",
    "hmax": "-",
    "aykirilik_metni": "Taşınmaz kat mülkiyetine esas mimari projesiyle blok, kat, kattaki konum, kullanım alanı ve iç mimari olarak uyumlu şekildedir."
}

def tr_up(s):
    return str(s).replace("i", "İ").replace("ı", "I").upper().strip()

def tr_tit(s):
    return " ".join(w.replace("I", "ı").replace("İ", "i").lower().capitalize() for w in str(s).strip().split())

def hazirla(v):
    r_no = tr_up(v.get("rapor_ref_no", "")).replace("EMİNEVİM", "EMN").replace("EMINEVIM", "EMN").replace("-", "").replace(" ", "")
    if r_no:
        v["rapor_ref_no"] = r_no
    u_no = re.sub(r"[^0-9]", "", str(v.get("musteri_basvuru_no", "")))
    if u_no:
        v["musteri_basvuru_no"] = u_no
    bel = (tr_tit(v.get("ilce", "")) + " Belediyesi") if str(v.get("ilce", "")).strip() else "İlgili Belediye"
    v["ruhsat_metni"] = ruhsat_olustur(v, bel)
    it, ino = str(v.get("iskan_tarihi", "")).strip(), str(v.get("iskan_no", "")).strip()
    if it and ino:
        v["iskan_metni"] = f"Taşınmazın konumlu olduğu ana taşınmaz için düzenlenmiş {it} tarih ve {ino} sayılı yapı kullanma izin belgesi bulunmaktadır."
    elif not str(v.get("iskan_metni", "")).strip():
        v["iskan_metni"] = "Yapı kullanma izin belgesi (iskan) bulunmamaktadır."
    pt = str(v.get("proje_onay_tarihi", "")).strip()
    if pt and not str(v.get("mimari_proje_metni", "")).strip():
        v["mimari_proje_metni"] = f"Değerleme konusu taşınmazın konumlu olduğu ana taşınmaza ait TKGM Web Tapu portalında ve {bel} arşivinde {pt} tarihli mimari proje incelenmiştir."
    elif not str(v.get("mimari_proje_metni", "")).strip():
        v["mimari_proje_metni"] = "Onaylı mimari projesine ulaşım sağlanamamıştır."
    es, eno, ev, eson = str(v.get("ekb_sinifi", "")).strip(), str(v.get("ekb_no", "")).strip(), str(v.get("ekb_verilis_tarihi", "")).strip(), str(v.get("ekb_gecerlilik_tarihi", "")).strip()
    if eno:
        v["ekb_metni"] = f"{es} - {eno}" + (f" (Düzenleme: {ev}, Geçerlilik: {eson})" if ev and eson else "")
    elif not str(v.get("ekb_metni", "")).strip():
        v["ekb_metni"] = "Taşınmazın konumlu olduğu yapıya ait Enerji Kimlik Belgesi bulunmamaktadır."
    if str(v.get("ykb_tarihi", "")).strip() and str(v.get("ykb_no", "")).strip():
        v["yapi_kayit_metni"] = f"Binaya ait {v['ykb_tarihi']} tarih ve {v['ykb_no']} belge numaralı Yapı Kayıt Belgesi bulunmaktadır."
    elif str(v.get("encumen_ozeti", "")).strip():
        v["yapi_kayit_metni"] = str(v["encumen_ozeti"]).strip()
    elif not str(v.get("yapi_kayit_metni", "")).strip():
        v["yapi_kayit_metni"] = "Yapı Kayıt Belgesi-encümen kararı bulunmamaktadır."
    v = sartname_denetle(v)
    for k, val in BOS.items():
        if not str(v.get(k, "")).strip() or str(v.get(k, "")).strip().lower() in ["yok", "yoktur", "none", "null"]:
            v[k] = val
    st = str(v.get("takbis_sorgu_tarihi", "")).strip() or str(v.get("talep_tarihi", "")).strip()
    if v.get("rbt_durumu") == "VAR":
        v["takyidat_aciklama"] = f"{st} tarihinde alınmış olan TAKBİS belgesine göre taşınmazın tapu kaydı üzerinde yukarıda belirtilen takyidat/yasal kayıtlar yer almaktadır. {v.get('sartname_zorunlu_notlar','')}"
    elif "bulunmamaktadır" in v.get("beyanlar_metni", "").lower():
        v["takyidat_aciklama"] = f"{st} tarihinde alınmış olan TAKBİS belgesine göre taşınmazın tapu kaydı üzerinde herhangi bir beyan, şerh, irtifak veya rehin kaydı bulunmadığı öğrenilmiştir. Taşınmazın devrine veya teminata konu edilmesine engel teşkil eden bir kayıt mevcut değildir."
    else:
        bad = "Yönetim Planı beyanı" if "yönetim planı" in v.get("beyanlar_metni", "").lower() else "beyan kaydı"
        v["takyidat_aciklama"] = f"{st} tarihinde alınmış olan TAKBİS belgesine göre taşınmazın tapu kaydı üzerinde, yukarıda belirtilen {bad} dışında herhangi bir şerh, irtifak veya rehin kaydı bulunmadığı öğrenilmiştir. Taşınmazın devrine veya teminata konu edilmesine engel teşkil eden bir kayıt mevcut değildir."
    il_t, ilce_t, mah_t = tr_tit(v.get("il", "")), tr_tit(v.get("ilce", "")), tr_tit(v.get("mahalle", ""))
    kat_raw = str(v.get("kat", "")).strip()
    kat_up = f"{kat_raw}. KAT" if kat_raw.isdigit() else (f"{tr_up(kat_raw)} KAT" if "KAT" not in tr_up(kat_raw) else tr_up(kat_raw))
    kat_t = f"{kat_raw}. Kat" if kat_raw.isdigit() else tr_tit(kat_up)
    v["kat"] = kat_up
    blk_raw = tr_up(v.get("blok", ""))
    mah_up = tr_up(v.get("mahalle", ""))
    if mah_up and "MAHALLESİ" not in mah_up:
        mah_up += " MAHALLESİ"
    v["kapak_satir1"] = f"{tr_up(v.get('il',''))} İLİ / {tr_up(v.get('ilce',''))} İLÇESİ / {mah_up}"
    blk_k = f"{blk_raw} BLOK / " if blk_raw not in ["", "-", "YOK"] else ""
    v["kapak_satir2"] = f"{tr_up(v.get('ada',''))} ADA / {tr_up(v.get('parsel',''))} PARSEL / {blk_k}{kat_up} / {tr_up(v.get('bb_no',''))} NOLU {tr_up(v.get('bb_niteligi','KONUT'))}"
    blk_t = f"{blk_raw} Blok, " if blk_raw not in ["", "-", "YOK"] else ""
    nit_low = tr_up(v.get("bb_niteligi", "MESKEN")).lower()
    nit_ek = "konutun" if "konut" in nit_low else ("dükkanın" if "dükkan" in nit_low else ("işyerinin" if "işyeri" in nit_low else "meskenin"))
    v["calisma_kapsami"] = f"{il_t} ili, {ilce_t} ilçesi, {mah_t} Mahallesi, {v.get('ada','')} Ada, {v.get('parsel','')} Parsel, {blk_t}{kat_t}, {v.get('bb_no','')} bağımsız bölüm numaralı {nit_ek} güncel piyasa değer tespiti."
    if not str(v.get("acik_adres", "")).strip() and str(v.get("uavt_mahalle", "")).strip():
        u_mah = tr_tit(v.get("uavt_mahalle", ""))
        u_sok = tr_tit(v.get("uavt_sokak", ""))
        u_dis = str(v.get("uavt_dis_kapi", "")).strip()
        tapu_not = f" (Tapuda: {mah_t} Mah.)" if (u_mah and mah_t and tr_up(u_mah) != tr_up(mah_t)) else ""
        v["acik_adres"] = f"{u_mah} Mahallesi{tapu_not}, {u_sok}, {blk_t}No: {u_dis}, D: {v.get('bb_no','')} {ilce_t} / {il_t}"
    for ko in ["enlem", "boylam"]:
        if str(v.get(ko, "")).strip():
            try:
                v[ko] = f"{float(str(v[ko]).replace(',', '.')):.6f}"
            except Exception:
                pass
    v["ozet_ruhsat_x"] = "☒" if "bulunmaktadır" in v["ruhsat_metni"] else "☐"
    v["ozet_iskan_x"] = "☒" if "bulunmaktadır" in v["iskan_metni"] else "☐"
    v["ozet_ykb_x"] = "☒" if ("bulunmaktadır" in v["yapi_kayit_metni"] and "bulunmamaktadır" not in v["yapi_kayit_metni"]) else "☐"
    v["ozet_encumen_x"] = "☒" if ("encümen" in v["yapi_kayit_metni"].lower() and "bulunmamaktadır" not in v["yapi_kayit_metni"].lower()) else "☐"
    sk = v.get("satis_kabiliyeti", "Satılabilir")
    v["sk_satilabilir"] = "☒" if sk == "Satılabilir" else "☐"
    v["sk_alicisi_az"] = "☒" if sk == "Alıcısı Az" else "☐"
    v["sk_satisi_zor"] = "☒" if sk == "Satışı Zor" else "☐"
    v["sk_satilamaz"] = "☒" if sk == "Satılamaz" else "☐"
    if not str(v.get("ozet_imar_analiz", "")).strip():
        v["ozet_imar_analiz"] = f"Taşınmaz Parseli mevcut durumda {tr_tit(v.get('insaat_nizami','-'))}, {tr_tit(v.get('hmax','-'))} – {tr_tit(v.get('imar_lejanti','-'))} imarlı olması nedeniyle Ana Gayrimenkulün yeniden inşa edilmesi durumunda bina kat sayısında azalma olmayacaktır."
    v["ozet_uzman_gorusu"] = f"Taşınmazın değer tespitinde \"Emsal Karşılaştırma Yöntemi\" kullanılmıştır. Emsal taşınmazlar konu taşınmaza yakın olan ve yakın zamanda satışa söz konusu olmuş taşınmazlardan seçilmiştir. Değerlemeye konu taşınmaz ile emsal taşınmazların benzer özelliklerde ve birbirlerine baz alınabilecek nitelikte olduğu kanaatiyle taşınmaza değer takdirinde bulunmuştur. {v.get('sartname_zorunlu_notlar','')}".strip()
    return v

OCR_PROMPT = (
    "Tum belgelerin TUM SAYFALARINI (Talep Kapagi, Tahsisat Talep Dilekcesi, TAKBIS, Ruhsat, Iskan, EKB, Imar, UAVT, Zemin) eksiksiz oku. "
    "Tarihler GG.AA.YYYY olsun, SN kodlarini sil. Talep Kapagindan TALEP NO alanini rapor_ref_no, TALEP TARIHI alanini talep_tarihi, "
    "MUSTERI ADI alanini musteri_adi olarak oku. Tahsisat Talep Dilekcesinden nolu uyenizim ifadesindeki uye numarasini musteri_basvuru_no olarak oku. "
    "UAVT ekranindan uavt_no, uavt_mahalle, uavt_sokak, uavt_dis_kapi ayir. TKGM Parsel Sorgu gorselinden enlem ve boylam oku. "
    "JSON anahtarlari: rapor_ref_no, musteri_basvuru_no, musteri_adi, talep_tarihi, il, ilce, mahalle, mevkii, pafta, ada, parsel, "
    "parsel_alani, tasinmaz_id, uavt_no, uavt_mahalle, uavt_sokak, uavt_dis_kapi, enlem, boylam, ana_tasinmaz_vasfi, bb_niteligi, "
    "blok, kat, bb_no, arsa_payi, cilt_sayfa, yevmiye_tapu_tarihi, edinme_sebebi, hisse_orani, malik_hisse, takbis_sorgu_tarihi, "
    "beyanlar_listesi, serhler_listesi, irtifaklar_listesi, ipotekler_listesi, eklenti, ruhsatlar_listesi, proje_onay_tarihi, "
    "iskan_tarihi, iskan_no, ekb_sinifi, ekb_no, ekb_verilis_tarihi, ekb_gecerlilik_tarihi, ykb_tarihi, ykb_no, encumen_ozeti, "
    "imar_belge_tarihi, imar_belge_sayisi, imar_plan_tarihi, imar_lejanti, insaat_nizami, taks, kaks, hmax."
)

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/html; charset=utf-8")
        self.end_headers()
        with open("arayuz.html", "rb") as f:
            self.wfile.write(f.read())
def do_POST(self):
if self.path == "/ocr-oku":
try:
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
raw = self.rfile.read(int(self.headers["Content-Length"]))
nl = chr(13) + chr(10)
msg = BytesParser(policy=default).parsebytes(("Content-Type: " + self.headers["Content-Type"] + nl + nl).encode("utf-8") + raw)
icerik = [OCR_PROMPT] + [types.Part.from_bytes(data=p.get_payload(decode=True), mime_type=p.get_content_type() or "application/pdf") for p in msg.iter_parts() if p.get_filename()]
res = client.models.generate_content(model="gemini-3.5-flash-lite", contents=icerik, config=types.GenerateContentConfig(response_mime_type="application/json"))
self.send_response(200)
self.send_header("Content-Type", "application/json; charset=utf-8")
self.end_headers()
self.wfile.write(json.dumps(hazirla(json.loads(res.text)), ensure_ascii=False).encode("utf-8"))
except Exception as e:
self.send_response(500)
self.send_header("Content-Type", "application/json; charset=utf-8")
self.end_headers()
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
if part.get_filename() and name == "kapak_foto_dosya":
kapak_bytes = part.get_payload(decode=True)
elif name:
form[name] = part.get_payload(decode=True).decode("utf-8", errors="ignore")
else:
form = {k: v[0] for k, v in parse_qs(raw.decode("utf-8"), keep_blank_values=True).items()}
form = hazirla(form)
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
self.end_headers()
self.wfile.write(data)
except Exception:
self.send_response(500)
self.send_header("Content-type", "text/html; charset=utf-8")
self.end_headers()
self.wfile.write(f"{html.escape(traceback.format_exc())}".encode("utf-8"))
HTTPServer(("0.0.0.0", int(os.environ.get("PORT", 10000))), Handler).serve_forever()

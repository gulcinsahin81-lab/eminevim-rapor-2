import re, json

BOS = {"beyanlar_metni": "- Herhangi bir Beyan Kaydı bulunmamaktadır.", "serhler_metni": "- Herhangi bir Şerh Kaydı bulunmamaktadır.", "irtifaklar_metni": "- Herhangi bir İrtifak Kaydı bulunmamaktadır.", "rehinler_metni": "- Herhangi bir Rehin (İpotek) Kaydı bulunmamaktadır.", "eklenti": "-", "mevkii": "-", "taks": "-", "kaks": "-", "hmax": "-", "aykirilik_metni": "Taşınmaz kat mülkiyetine esas mimari projesiyle blok, kat, kattaki konum, kullanım alanı ve iç mimari olarak uyumlu şekildedir."}

def tr_up(s): return str(s).replace("i", "İ").replace("ı", "I").upper().strip()
def tr_tit(s): return " ".join(w.replace("I", "ı").replace("İ", "i").lower().capitalize() for w in str(s).strip().split())

def _liste(val):
    if isinstance(val, str) and val.strip().startswith("["):
        try: val = json.loads(val)
        except Exception: pass
    return [val] if isinstance(val, dict) else ([x for x in val if isinstance(x, (dict, str))] if isinstance(val, list) else [])

def sartname_denetle(v):
    b_list, s_list, i_list, r_list = _liste(v.get("beyanlar_listesi")), _liste(v.get("serhler_listesi")), _liste(v.get("irtifaklar_listesi")), _liste(v.get("ipotekler_listesi"))
    if b_list: v["beyanlar_metni"] = "\n".join((f"- {x.get('aciklama','')} (Tarih: {x.get('tarih','')}, Yevmiye: {x.get('yevmiye','')})" if isinstance(x, dict) else f"- {x}") for x in b_list)
    if s_list: v["serhler_metni"] = "\n".join((f"- {x.get('aciklama','')} (Tarih: {x.get('tarih','')}, Yevmiye: {x.get('yevmiye','')})" if isinstance(x, dict) else f"- {x}") for x in s_list)
    if i_list: v["irtifaklar_metni"] = "\n".join((f"- {x.get('aciklama','')} (Tarih: {x.get('tarih','')}, Yevmiye: {x.get('yevmiye','')})" if isinstance(x, dict) else f"- {x}") for x in i_list)
    if r_list: v["rehinler_metni"] = "\n".join((f"- Alacaklı: {x.get('alacakli','')}, Bedel: {x.get('bedel','')}, Derece: {x.get('derece','')} (Tarih: {x.get('tarih','')}, Yevmiye: {x.get('yevmiye','')})" if isinstance(x, dict) else f"- {x}") for x in r_list)
    tum = (str(v.get("beyanlar_metni","")) + " " + str(v.get("serhler_metni",""))).lower()
    v["rbt_durumu"] = "VAR" if any(k in tum for k in ["haciz", "ihtiyati", "kamulaştırma", "riskli yapı", "şerh"]) else "YOK"
    v["sartname_zorunlu_notlar"] = "Tapu kaydındaki şerh/beyanlar taşınmazın değerini ve satılabilirliğini etkileyebilecek nitelikte olup hukuki süreç takip edilmelidir." if v["rbt_durumu"] == "VAR" else ""
    return v

def ruhsat_olustur(v, bel):
    rl = _liste(v.get("ruhsatlar_listesi"))
    if rl:
        satirlar = [(f"Taşınmazın konumlu olduğu ana taşınmaza ait {bel} tarafından düzenlenmiş {r.get('tarih','')} tarih ve {r.get('no','')} sayılı {r.get('tur','Yeni Yapı Ruhsatı')} bulunmaktadır." if isinstance(r, dict) else str(r)) for r in rl]
        return " ".join(satirlar)
    return str(v.get("ruhsat_metni", "")).strip() or "Yapı ruhsatına ulaşım sağlanamamıştır."

def hazirla(v):
    if not isinstance(v, dict): return {}
    birlesik = str(v.get("blok_kat_giris_bb", "")).strip()
    if "/" in birlesik:
        parcalar = [p.strip() for p in birlesik.split("/")]
        if len(parcalar) >= 1 and not str(v.get("blok", "")).strip(): v["blok"] = parcalar[0]
        if len(parcalar) >= 2 and not str(v.get("kat", "")).strip(): v["kat"] = parcalar[1]
        if len(parcalar) >= 3 and not str(v.get("giris", "")).strip(): v["giris"] = parcalar[2]
        if len(parcalar) >= 4 and not str(v.get("bb_no", "")).strip(): v["bb_no"] = parcalar[3]
    r_no = tr_up(v.get("rapor_ref_no", "")).replace("EMİNEVİM", "EMN").replace("EMINEVIM", "EMN").replace("-", "").replace(" ", "")
    if r_no: v["rapor_ref_no"] = r_no
    u_no = re.sub(r"[^0-9]", "", str(v.get("musteri_basvuru_no", "")))
    if u_no: v["musteri_basvuru_no"] = u_no
    bel = (tr_tit(v.get("ilce", "")) + " Belediyesi") if str(v.get("ilce", "")).strip() else "İlgili Belediye"
    v["ruhsat_metni"] = ruhsat_olustur(v, bel)
    it, ino = str(v.get("iskan_tarihi", "")).strip(), str(v.get("iskan_no", "")).strip()
    v["iskan_metni"] = f"Taşınmazın konumlu olduğu ana taşınmaz için düzenlenmiş {it} tarih ve {ino} sayılı yapı kullanma izin belgesi bulunmaktadır." if (it and ino) else (str(v.get("iskan_metni", "")).strip() or "Yapı kullanma izin belgesi (iskan) bulunmamaktadır.")
    pt = str(v.get("proje_onay_tarihi", "")).strip()
    v["mimari_proje_metni"] = f"Değerleme konusu taşınmazın konumlu olduğu ana taşınmaza ait TKGM Web Tapu portalında ve {bel} arşivinde {pt} tarihli mimari proje incelenmiştir." if pt else (str(v.get("mimari_proje_metni", "")).strip() or "Onaylı mimari projesine ulaşım sağlanamamıştır.")
    es, eno, ev, eson = str(v.get("ekb_sinifi", "")).strip(), str(v.get("ekb_no", "")).strip(), str(v.get("ekb_verilis_tarihi", "")).strip(), str(v.get("ekb_gecerlilik_tarihi", "")).strip()
    v["ekb_metni"] = (f"{es} - {eno}" + (f" (Düzenleme: {ev}, Geçerlilik: {eson})" if ev and eson else "")) if eno else (str(v.get("ekb_metni", "")).strip() or "Taşınmazın konumlu olduğu yapıya ait Enerji Kimlik Belgesi bulunmamaktadır.")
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
    il_t, ilce_t, mah_t = tr_tit(v.get("il", "")), tr_tit(v.get("ilce", "")), tr_tit(v.get("mahalle", ""))
    kat_raw = str(v.get("kat", "")).strip()
    if kat_raw:
        kat_up = f"{kat_raw}. KAT" if kat_raw.isdigit() else (f"{tr_up(kat_raw)} KAT" if "KAT" not in tr_up(kat_raw) else tr_up(kat_raw))
        kat_t = f"{kat_raw}. Kat" if kat_raw.isdigit() else tr_tit(kat_up)
    else:
        kat_up, kat_t = "-", "-"
    v["kat"] = kat_up
    blk_clean = re.sub(r"\bBLOK\b", "", tr_up(v.get("blok", ""))).strip(" .-/,")
    blk_clean = "" if blk_clean in ["", "-", "YOK", "NONE", "NULL", "ANA"] else blk_clean
    v["blok"] = blk_clean if blk_clean else "-"
    giris_clean = tr_up(v.get("giris", "")).strip(" .-/,")
    v["giris"] = giris_clean if giris_clean not in ["", "YOK", "NONE", "NULL"] else "-"
    bb_clean = tr_up(v.get("bb_no", "")).strip(" .-/,")
    v["bb_no"] = bb_clean if bb_clean else "-"
    v["blok_kat_giris_bb"] = f"{v['blok']} / {kat_up} / {v['giris']} / {v['bb_no']}"
    mah_up = tr_up(v.get("mahalle", ""))
    if mah_up and "MAHALLESİ" not in mah_up: mah_up += " MAHALLESİ"
    v["kapak_satir1"] = f"{tr_up(v.get('il',''))} İLİ / {tr_up(v.get('ilce',''))} İLÇESİ / {mah_up}"
    blk_k = f"{blk_clean} BLOK / " if blk_clean else ""
    v["kapak_satir2"] = f"{tr_up(v.get('ada',''))} ADA / {tr_up(v.get('parsel',''))} PARSEL / {blk_k}{kat_up} / {v['bb_no']} NOLU {tr_up(v.get('bb_niteligi','KONUT'))}"
    blk_t = f"{blk_clean} Blok, " if blk_clean else ""
    nit_low = tr_up(v.get("bb_niteligi", "MESKEN")).lower()
    nit_ek = "konutun" if "konut" in nit_low else ("dükkanın" if "dükkan" in nit_low else ("işyerinin" if "işyeri" in nit_low else "meskenin"))
    v["calisma_kapsami"] = f"{il_t} ili, {ilce_t} ilçesi, {mah_t} Mahallesi, {v.get('ada','')} Ada, {v.get('parsel','')} Parsel, {blk_t}{kat_t}, {v['bb_no']} bağımsız bölüm numaralı {nit_ek} güncel piyasa değer tespiti."
    if not str(v.get("acik_adres", "")).strip() and str(v.get("uavt_mahalle", "")).strip():
        u_mah, u_sok, u_dis = tr_tit(v.get("uavt_mahalle", "")), tr_tit(v.get("uavt_sokak", "")), str(v.get("uavt_dis_kapi", "")).strip()
        tapu_not = f" (Tapuda: {mah_t} Mah.)" if (u_mah and mah_t and tr_up(u_mah) != tr_up(mah_t)) else ""
        v["acik_adres"] = f"{u_mah} Mahallesi{tapu_not}, {u_sok}, {blk_t}No: {u_dis}, D: {v['bb_no']} {ilce_t} / {il_t}"
    for ko in ["enlem", "boylam"]:
        if str(v.get(ko, "")).strip():
            try: v[ko] = f"{float(str(v[ko]).replace(',', '.')):.6f}"
            except Exception: pass
    v["ozet_ruhsat_x"] = "■" if "bulunmaktadır" in v["ruhsat_metni"] else "□"
    v["ozet_iskan_x"] = "■" if "bulunmaktadır" in v["iskan_metni"] else "□"
    v["ozet_ykb_x"] = "■" if ("bulunmaktadır" in v["yapi_kayit_metni"] and "bulunmamaktadır" not in v["yapi_kayit_metni"]) else "□"
    v["ozet_encumen_x"] = "■" if ("encümen" in v["yapi_kayit_metni"].lower() and "bulunmamaktadır" not in v["yapi_kayit_metni"].lower()) else "□"
    sk = v.get("satis_kabiliyeti", "Satılabilir")
    v["sk_satilabilir"], v["sk_alicisi_az"], v["sk_satisi_zor"], v["sk_satilamaz"] = ("■" if sk=="Satılabilir" else "□"), ("■" if sk=="Alıcısı Az" else "□"), ("■" if sk=="Satışı Zor" else "□"), ("■" if sk=="Satılamaz" else "□")
    if not str(v.get("ozet_imar_analiz", "")).strip(): v["ozet_imar_analiz"] = f"Taşınmaz Parseli mevcut durumda {tr_tit(v.get('insaat_nizami','-'))}, {tr_tit(v.get('hmax','-'))} – {tr_tit(v.get('imar_lejanti','-'))} imarlı olması nedeniyle Ana Gayrimenkulün yeniden inşa edilmesi durumunda bina kat sayısında azalma olmayacaktır."
    v["ozet_uzman_gorusu"] = f"Taşınmazın değer tespitinde Emsal Karşılaştırma Yöntemi kullanılmıştır. Emsal taşınmazlar konu taşınmaza yakın olan ve yakın zamanda satışa söz konusu olmuş taşınmazlardan seçilmiştir. Değerlemeye konu taşınmaz ile emsal taşınmazların benzer özelliklerde ve birbirlerine baz alınabilecek nitelikte olduğu kanaatiyle taşınmaza değer takdirinde bulunmuştur. {v.get('sartname_zorunlu_notlar','')}".strip()
    return v
    ---

### Adım 2: GitHub'da `app.py` Dosyasını Güncelleyin (TAKBİS Sütun Eşleştirme Korumalı)
GitHub'da **`app.py`** dosyasını açıp içindeki her şeyi silin, aşağıdakini yapıştırıp **Commit changes** deyin:

```python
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
3) TAKBIS TAPU KAYIT ORNEGI tablosundan (sutun basliklarini dikkatle ayir):
- il, ilce, mahalle, mevkii, pafta, ada, parsel
- parsel_alani: 'Ana Tasinmaz Bilgileri' tablosundaki 'Yuzolcumu' (m2) degeri (orn: 1.245,50 - arsa payi veya bb alani ile karistirma!)
- tasinmaz_id: Zemin / Tasinmaz No
- ana_tasinmaz_vasfi: 'Ana Tasinmaz Nitelik' sutunu (orn: 5 KATLI BETONARME APARTMAN VE ARSASI)
- blok_kat_giris_bb: 'Bagimsiz Bolum Bilgileri' tablosundaki 'Blok/Kat/Giris/BBNo' hucresinin tam metni (orn: A2/ZEMIN/-/4)
- blok: 'Blok/Kat/Giris/BBNo' icindeki BLOK degeri (orn: A2, A, B, 1 - yoksa bos birak)
- kat: 'Blok/Kat/Giris/BBNo' icindeki KAT degeri (orn: ZEMIN, 1, 2, BODRUM)
- giris: 'Blok/Kat/Giris/BBNo' icindeki GIRIS degeri (yoksa -)
- bb_no: 'Blok/Kat/Giris/BBNo' icindeki BBNo degeri (orn: 4)
- bb_niteligi: 'Bagimsiz Bolum Bilgileri' tablosundaki 'Bagimsiz Bolum Nitelik' sutunu (orn: MESKEN, KONUT, DUKKAN - Ana Tasinmaz Nitelik ile karistirma!)
- arsa_payi: 'Arsa Pay/Payda' sutunu (orn: 18/340)
- cilt_sayfa: Cilt / Sayfa No
- malik_hisse: Malik Adi Soyadi
- hisse_orani: Malik Hisse Orani (orn: 1/1, Tam)
- edinme_sebebi: Edinme Sebebi (orn: Satis, Kat Irtifaki)
- yevmiye_tapu_tarihi: Tapu Tarihi ve Yevmiye No
- takbis_sorgu_tarihi: Belge uzerindeki sorgu veya olusturma tarihi
- beyanlar_listesi, serhler_listesi, irtifaklar_listesi: [{"aciklama": "...", "tarih": "...", "yevmiye": "..."}]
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
                model="gemini-3.5-flash-lite",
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

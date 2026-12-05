from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs
from email.parser import BytesParser
from email.policy import default
from datetime import datetime
from docxtpl import DocxTemplate
from google import genai
from google.genai import types
import json, traceback, os

STANDART_TAKYIDAT = {
    "beyanlar_metni": "- Herhangi bir Beyan Kaydı bulunmamaktadır.",
    "serhler_metni": "- Herhangi bir Şerh Kaydı bulunmamaktadır.",
    "irtifaklar_metni": "- Herhangi bir İrtifak Kaydı bulunmamaktadır.",
    "rehinler_metni": "- Herhangi bir Rehin (İpotek) Kaydı bulunmamaktadır.",
    "eklenti": "-"
}

EMINEVIM_MATRIS = [
    {"madde": 1, "anahtar": ["yönetim planı", "eklenti"], "yasal": True, "satis": "Satılabilir", "rbt": "YOK", "not": ""},
    {"madde": 2, "anahtar": ["otopark şerhi"], "yasal": True, "satis": "Satılabilir", "rbt": "YOK", "not": ""},
    {"madde": 3, "anahtar": ["ipotek"], "yasal": True, "satis": "Alıcısı Az", "rbt": "VAR", "not": "Taşınmaz üzerindeki ipoteğin fekki (kaldırılması) koşuluyla satışa ve teminata konu edilmesinde sakınca bulunmamaktadır."},
    {"madde": 4, "anahtar": ["icrai haciz", "ihtiyati haciz", "satış vaadi", "150/c"], "yasal": True, "satis": "Satışı Zor", "rbt": "VAR", "not": "Tapu kaydında yer alan haciz/satışa arz şerhi kaldırılmadığı sürece taşınmazın devri ve teminata konu edilmesi risk teşkil etmektedir."},
    {"madde": 5, "anahtar": ["kamu haczi"], "yasal": True, "satis": "Satılamaz", "rbt": "VAR", "not": "Taşınmaz üzerinde Kamu Haczi bulunmakta olup terkin edilmediği sürece satılamaz niteliktedir."},
    {"madde": 6, "anahtar": ["ihtiyati tedbir", "tedbir"], "yasal": True, "satis": "Satılamaz", "rbt": "VAR", "not": "Taşınmaz üzerinde İhtiyati Tedbir şerhi bulunmakta olup mahkeme kararı ile kaldırılmadığı sürece devri mümkün değildir."},
    {"madde": 8, "anahtar": ["kira şerhi"], "yasal": True, "satis": "Alıcısı Az", "rbt": "VAR", "not": "Tapu kaydında kira şerhi bulunmakta olup kullanım ve pazarlanabilirlik kabiliyetini sınırlandırmaktadır."},
    {"madde": 9, "anahtar": ["vakıf şerhi", "vakıf"], "yasal": True, "satis": "Satılamaz", "rbt": "VAR", "not": "Vakıf şerhi bulunması nedeniyle satış kabiliyeti Satılamaz olarak değerlendirilmiştir."},
    {"madde": 11, "anahtar": ["izale-i şuyu", "ortaklığın giderilmesi"], "yasal": True, "satis": "Satışı Zor", "rbt": "VAR", "not": "Ortaklığın giderilmesi (İzale-i Şuyu) davası şerhi bulunmaktadır."},
    {"madde": 25, "anahtar": ["intifa"], "yasal": True, "satis": "Satışı Zor", "rbt": "VAR", "not": "Taşınmaz üzerinde İntifa Hakkı şerhi bulunması nedeniyle tam mülkiyet kullanımı kısıtlıdır."},
    {"madde": 28, "anahtar": ["hisseli"], "yasal": True, "satis": "Alıcısı Az", "rbt": "VAR", "not": "Tamamının teminat altına alınması koşuluyla satılabilir nitelikte olup, hisse bazında satışı güçtür."},
    {"madde": 31, "anahtar": ["kat karşılığı"], "yasal": True, "satis": "Satışı Zor", "rbt": "VAR", "not": "Kat Karşılığı İnşaat Hakkı Şerhinin terkin edilmesi önerilmektedir."},
    {"madde": 38, "anahtar": ["riskli yapı"], "yasal": True, "satis": "Satışı Zor", "rbt": "VAR", "not": "6306 sayılı Kanun kapsamında Riskli Yapı belirtmesi bulunmaktadır."},
    {"madde": 45, "anahtar": ["aile konutu"], "yasal": True, "satis": "Alıcısı Az", "rbt": "VAR", "not": "Aile bireylerinin onayının bulunması koşuluyla satılabilir niteliktedir."},
    {"madde": 49, "anahtar": ["bağış", "hibe"], "yasal": True, "satis": "Alıcısı Az", "rbt": "VAR", "not": "Hem satıcıdan hem bağışçıdan sürece ilişkin ileride herhangi bir hak iddia etmeyeceğine ve bağışlananı geri alma yönündeki dava haklarından feragat ettiğine dair yazılı taahhütname alınması önerilmektedir."},
    {"madde": 100, "anahtar": ["yapı kayıt belgesi", "geçici 16"], "yasal": True, "satis": "Alıcısı Az", "rbt": "VAR", "not": "İmar Barışı kapsamında (3194 sayılı yasanın geçici 16.maddesi gereğince) kat mülkiyetine geçilen binalar yapı denetime tabi değildir. Binanın Yapı Kullanma İzin Belgesi (İskan) bulunmamaktadır."}
]

SATIS_SIRASI = ["Satılabilir", "Alıcısı Az", "Satışı Zor", "Satılamaz"]

def ruhsat_suresi_kontrol(veri):
    r_str = str(veri.get("ruhsat_tarihi", "")).strip()
    i_str = str(veri.get("iskan_tarihi", "")).strip()
    if not r_str:
        return "", None
    if i_str:
        return f"Yapı {i_str} tarihinde Yapı Kullanma İzin Belgesi (İskan) almış olduğundan 5 yıllık yasal ruhsat süresi içinde tamamlanmıştır.", None
    try:
        r_dt = datetime.strptime(r_str, "%d.%m.%Y")
        bitis = r_dt.replace(year=r_dt.year + 5).strftime("%d.%m.%Y")
        if (datetime.now() - r_dt).days <= 1826:
            return f"{r_str} tarihli yapı ruhsatının 5 yıllık yasal süresi ({bitis} tarihine kadar) henüz dolmamıştır.", None
        yorum = f"{r_str} tarihli yapı ruhsatının 5 yıllık yasal süresi ({bitis}) dolmuş olmakla birlikte; inşaatın tamamlandığı, oturumun başladığı ve olumsuz bir tutanak bulunmadığı tespit edilmiştir (Eminevim Şartnamesi Md. 113)."
        kural = {"madde": 113, "yasal": True, "satis": "Satılabilir", "rbt": "YOK", "not": "Ruhsat süresi dolmuş ancak inşaat tamamlanmış ve oturum başlamış olduğundan Yasal Durum Değeri takdir edilmiştir (Md. 113)."}
        return yorum, kural
    except Exception:
        return "", None

def veriyi_hazirla(veri):
    for alan, varsayilan in STANDART_TAKYIDAT.items():
        deger = str(veri.get(alan, "")).strip()
        if not deger or deger.lower() in ["yok", "yoktur", "bulunmamaktadır", "bulunmamaktadir", "none", "null", "-"]:
            veri[alan] = varsayilan
    if not str(veri.get("mevkii", "")).strip():
        veri["mevkii"] = "-"

    belediye = str(veri.get("ilce", "")).strip().title()
    belediye = (belediye + " Belediyesi") if belediye else "İlgili Belediye"

    r_tarih = str(veri.get("ruhsat_tarihi", "")).strip()
    r_no = str(veri.get("ruhsat_no", "")).strip()
    if r_tarih and r_no:
        veri["ruhsat_metni"] = f"{belediye} İmar Müdürlüğü arşivinde yapılan incelemelerde, gayrimenkulün içinde bulunduğu binaya ait {r_tarih} tarih ve {r_no} nolu yapı ruhsatı belgesi düzenlendiği öğrenilmiştir."
    elif not str(veri.get("ruhsat_metni", "")).strip():
        veri["ruhsat_metni"] = f"{belediye} İmar Müdürlüğü arşivinde yapılan incelemelerde, gayrimenkulün içinde bulunduğu binaya ait yapı ruhsatı belgesine rastlanmamıştır."

    i_tarih = str(veri.get("iskan_tarihi", "")).strip()
    i_no = str(veri.get("iskan_no", "")).strip()
    if i_tarih and i_no:
        veri["iskan_metni"] = f"Değerleme konusu bağımsız bölümün içerisinde yer aldığı yapının tamamı için düzenlenmiş olan {i_tarih} onay tarihli ve {i_no} belge numaralı yapı kullanma izin belgesi bulunmaktadır."
    elif not str(veri.get("iskan_metni", "")).strip():
        veri["iskan_metni"] = "Değerleme konusu taşınmazın yer aldığı yapıya ait yapı kullanma izin belgesi (iskan) bulunmamaktadır."

    p_tarih = str(veri.get("proje_onay_tarihi", "")).strip() or r_tarih
    blok = str(veri.get("blok", "")).strip()
    bb_no = str(veri.get("bb_no", "")).strip()
    if p_tarih and not str(veri.get("mimari_proje_metni", "")).strip():
        veri["mimari_proje_metni"] = f"{belediye} İmar Müdürlüğü arşivi ile WEB Tapu Portalı üzerinden yapılan incelemelerde gayrimenkulün içinde bulunduğu binaya ait {p_tarih} onay tarihli mimari projesi ve vaziyet planı incelenmiş, {blok} Blok {bb_no} bağımsız bölüm nolu taşınmazın konumu doğru olarak teyit edilmiştir."
    elif not str(veri.get("mimari_proje_metni", "")).strip():
        veri["mimari_proje_metni"] = "Onaylı mimari projesine ulaşım sağlanamamıştır."

    ekb_sinif = str(veri.get("ekb_sinifi", "")).strip()
    ekb_no = str(veri.get("ekb_no", "")).strip()
    ekb_ver = str(veri.get("ekb_verilis_tarihi", "")).strip()
    ekb_son = str(veri.get("ekb_gecerlilik_tarihi", "")).strip()
    if ekb_no:
        tarih_ek = f" (Düzenleme Tarihi: {ekb_ver}, Son Geçerlilik Tarihi: {ekb_son})" if (ekb_ver and ekb_son) else ""
        veri["ekb_metni"] = f"{ekb_sinif} sınıfı / {ekb_no}{tarih_ek}"
    elif not str(veri.get("ekb_metni", "")).strip():
        veri["ekb_metni"] = "Enerji Kimlik Belgesi bulunmamaktadır."

    if not str(veri.get("yapi_kayit_metni", "")).strip():
        veri["yapi_kayit_metni"] = "Yapı Kayıt Belgesi bulunmamaktadır."

    for k in ["taks", "kaks", "hmax", "imar_lejanti", "insaat_nizami"]:
        if not str(veri.get(k, "")).strip():
            veri[k] = "-"

    im_tarih = str(veri.get("imar_belge_tarihi", "")).strip()
    im_sayi = str(veri.get("imar_belge_sayisi", "")).strip()
    plan_tarih = str(veri.get("imar_plan_tarihi", "")).strip()
    ada = str(veri.get("ada", "")).strip()
    parsel = str(veri.get("parsel", "")).strip()
    lejant = veri.get("imar_lejanti", "-")
    nizam = veri.get("insaat_nizami", "-")
    hmax = veri.get("hmax", "-")
    if im_tarih and im_sayi and not str(veri.get("imar_aciklama", "")).strip():
        veri["imar_aciklama"] = f"{belediye} İmar ve Şehircilik Müdürlüğü arşiv dosyasında yer alan {im_tarih} tarih ve {im_sayi} sayılı imar durumu belgesine göre değerleme konusu taşınmazın yer aldığı {ada} ada {parsel} parsel, {plan_tarih} onay tarihli imar planı kapsamında \"{lejant.title()}, {nizam.title()}, {hmax.lower()}\" yapılaşma koşullarına sahiptir. Mevcut yapı imar durumuna uygundur."

    taranan = f"{veri.get('beyanlar_metni','')} {veri.get('serhler_metni','')} {veri.get('irtifaklar_metni','')} {veri.get('rehinler_metni','')} {veri.get('edinme_sebebi','')} {veri.get('yapi_kayit_metni','')}".lower()
    hisse = str(veri.get("hisse_orani", "1/1")).strip()
    if hisse and hisse not in ["1/1", "1", "tam", ""]:
        taranan += " hisseli"

    satis_idx = 0
    yasal_ok = True
    rbt = "YOK"
    notlar = []
    maddeler = []

    for kural in EMINEVIM_MATRIS:
        if any(kw in taranan for kw in kural["anahtar"]):
            maddeler.append(f"Madde {kural['madde']}")
            if not kural["yasal"]:

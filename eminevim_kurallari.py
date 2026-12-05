# eminevim_kurallari.py — Eminevim 121 Maddelik Değerleme Şartnamesi Kural Motoru
from datetime import datetime

EMINEVIM_TAKYIDAT_MATRISI = [
    {"madde": 1, "anahtar": ["yönetim planı", "eklenti"], "yasal_deger": True, "satis": "Satılabilir", "rbt": "YOK", "zorunlu_not": ""},
    {"madde": 2, "anahtar": ["otopark şerhi"], "yasal_deger": True, "satis": "Satılabilir", "rbt": "YOK", "zorunlu_not": ""},
    {"madde": 7, "anahtar": ["tek ", "tedaş", "trafo"], "yasal_deger": True, "satis": "Satılabilir", "rbt": "YOK", "zorunlu_not": ""},
    {"madde": 3, "anahtar": ["ipotek"], "yasal_deger": True, "satis": "Alıcısı Az", "rbt": "VAR",
     "zorunlu_not": "Taşınmaz üzerindeki ipoteğin fekki (kaldırılması) koşuluyla satışa ve teminata konu edilmesinde sakınca bulunmamaktadır."},
    {"madde": 4, "anahtar": ["icrai haciz", "ihtiyati haciz", "satış vaadi", "150/c"], "yasal_deger": True, "satis": "Satışı Zor", "rbt": "VAR",
     "zorunlu_not": "Tapu kaydında yer alan haciz/satışa arz şerhi kaldırılmadığı sürece taşınmazın devri ve teminata konu edilmesi risk teşkil etmektedir."},
    {"madde": 5, "anahtar": ["kamu haczi"], "yasal_deger": True, "satis": "Satılamaz", "rbt": "VAR",
     "zorunlu_not": "Taşınmaz üzerinde Kamu Haczi bulunmakta olup terkin edilmediği sürece satılamaz niteliktedir."},
    {"madde": 6, "anahtar": ["ihtiyati tedbir", "tedbir"], "yasal_deger": True, "satis": "Satılamaz", "rbt": "VAR",
     "zorunlu_not": "Taşınmaz üzerinde İhtiyati Tedbir şerhi bulunmakta olup mahkeme kararı ile kaldırılmadığı sürece devri mümkün değildir."},
    {"madde": 8, "anahtar": ["kira şerhi"], "yasal_deger": True, "satis": "Alıcısı Az", "rbt": "VAR",
     "zorunlu_not": "Tapu kaydında kira şerhi bulunmakta olup kullanım ve pazarlanabilirlik kabiliyetini sınırlandırmaktadır."},
    {"madde": 9, "anahtar": ["vakıf şerhi", "vakıf"], "yasal_deger": True, "satis": "Satılamaz", "rbt": "VAR",
     "zorunlu_not": "Vakıf şerhi bulunması nedeniyle satış kabiliyeti Satılamaz olarak değerlendirilmiştir."},
    {"madde": 10, "anahtar": ["iflas", "konkordato"], "yasal_deger": True, "satis": "Satışı Zor", "rbt": "VAR",
     "zorunlu_not": "İflas/Konkordato şerhi bulunması nedeniyle satış süreci kısıtlıdır."},
    {"madde": 11, "anahtar": ["izale-i şuyu", "ortaklığın giderilmesi"], "yasal_deger": True, "satis": "Satışı Zor", "rbt": "VAR",
     "zorunlu_not": "Ortaklığın giderilmesi (İzale-i Şuyu) davası şerhi bulunmaktadır."},
    {"madde": 25, "anahtar": ["intifa"], "yasal_deger": True, "satis": "Satışı Zor", "rbt": "VAR",
     "zorunlu_not": "Taşınmaz üzerinde İntifa Hakkı şerhi bulunması nedeniyle tam mülkiyet kullanımı kısıtlıdır."},
    {"madde": 27, "anahtar": ["elbirliği", "iştirak"], "yasal_deger": True, "satis": "Alıcısı Az", "rbt": "VAR",
     "zorunlu_not": "Taşınmaz elbirliği (iştirak halinde) mülkiyet yapısına sahiptir."},
    {"madde": 28, "anahtar": ["hisseli"], "yasal_deger": True, "satis": "Alıcısı Az", "rbt": "VAR",
     "zorunlu_not": "Tamamının teminat altına alınması koşuluyla satılabilir nitelikte olup, hisse bazında satışı güçtür."},
    {"madde": 31, "anahtar": ["kat karşılığı"], "yasal_deger": True, "satis": "Satışı Zor", "rbt": "VAR",
     "zorunlu_not": "Kat Karşılığı İnşaat Hakkı Şerhinin terkin edilmesi önerilmektedir."},
    {"madde": 38, "anahtar": ["riskli yapı"], "yasal_deger": True, "satis": "Satışı Zor", "rbt": "VAR",
     "zorunlu_not": "6306 sayılı Kanun kapsamında Riskli Yapı belirtmesi bulunmaktadır."},
    {"madde": 45, "anahtar": ["aile konutu"], "yasal_deger": True, "satis": "Alıcısı Az", "rbt": "VAR",
     "zorunlu_not": "Aile bireylerinin onayının bulunması koşuluyla satılabilir niteliktedir."},
    {"madde": 49, "anahtar": ["bağış", "hibe"], "yasal_deger": True, "satis": "Alıcısı Az", "rbt": "VAR",
     "zorunlu_not": "Hem satıcıdan hem bağışçıdan sürece ilişkin ileride herhangi bir hak iddia etmeyeceğine ve bağışlananı geri alma yönündeki dava haklarından feragat ettiğine dair yazılı taahhütname alınması önerilmektedir."},
    {"madde": 52, "anahtar": ["2/b", "orman"], "yasal_deger": True, "satis": "Alıcısı Az", "rbt": "VAR", "zorunlu_not": "2/B - Orman Kanunu şerhi bulunmaktadır."},
    {"madde": 53, "anahtar": ["vefa"], "yasal_deger": True, "satis": "Satışı Zor", "rbt": "VAR", "zorunlu_not": "Vefa (geri alım) hakkı şerhi bulunmaktadır."},
    {"madde": 54, "anahtar": ["şufa"], "yasal_deger": True, "satis": "Satışı Zor", "rbt": "VAR", "zorunlu_not": "Şufa (ön alım) hakkı şerhi bulunmaktadır."},
    {"madde": 55, "anahtar": ["18. madde", "18.madde"], "yasal_deger": True, "satis": "Alıcısı Az", "rbt": "VAR", "zorunlu_not": "İmar Kanunu 18. Madde şerhi bulunmaktadır."},
    {"madde": 56, "anahtar": ["2942", "kamulaştırma"], "yasal_deger": True, "satis": "Satışı Zor", "rbt": "VAR", "zorunlu_not": "2942 Sayılı Kamulaştırma Kanunu şerhi bulunmaktadır."},
    {"madde": 58, "anahtar": ["davalıdır", "mahkeme kararı", "yürütmeyi durdurma"], "yasal_deger": True, "satis": "Satışı Zor", "rbt": "VAR",
     "zorunlu_not": "Tapu kaydında davalıdır/mahkeme kararı şerhi mevcuttur."},
    {"madde": 68, "anahtar": ["kültür varlığı", "korunması gerekli"], "yasal_deger": True, "satis": "Alıcısı Az", "rbt": "VAR",
     "zorunlu_not": "Korunması Gerekli Kültür ve Tabiat Varlığı belirtmesi bulunmaktadır."},
    {"madde": 100, "anahtar": ["yapı kayıt belgesi", "geçici 16"], "yasal_deger": True, "satis": "Alıcısı Az", "rbt": "VAR",
     "zorunlu_not": "İmar Barışı kapsamında (3194 sayılı yasanın geçici 16.maddesi gereğince) kat mülkiyetine geçilen binalar yapı denetime tabi değildir. Bu durum statik açıdan risk teşkil etmektedir. Binanın Yapı Kullanma İzin Belgesi (İskan) bulunmamaktadır."}
]

SATIS_ONCELIK_SIRASI = ["Satılabilir", "Alıcısı Az", "Satışı Zor", "Satılamaz"]

def ruhsat_suresi_analiz_et(veri: dict):
    """Eminevim Sartnamesi Madde 113 ve 114 geregi 5 yillik ruhsat suresini denetler."""
    r_tarih_str = str(veri.get("ruhsat_tarihi", "")).strip()
    i_tarih_str = str(veri.get("iskan_tarihi", "")).strip()
    insaat_durumu = str(veri.get("insaat_tamamlandi_mi", "EVET")).strip()

    if not r_tarih_str:
        return "Ruhsat belgesi bulunmadığından süre hesabı yapılamamıştır.", None

    if i_tarih_str:
        return f"Yapı {i_tarih_str} tarihinde Yapı Kullanma İzin Belgesi (İskan) almış olduğundan 5 yıllık yasal ruhsat süresi içinde tamamlanmıştır.", None

    try:
        ruhsat_dt = datetime.strptime(r_tarih_str, "%d.%m.%Y")
        bugun = datetime.now()
        gecen_gun = (bugun - ruhsat_dt).days
        bitis_tarihi = ruhsat_dt.replace(year=ruhsat_dt.year + 5).strftime("%d.%m.%Y")

        if gecen_gun <= 1826:
            return f"{r_tarih_str} tarihli yapı ruhsatının 5 yıllık yasal geçerlilik süresi ({bitis_tarihi} tarihine kadar) henüz dolmamıştır.", None
        else:
            if insaat_durumu == "HAYIR":
                yorum = f"{r_tarih_str} tarihli yapı ruhsatının 5 yıllık yasal süresi ({bitis_tarihi}) dolmuş olup yapı henüz tamamlanmamış ve oturum başlamamıştır (Eminevim Şartnamesi Md. 114)."
                kural = {"madde": 114, "yasal_deger": False, "satis": "Satışı Zor", "rbt": "VAR",
                         "zorunlu_not": "Ruhsat süresi dolmuş olup yapı henüz tamamlanmamış ve oturum başlamamıştır; bu nedenle Yasal Durum Değeri verilmemiştir (Md. 114)."}
                return yorum, kural
            else:
                yorum = f"{r_tarih_str} tarihli yapı ruhsatının 5 yıllık yasal süresi ({bitis_tarihi}) dolmuş olmakla birlikte; inşaatın tamamlandığı, oturumun başladığı ve yapı denetim/belediye arşivinde olumsuz bir tutanak bulunmadığı tespit edilmiştir (Eminevim Şartnamesi Md. 113)."
                kural = {"madde": 113, "yasal_deger": True, "satis": "Satılabilir", "rbt": "YOK",
                         "zorunlu_not": "Ruhsat süresi dolmuş ancak inşaat tamamlanmış, oturum başlamış ve olumsuz tutanak bulunmadığından Yasal Durum Değeri takdir edilmiştir (Md. 113)."}
                return yorum, kural
    except Exception:
        return "Ruhsat tarihi formatı (GG.AA.YYYY) kontrol edilmelidir.", None

def eminevim_sartname_denetle(veri: dict) -> dict:
    taranacak_metin = (
        f"{veri.get('beyanlar_metni', '')} "
        f"{veri.get('serhler_metni', '')} "
        f"{veri.get('irtifaklar_metni', '')} "
        f"{veri.get('rehinler_metni', '')} "
        f"{veri.get('edinme_sebebi', '')} "
        f"{veri.get('ana_tasinmaz_vasfi', '')} "
        f"{veri.get('yapi_kayit_metni', '')}"
    ).lower()

    en_kotu_satis_index = 0
    yasal_deger_verilir = True
    rbt_durumu = "YOK"
    zorunlu_notlar = []
    tetiklenen_maddeler = []

    hisse = str(veri.get("hisse_orani", "1/1")).strip()
    if hisse and hisse not in ["1/1", "1", "tam", ""]:
        taranacak_metin += " hisseli"

    for kural in EMINEVIM_TAKYIDAT_MATRISI:
        if any(kw in taranacak_metin for kw in kural["anahtar"]):
            tetiklenen_maddeler.append(f"Madde {kural['madde']}")
            if not kural["yasal_deger"]:
                yasal_deger_verilir = False
            if kural["rbt"] == "VAR":
                rbt_durumu = "VAR"
            satis_idx = SATIS_ONCELIK_SIRASI.index(kural["satis"])
            if satis_idx > en_kotu_satis_index:
                en_kotu_satis_index = satis_idx
            if kural["zorunlu_not"] and kural["zorunlu_not"] not in zorunlu_notlar:
                zorunlu_notlar.append(kural["zorunlu_not"])

    # Ruhsat suresi kontrolu (Madde 113 & 114)
    ruhsat_yorumu, ruhsat_kural = ruhsat_suresi_analiz_et(veri)
    veri["ruhsat_suresi_yorumu"] = ruhsat_yorumu
    if ruhsat_kural:
        tetiklenen_maddeler.append(f"Madde {ruhsat_kural['madde']}")
        if not ruhsat_kural["yasal_deger"]:
            yasal_deger_verilir = False
        if ruhsat_kural["rbt"] == "VAR":
            rbt_durumu = "VAR"
        satis_idx = SATIS_ONCELIK_SIRASI.index(ruhsat_kural["satis"])
        if satis_idx > en_kotu_satis_index:

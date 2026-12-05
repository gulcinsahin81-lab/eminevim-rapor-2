# eminevim_kurallari.py — Eminevim Değerleme Şartnamesi Kural Motoru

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

def eminevim_sartname_denetle(veri: dict) -> dict:
    taranacak_metin = (
        f"{veri.get('beyanlar_metni', '')} "
        f"{veri.get('serhler_metni', '')} "
        f"{veri.get('irtifaklar_metni', '')} "
        f"{veri.get('rehinler_metni', '')} "
        f"{veri.get('edinme_sebebi', '')} "
        f"{veri.get('ana_tasinmaz_vasfi', '')}"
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

    if "terkin" in taranacak_metin and rbt_durumu == "YOK":
        zorunlu_notlar.append("Kısıtlayıcı kaydın terkin edilmiş olması nedeniyle taşınmaz Satılabilir niteliktedir.")

    veri["satis_kabiliyeti"] = SATIS_ONCELIK_SIRASI[en_kotu_satis_index]
    veri["yasal_deger_verilir_mi"] = "EVET" if yasal_deger_verilir else "HAYIR"
    veri["rbt_durumu"] = rbt_durumu
    veri["sartname_zorunlu_notlar"] = " ".join(zorunlu_notlar)
    veri["tetiklenen_sartname_maddeleri"] = ", ".join(tetiklenen_maddeler) if tetiklenen_maddeler else "Standart (Temiz Kayıt)"

    if not yasal_deger_verilir:
        veri["yasal_piyasa_degeri"] = "0"
        veri["yasal_acil_satis_degeri"] = "0"

    return veri

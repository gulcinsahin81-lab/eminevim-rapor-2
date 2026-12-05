from datetime import datetime

MATRIS = [
    (3, ["ipotek"], True, "Alıcısı Az", "VAR", "Taşınmaz üzerindeki ipoteğin fekki koşuluyla satışa ve teminata konu edilmesinde sakınca bulunmamaktadır."),
    (4, ["icrai haciz", "ihtiyati haciz", "satış vaadi", "150/c"], True, "Satışı Zor", "VAR", "Tapu kaydında yer alan haciz/satışa arz şerhi kaldırılmadığı sürece devri risk teşkil etmektedir."),
    (5, ["kamu haczi"], True, "Satılamaz", "VAR", "Taşınmaz üzerinde Kamu Haczi bulunmakta olup terkin edilmediği sürece satılamaz niteliktedir."),
    (6, ["ihtiyati tedbir", "tedbir"], True, "Satılamaz", "VAR", "Taşınmaz üzerinde İhtiyati Tedbir şerhi bulunmakta olup mahkeme kararı ile kaldırılmadığı sürece devri mümkün değildir."),
    (8, ["kira şerhi"], True, "Alıcısı Az", "VAR", "Tapu kaydında kira şerhi bulunmakta olup kullanım ve pazarlanabilirlik kabiliyetini sınırlandırmaktadır."),
    (9, ["vakıf"], True, "Satılamaz", "VAR", "Vakıf şerhi bulunması nedeniyle satış kabiliyeti Satılamaz olarak değerlendirilmiştir."),
    (11, ["izale-i şuyu", "ortaklığın giderilmesi"], True, "Satışı Zor", "VAR", "Ortaklığın giderilmesi (İzale-i Şuyu) davası şerhi bulunmaktadır."),
    (25, ["intifa"], True, "Satışı Zor", "VAR", "Taşınmaz üzerinde İntifa Hakkı şerhi bulunması nedeniyle tam mülkiyet kullanımı kısıtlıdır."),
    (28, ["hisseli"], True, "Alıcısı Az", "VAR", "Tamamının teminat altına alınması koşuluyla satılabilir nitelikte olup, hisse bazında satışı güçtür."),
    (31, ["kat karşılığı"], True, "Satışı Zor", "VAR", "Kat Karşılığı İnşaat Hakkı Şerhinin terkin edilmesi önerilmektedir."),
    (38, ["riskli yapı"], True, "Satışı Zor", "VAR", "6306 sayılı Kanun kapsamında Riskli Yapı belirtmesi bulunmaktadır."),
    (45, ["aile konutu"], True, "Alıcısı Az", "VAR", "Aile bireylerinin onayının bulunması koşuluyla satılabilir niteliktedir."),
    (49, ["bağış", "hibe"], True, "Alıcısı Az", "VAR", "Hem satıcıdan hem bağışçıdan ileride hak iddia etmeyeceğine ve bağışlananı geri alma dava haklarından feragat ettiğine dair yazılı taahhütname alınması önerilmektedir."),
    (100, ["yapı kayıt belgesi", "geçici 16"], True, "Alıcısı Az", "VAR", "İmar Barışı kapsamında kat mülkiyetine geçilen binalar yapı denetime tabi değildir. Binanın Yapı Kullanma İzin Belgesi (İskan) bulunmamaktadır.")
]

SIRALAMA = ["Satılabilir", "Alıcısı Az", "Satışı Zor", "Satılamaz"]

def sartname_denetle(v):
    ykb = str(v.get("yapi_kayit_metni", "")).lower()
    ykb_temiz = "" if ("bulunmamaktadır" in ykb or "yoktur" in ykb) else ykb
    metin = f"{v.get('beyanlar_metni','')} {v.get('serhler_metni','')} {v.get('irtifaklar_metni','')} {v.get('rehinler_metni','')} {v.get('edinme_sebebi','')} {ykb_temiz}".lower()
    if str(v.get("hisse_orani", "1/1")).strip() not in ["1/1", "1", "tam", ""]:
        metin += " hisseli"
    s_idx, yasal, rbt, notlar, maddeler = 0, True, "YOK", [], []
    for md, kw_list, y_ok, st, rb, nt in MATRIS:
        if any(k in metin for k in kw_list):
            maddeler.append(f"Madde {md}")
            if not y_ok: yasal = False
            if rb == "VAR": rbt = "VAR"
            if SIRALAMA.index(st) > s_idx: s_idx = SIRALAMA.index(st)
            if nt and nt not in notlar: notlar.append(nt)
    r_str, i_str = str(v.get("ruhsat_tarihi", "")).strip(), str(v.get("iskan_tarihi", "")).strip()
    if r_str and i_str:
        v["ruhsat_metni"] += f" Yapı {i_str} tarihinde Yapı Kullanma İzin Belgesi (İskan) almış olduğundan 5 yıllık yasal ruhsat süresi içinde tamamlanmıştır."
    elif r_str:
        try:
            r_dt = datetime.strptime(r_str, "%d.%m.%Y")
            bitis = r_dt.replace(year=r_dt.year + 5).strftime("%d.%m.%Y")
            if (datetime.now() - r_dt).days <= 1826:
                v["ruhsat_metni"] += f" {r_str} tarihli yapı ruhsatının 5 yıllık yasal süresi ({bitis}) henüz dolmamıştır."
            else:
                v["ruhsat_metni"] += f" {r_str} tarihli yapı ruhsatının 5 yıllık yasal süresi ({bitis}) dolmuş olmakla birlikte inşaatın tamamlandığı ve olumsuz tutanak bulunmadığı tespit edilmiştir (Md. 113)."
                maddeler.append("Madde 113")
        except Exception:
            pass
    v["satis_kabiliyeti"] = SIRALAMA[s_idx]
    v["yasal_deger_verilir_mi"] = "EVET" if yasal else "HAYIR"
    v["rbt_durumu"] = rbt
    v["sartname_zorunlu_notlar"] = " ".join(notlar)
    v["tetiklenen_sartname_maddeleri"] = ", ".join(maddeler) if maddeler else "Standart (Temiz Kayıt)"
    return v

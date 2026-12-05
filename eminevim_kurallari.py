from datetime import datetime

MATRIS = [
    (3, ["ipotek"], True, "Alıcısı Az", "VAR", "Taşınmaz üzerindeki ipoteğin fekki koşuluyla satışa ve teminata konu edilmesinde sakınca bulunmamaktadır."),
    (4, ["haciz", "icrai haciz", "ihtiyati haciz", "satış vaadi", "150/c"], True, "Satışı Zor", "VAR", "Tapu kaydında yer alan haciz/satışa arz şerhi kaldırılmadığı sürece devri risk teşkil etmektedir."),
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
    (100, ["yapı kayıt belgesi", "geçici 16"], True, "Alıcısı Az", "VAR", "İmar Barışı kapsamında (3194 sayılı yasanın geçici 16.maddesi gereğince) kat mülkiyetine geçilen binalar yapı denetime tabi değildir. Bu durum statik açıdan risk teşkil etmektedir. Binanın Yapı Kullanma İzin Belgesi (İskan) bulunmamaktadır."),
    (102, ["yıkım kararı", "encümen kararı", "yapı tatil"], False, "Satışı Zor", "VAR", "Taşınmaz hakkında belediye encümen/yapı tatil/yıkım kararı bulunduğundan Eminevim Şartnamesi gereği Yasal Durum Değeri verilmemiştir.")
]

SIRALAMA = ["Satılabilir", "Alıcısı Az", "Satışı Zor", "Satılamaz"]

def tutar_yaz(t):
    s = str(t or "").replace("TL", "").strip()
    try:
        val = float(s.replace(",", "")) if ("." in s and len(s.split(".")[-1]) == 2 and "," not in s) else float(s.replace(".", "").replace(",", "."))
        return f"{val:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") + " TL"
    except Exception: return (s + " TL") if s else ""

def ruhsat_olustur(v, bel):
    r_list = v.get("ruhsatlar_listesi")
    if not isinstance(r_list, list) or not r_list:
        return str(v.get("ruhsat_metni", "")).strip() or f"{bel} İmar Müdürlüğü arşivinde yapı ruhsatı belgesine rastlanmamıştır."
    if len(r_list) == 1:
        r = r_list[0]
        son_t = r.get("tarih", "")
        blk = f" ({v.get('blok')} Blok)" if str(v.get("blok", "")).strip() not in ["", "-"] else ""
        m = f"{bel} İmar Müdürlüğünde yapılan incelemelerde ana yapı{blk} için düzenlenmiş {son_t} tarih ve {r.get('no','')} sayı numaralı {r.get('tur','yeni yapı').lower()} ruhsatı belgesi bulunmaktadır."
        if r.get("kat_detay"): m += f" Ruhsata göre yapı {r.get('kat_detay')} olmak üzere toplam {r.get('bb_sayisi','')} adet bağımsız bölüm içermektedir."
        if r.get("sinif") or r.get("alan"):
            gec = f" ve ruhsat geçerlilik tarihi {r.get('gecerlilik')}" if r.get("gecerlilik") else ""
            m += f" Ruhsatta yapı sınıfı {r.get('sinif','-')}, toplam yapı inşaat alanı {r.get('alan','-')} m²{gec} olarak belirtilmiştir."
    else:
        parca = [f"{r.get('tarih','')} tarih ve {r.get('no','')} sayılı {r.get('tur','yapı')} ruhsatı" for r in r_list if r.get("tarih")]
        son_t = r_list[-1].get("tarih", "")
        m = f"{bel} İmar Müdürlüğünde yapılan incelemelerde ana taşınmaza ait {', '.join(parca)} bulunmaktadır."
    if not str(v.get("iskan_tarihi", "")).strip() and son_t:
        try:
            rdt = datetime.strptime(son_t, "%d.%m.%Y")
            if (datetime.now() - rdt).days > 1826:
                bitis = rdt.replace(year=rdt.year + 5).strftime("%d.%m.%Y")
                m += f" {son_t} tarihli yapı ruhsatının 5 yıllık yasal süresi ({bitis}) dolmuş olmakla birlikte inşaatın tamamlandığı ve olumsuz tutanak bulunmadığı tespit edilmiştir (Eminevim Şartnamesi Md. 113)."
        except Exception: pass
    return m

def sartname_denetle(v):
    for key, hedef, bos in [("beyanlar_listesi", "beyanlar_metni", "- Herhangi bir Beyan Kaydı bulunmamaktadır."), ("serhler_listesi", "serhler_metni", "- Herhangi bir Şerh Kaydı bulunmamaktadır."), ("irtifaklar_listesi", "irtifaklar_metni", "- Herhangi bir İrtifak Kaydı bulunmamaktadır.")]:
        if isinstance(v.get(key), list):
            satir = list(dict.fromkeys([f"- {str(x.get('aciklama','')).strip()} – {x.get('tarih','')} tarih {x.get('yevmiye','')} yevmiye".strip(" –") for x in v[key] if str(x.get("aciklama","")).strip()]))
            v[hedef] = "\n".join(satir) if satir else bos
    if isinstance(v.get("ipotekler_listesi"), list):
        satir = list(dict.fromkeys([f"- {x.get('alacakli','').strip()} lehine {x.get('tarih','')} tarih {x.get('yevmiye','')} yevmiye numaralı {str(x.get('derece','1')).split('/')[0].strip()}. derece {tutar_yaz(x.get('bedel',''))} bedelli ipotek vardır." for x in v["ipotekler_listesi"] if str(x.get("alacakli","")).strip()]))
        v["rehinler_metni"] = "\n".join(satir) if satir else "- Herhangi bir Rehin (İpotek) Kaydı bulunmamaktadır."
    ykb = str(v.get("yapi_kayit_metni", "")).lower()
    ykb_temiz = "" if ("bulunmamaktadır" in ykb or "yoktur" in ykb) else ykb
    metin = f"{v.get('beyanlar_metni','')} {v.get('serhler_metni','')} {v.get('irtifaklar_metni','')} {v.get('rehinler_metni','')} {v.get('edinme_sebebi','')} {ykb_temiz}".lower()
    if str(v.get("hisse_orani", "1/1")).strip() not in ["1/1", "1", "tam", ""]: metin += " hisseli"
    s_idx, yasal, rbt, notlar, maddeler = 0, True, "YOK", [], []
    for md, kw_list, y_ok, st, rb, nt in MATRIS:
        if any(k in metin for k in kw_list):
            maddeler.append(f"Madde {md}")
            if not y_ok: yasal = False
            if rb == "VAR": rbt = "VAR"
            if SIRALAMA.index(st) > s_idx: s_idx = SIRALAMA.index(st)
            if nt and nt not in notlar: notlar.append(nt)
    v["satis_kabiliyeti"], v["yasal_deger_verilir_mi"], v["rbt_durumu"] = SIRALAMA[s_idx], ("EVET" if yasal else "HAYIR"), rbt
    v["sartname_zorunlu_notlar"], v["tetiklenen_sartname_maddeleri"] = " ".join(notlar), (", ".join(maddeler) if maddeler else "Standart (Temiz Kayıt)")
    return v

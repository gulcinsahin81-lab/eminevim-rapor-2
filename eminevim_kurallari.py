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
    kat_up = f"{kat_raw}. KAT" if kat_raw.isdigit() else (f"{tr_up(kat_raw)} KAT" if "KAT" not in tr_up(kat_raw) else tr_up(kat_raw))
    kat_t = f"{kat_raw}. Kat" if kat_raw.isdigit() else tr_tit(kat_up)
    v["kat"] = kat_up
    blk_clean = re.sub(r"\bBLOK\b", "", tr_up(v.get("blok", ""))).strip(" .-/,")
    blk_clean = "" if blk_clean in ["", "-", "YOK", "NONE", "NULL", "ANA"] else blk_clean
    v["blok"] = blk_clean if blk_clean else "-"
    mah_up = tr_up(v.get("mahalle", ""))
    if mah_up and "MAHALLESİ" not in mah_up: mah_up += " MAHALLESİ"
    v["kapak_satir1"] = f"{tr_up(v.get('il',''))} İLİ / {tr_up(v.get('ilce',''))} İLÇESİ / {mah_up}"
    blk_k = f"{blk_clean} BLOK / " if blk_clean else ""
    v["kapak_satir2"] = f"{tr_up(v.get('ada',''))} ADA / {tr_up(v.get('parsel',''))} PARSEL / {blk_k}{kat_up} / {tr_up(v.get('bb_no',''))} NOLU {tr_up(v.get('bb_niteligi','KONUT'))}"
    blk_t = f"{blk_clean} Blok, " if blk_clean else ""
    nit_low = tr_up(v.get("bb_niteligi", "MESKEN")).lower()
    nit_ek = "konutun" if "konut" in nit_low else ("dükkanın" if "dükkan" in nit_low else ("işyerinin" if "işyeri" in nit_low else "meskenin"))
    v["calisma_kapsami"] = f"{il_t} ili, {ilce_t} ilçesi, {mah_t} Mahallesi, {v.get('ada','')} Ada, {v.get('parsel','')} Parsel, {blk_t}{kat_t}, {v.get('bb_no','')} bağımsız bölüm numaralı {nit_ek} güncel piyasa değer tespiti."
    if not str(v.get("acik_adres", "")).strip() and str(v.get("uavt_mahalle", "")).strip():
        u_mah, u_sok, u_dis = tr_tit(v.get("uavt_mahalle", "")), tr_tit(v.get("uavt_sokak", "")), str(v.get("uavt_dis_kapi", "")).strip()
        tapu_not = f" (Tapuda: {mah_t} Mah.)" if (u_mah and mah_t and tr_up(u_mah) != tr_up(mah_t)) else ""
        v["acik_adres"] = f"{u_mah} Mahallesi{tapu_not}, {u_sok}, {blk_t}No: {u_dis}, D: {v.get('bb_no','')} {ilce_t} / {il_t}"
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

### Adım 2: `arayuz.html` Dosyasında TAKBİS Önceliğini Kilitleyin
GitHub'da **`arayuz.html`** dosyasını açıp en alttaki `<script>...</script>` bloğunu aşağıdakinin tamamıyla değiştirin (böylece **TAKBİS** dosyası ilk sırada okunur ve blok/ada/parsel/kat gibi temel tapu verilerini sonraki belgeler bozamaz):

```html
<script>
async function belgeleriOku() {
  const inp = document.getElementById("belgeler");
  const durum = document.getElementById("durum");
  const files = Array.from(inp.files || []).sort((a, b) => (b.name.toLowerCase().includes("takbis") ? 1 : 0) - (a.name.toLowerCase().includes("takbis") ? 1 : 0));
  if (!files.length) { alert("Lütfen önce belgeleri seçin."); return; }
  const birlesik = {};
  const tapuKilit = ["il", "ilce", "mahalle", "ada", "parsel", "blok", "kat", "bb_no", "arsa_payi", "tasinmaz_id", "bb_niteligi", "ana_tasinmaz_vasfi"];
  for (let i = 0; i < files.length; i += 3) {
    const grup = files.slice(i, i + 3);
    durum.style.color = "#0f6b3a";
    durum.innerText = `⏳ ${i + 1}-${Math.min(i + 3, files.length)} / ${files.length} dosya okunuyor...`;
    const fd = new FormData();
    grup.forEach(f => fd.append("dosyalar", f));
    const res = await fetch("/ocr-oku", { method: "POST", body: fd });
    const txt = await res.text();
    let veri = {};
    try { veri = JSON.parse(txt); } catch (e) { durum.style.color = "red"; durum.innerText = "Sunucu yanıt hatası: " + txt.slice(0, 120); return; }
    if (veri.error) { durum.style.color = "red"; durum.innerText = "Hata: " + veri.error; return; }
    for (const [k, v] of Object.entries(veri)) {
      if (tapuKilit.includes(k) && birlesik[k] && String(birlesik[k]).trim() !== "") continue;
      if (Array.isArray(v) && v.length) birlesik[k] = (birlesik[k] || []).concat(v);
      else if (v && String(v).trim()) birlesik[k] = v;
      else if (!(k in birlesik)) birlesik[k] = v;
    }
  }
  for (const [k, v] of Object.entries(birlesik)) {
    const el = document.querySelector(`[name="${k}"]`);
    if (el && v !== null && v !== undefined) el.value = typeof v === "object" ? JSON.stringify(v) : v;
  }
  durum.style.color = "#0f6b3a";
  durum.innerText = `✅ ${files.length} dosyanın tamamı başarıyla okundu! Blok ve diğer alanları kontrol edip raporu indirebilirsiniz.`;
}
</script>
</body>
</html>

docxtpl
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs
from docxtpl import DocxTemplate
import traceback
import os

HTML_ARAYUZ = """<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <title>Eminevim Otomatik Değerleme Raporu</title>
    <style>
        body { font-family: 'Segoe UI', Arial, sans-serif; background: #f0f2f5; margin: 0; padding: 20px; }
        .container { max-width: 900px; margin: auto; background: white; padding: 25px 35px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        h2 { color: #004d25; border-bottom: 2px solid #009245; padding-bottom: 10px; }
        h3 { color: #009245; margin-top: 25px; margin-bottom: 10px; font-size: 15px; border-left: 4px solid #009245; padding-left: 8px; }
        .grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 15px; }
        .grid-2 { display: grid; grid-template-columns: repeat(2, 1fr); gap: 15px; }
        label { display: block; font-size: 12px; font-weight: bold; color: #444; margin-bottom: 4px; }
        input, textarea { width: 100%; padding: 8px; border: 1px solid #ccc; border-radius: 5px; box-sizing: border-box; font-size: 13px; }
        .btn { background: #004d25; color: white; border: none; padding: 14px 25px; font-size: 15px; font-weight: bold; border-radius: 6px; cursor: pointer; width: 100%; margin-top: 25px; }
        .btn:hover { background: #007336; }
        .ozet-kutu { background: #e8f5e9; padding: 12px; border-radius: 6px; margin-top: 10px; font-weight: bold; color: #004d25; }
    </style>
    <script>
        function hesapla() {
            let alan = parseFloat(document.getElementById('brut_alan').value) || 0;
            let birim = parseFloat(document.getElementById('birim_deger').value) || 0;
            let birimKira = parseFloat(document.getElementById('birim_kira').value) || 0;

            let piyasa = Math.round(alan * birim);
            let acil = Math.round(piyasa * 0.90);
            let aylikKira = Math.round(alan * birimKira);
            let yillikKira = aylikKira * 12;

            document.getElementById('piyasa_degeri').value = piyasa.toLocaleString('tr-TR');
            document.getElementById('acil_satis_degeri').value = acil.toLocaleString('tr-TR');
            document.getElementById('aylik_kira').value = aylikKira.toLocaleString('tr-TR');
            document.getElementById('yillik_kira').value = yillikKira.toLocaleString('tr-TR');
            
            document.getElementById('canli_ozet').innerText = 
                "Piyasa Değeri: " + piyasa.toLocaleString('tr-TR') + " TL  |  Acil Satış (%90): " + acil.toLocaleString('tr-TR') + " TL";
        }
    </script>
</head>
<body>
<div class="container">
    <h2>EMİNEVİM — Akıllı Değerleme Raporu Oluşturucu</h2>
    <form action="/rapor-uret" method="post">
        <h3>1. Müşteri ve Rapor Kimlik Bilgileri</h3>
        <div class="grid">
            <div><label>Rapor Ref No</label><input type="text" name="rapor_ref_no" value="2026EMN5961" required></div>
            <div><label>Müşteri Başvuru No</label><input type="text" name="musteri_basvuru_no" value="2604328" required></div>
            <div><label>Müşteri Adı Soyadı</label><input type="text" name="musteri_adi" value="RUKEN YAĞIZ" required></div>
            <div><label>Talep Tarihi</label><input type="text" name="talep_tarihi" value="26.11.2026"></div>
            <div><label>Değerleme Tarihi</label><input type="text" name="degerleme_tarihi" value="27.11.2026"></div>
            <div><label>Raporlama Tarihi</label><input type="text" name="rapor_tarihi" value="30.11.2026"></div>
        </div>

        <h3>2. Tapu ve Konum Bilgileri</h3>
        <div class="grid">
            <div><label>İl</label><input type="text" name="il" value="İZMİR" required></div>
            <div><label>İlçe</label><input type="text" name="ilce" value="KONAK" required></div>
            <div><label>Mahalle</label><input type="text" name="mahalle" value="2. AZİZİYE" required></div>
            <div><label>Ada No</label><input type="text" name="ada" value="7329" required></div>
            <div><label>Parsel No</label><input type="text" name="parsel" value="4" required></div>
            <div><label>Parsel Alanı (m2)</label><input type="text" name="parsel_alani" value="812,10"></div>
            <div><label>Blok</label><input type="text" name="blok" value="B"></div>
            <div><label>Bağımsız Bölüm No</label><input type="text" name="bb_no" value="8"></div>
            <div><label>Arsa Payı</label><input type="text" name="arsa_payi" value="33600/974520"></div>
            <div><label>Taşınmaz ID</label><input type="text" name="tasinmaz_id" value="91572512"></div>
            <div><label>UAVT No</label><input type="text" name="uavt_no" value="1060700562"></div>
            <div><label>Malik ve Hisse</label><input type="text" name="malik_hisse" value="YASEMİN ÖZYILDIZ: Ufuk Kızı (1/1)"></div>
            <div><label>Enlem</label><input type="text" name="enlem" value="38.403492"></div>
            <div><label>Boylam</label><input type="text" name="boylam" value="27.130289"></div>
        </div>

        <h3>3. Alan ve Değer Hesaplama</h3>
        <div class="grid">
            <div><label>Brüt Alan (m²)</label><input type="number" id="brut_alan" name="brut_alan" value="78" oninput="hesapla()" required></div>
            <div><label>Takdir Birim m² Değeri (TL)</label><input type="number" id="birim_deger" value="44872" oninput="hesapla()"></div>
            <div><label>Birim Kira (TL/m²)</label><input type="number" id="birim_kira" name="birim_kira" value="320" oninput="hesapla()"></div>
        </div>
        
        <div class="ozet-kutu" id="canli_ozet">Piyasa Değeri: 3.500.000 TL | Acil Satış (%90): 3.150.000 TL</div>

        <input type="hidden" id="piyasa_degeri" name="piyasa_degeri" value="3.500.000">
        <input type="hidden" id="acil_satis_degeri" name="acil_satis_degeri" value="3.150.000">
        <input type="hidden" id="aylik_kira" name="aylik_kira" value="25.000">
        <input type="hidden" id="yillik_kira" name="yillik_kira" value="300.000">

        <h3>4. Açıklama Metinleri</h3>
        <div class="grid-2">
            <div><label>Bölge Özellikleri Metni</label><textarea name="bolge_metni" rows="4">Değerleme konusu taşınmaz merkezi konumda olup altyapı ve ulaşım sorunu bulunmamaktadır.</textarea></div>
            <div><label>İşçilik ve Malzeme Durumu</label><textarea name="iscilik_metni" rows="4">Giriş kapısı çelik, iç kapıları ahşap panel, zeminleri laminant parke kaplamadır.</textarea></div>
        </div>

        <button type="submit" class="btn">WORD (.DOCX) RAPORUNU OLUŞTUR VE İNDİR</button>
    </form>
</div>
</body>
</html>"""

class RaporHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(HTML_ARAYUZ.encode("utf-8"))

    def do_POST(self):
        try:
            content_length = int(self.headers["Content-Length"])
            post_data = self.rfile.read(content_length).decode("utf-8")
            form = {k: v[0] for k, v in parse_qs(post_data, keep_blank_values=True).items()}

            doc = DocxTemplate("sablon.docx")
            form["musteri_bilgisi"] = f"{form.get('musteri_adi', '')}-{form.get('musteri_basvuru_no', '')}"
            
            dosya_adi = f"Rapor_{form.get('ada', '0')}_{form.get('parsel', '0')}_BB{form.get('bb_no', '0')}.docx"
            doc.render(form)
            doc.save(dosya_adi)

            with open(dosya_adi, "rb") as f:
                dosya_icerik = f.read()

            self.send_response(200)
            self.send_header("Content-Type", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
            self.send_header("Content-Disposition", f'attachment; filename="{dosya_adi}"')
            self.end_headers()
            self.wfile.write(dosya_icerik)

        except Exception:
            hata = traceback.format_exc()
            self.send_response(500)
            self.send_header("Content-type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(f"<h2 style='color:red'>Şablon Hatası:</h2><pre>{hata}</pre>".encode("utf-8"))

port = int(os.environ.get("PORT", 7860))
HTTPServer(("0.0.0.0", port), RaporHandler).serve_forever()

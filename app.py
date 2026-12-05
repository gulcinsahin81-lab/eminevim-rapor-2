from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs
from email.parser import BytesParser
from email.policy import default
from docxtpl import DocxTemplate
from google import genai
from google.genai import types
import json
import traceback
import os

HTML_ARAYUZ = """<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <title>Eminevim AI Değerleme Raporu</title>
    <style>
        body { font-family: 'Segoe UI', Arial, sans-serif; background: #f0f2f5; margin: 0; padding: 20px; }
        .container { max-width: 920px; margin: auto; background: white; padding: 25px 35px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        h2 { color: #004d25; border-bottom: 2px solid #009245; padding-bottom: 10px; }
        h3 { color: #009245; margin-top: 25px; margin-bottom: 10px; font-size: 15px; border-left: 4px solid #009245; padding-left: 8px; }
        .ocr-box { background: #f1f8f4; border: 2px dashed #009245; padding: 18px; border-radius: 8px; margin-bottom: 20px; }
        .grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 15px; }
        .grid-2 { display: grid; grid-template-columns: repeat(2, 1fr); gap: 15px; }
        label { display: block; font-size: 12px; font-weight: bold; color: #444; margin-bottom: 4px; }
        input, textarea { width: 100%; padding: 8px; border: 1px solid #ccc; border-radius: 5px; box-sizing: border-box; font-size: 13px; }
        .btn { background: #004d25; color: white; border: none; padding: 14px 25px; font-size: 15px; font-weight: bold; border-radius: 6px; cursor: pointer; width: 100%; margin-top: 25px; }
        .btn:hover { background: #007336; }
        .btn-ai { background: #009245; color: white; border: none; padding: 10px 18px; font-size: 13px; font-weight: bold; border-radius: 5px; cursor: pointer; margin-top: 10px; }
        .ozet-kutu { background: #e8f5e9; padding: 12px; border-radius: 6px; margin-top: 10px; font-weight: bold; color: #004d25; }
        #durum_mesaji { font-size: 13px; font-weight: bold; margin-top: 10px; color: #004d25; }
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

        async function belgeleriOku() {
            const fileInput = document.getElementById('belgeler');
            if (!fileInput.files.length) {
                alert("Lütfen önce WebTapu, Ruhsat veya EKB dosyalarını seçin.");
                return;
            }
            const durum = document.getElementById('durum_mesaji');
            durum.style.color = "#d97706";
            durum.innerText = "⏳ Yapay Zeka belgeleri okuyor ve kutucukları dolduruyor, lütfen bekleyin (10-15 sn)...";

            const formData = new FormData();
            for (let i = 0; i < fileInput.files.length; i++) {
                formData.append("files", fileInput.files[i]);
            }

            try {
                const response = await fetch("/ocr-oku", { method: "POST", body: formData });
                const data = await response.json();
                if (data.error) {
                    durum.style.color = "red";
                    durum.innerText = "Hata: " + data.error;
                    return;
                }
                for (const [key, val] of Object.entries(data)) {
                    const el = document.getElementsByName(key)[0];
                    if (el && val) {
                        el.value = val;
                        el.style.backgroundColor = "#ecfdf5";
                    }
                }
                hesapla();
                durum.style.color = "#004d25";
                durum.innerText = "✅ Belgeler başarıyla okundu ve ilgili kutucuklar otomatik dolduruldu!";
            } catch (err) {
                durum.style.color = "red";
                durum.innerText = "Bağlantı hatası: " + err;
            }
        }
    </script>
</head>
<body>
<div class="container">
    <h2>EMİNEVİM — AI Destekli Değerleme Raporu Oluşturucu</h2>

    <div class="ocr-box">
        <label style="font-size:14px; color:#004d25;">📄 WebTapu (TAKBİS), Yapı Ruhsatı, İskan ve EKB Belgelerini Yükleyin (PDF veya Görsel):</label>
        <input type="file" id="belgeler" multiple accept=".pdf,.png,.jpg,.jpeg" style="margin-top:8px; background:white;">
        <button type="button" class="btn-ai" onclick="belgeleriOku()">✨ Belgeleri Yapay Zeka ile Oku ve Formu Doldur</button>
        <div id="durum_mesaji"></div>
    </div>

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
            <div><label>İl</label><input type="text" name="il" required></div>
            <div><label>İlçe</label><input type="text" name="ilce" required></div>
            <div><label>Mahalle</label><input type="text" name="mahalle" required></div>
            <div><label>Ada No</label><input type="text" name="ada" required></div>
            <div><label>Parsel No</label><input type="text" name="parsel" required></div>
            <div><label>Parsel Alanı (m2)</label><input type="text" name="parsel_alani"></div>
            <div><label>Blok</label><input type="text" name="blok"></div>
            <div><label>Bağımsız Bölüm No</label><input type="text" name="bb_no"></div>
            <div><label>Arsa Payı</label><input type="text" name="arsa_payi"></div>
            <div><label>Taşınmaz ID</label><input type="text" name="tasinmaz_id"></div>
            <div><label>UAVT No</label><input type="text" name="uavt_no"></div>
            <div><label>Malik ve Hisse</label><input type="text" name="malik_hisse"></div>
            <div><label>Enlem</label><input type="text" name="enlem"></div>
            <div><label>Boylam</label><input type="text" name="boylam"></div>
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
        if self.path == "/ocr-oku":
            try:
                api_key = os.environ.get("GEMINI_API_KEY")
                if not api_key:
                    raise ValueError("Render Environment ayarlarında GEMINI_API_KEY tanımlı değil!")

                content_length = int(self.headers["Content-Length"])
                raw_body = self.rfile.read(content_length)
                raw_message = f"Content-Type: {self.headers['Content-Type']}\r\n\r\n".encode("utf-8") + raw_body

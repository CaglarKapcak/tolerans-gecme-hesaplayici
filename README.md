<p align="center"><img src="assets/logo.png" width="120" alt="GeçmeTek"></p>

# GeçmeTek — ISO 286 Tolerans ve Geçme Hesaplayıcı

Delik/mil tolerans sınıflarından sınır ölçülerini, boşluk/sıkılığı ve geçme türünü hesaplar; tolerans bölgelerini çizer.
Python + PySide6, ek bağımlılık yok.

![GeçmeTek](docs/gecme.png)

## Özellikler
- **Geçme hesabı:** `Ø25 H7/g6` gibi bir geçme için üst/alt sapma, en büyük/küçük ölçü, en küçük/büyük boşluk, geçme türü
  (boşluklu / geçişli / sıkı) ve tolerans bölgesi diyagramı
- **Tercih edilen geçmeler:** H11/d9'dan H7/s6'ya 14 yaygın geçme, seçilen nominal ölçüye göre hesaplanmış, kullanım açıklamasıyla; CSV'ye kaydedilir
- **Boşluğa göre ara:** istenen en az/en çok boşluğu (ya da sıkılığı) sağlayan standart geçmeleri bulur
- **IT tablosu:** seçilen ölçü aralığı için IT5–IT16

## Kapsam
ISO 286-1 · nominal 0–500 mm · IT5–IT16 · mil konumları `d e f g h js k m n p r s`, delik konumları `D E F G H JS K M N P R S`
(r/s ve R/S yalnızca ≤120 mm; K/M/N/P–S deliklerinde en az IT6). K, M, N (≤IT8) ve P–S (≤IT7) için Δ düzeltmesi uygulanır.

## Kurulum
    python -m pip install -r requirements.txt
    python -m gecmetek

## Test
    python -m pip install pytest
    python -m pytest tests -q
Elle doğrulanmış geçmelerle sınanır: Ø25 H7/g6 (+7…+41 µm), Ø30 H7/p6 (−35…−1), Ø50 H7/s6 (−59…−18), Ø30 K7 (+6/−15) vb.
IT tablosu ayrıca i = 0.45·∛D + 0.001·D formülüyle tutarlılık için kontrol edilir.

> Kritik parçalarda sonuçları güncel ISO 286-1 / TS ISO 286 tablolarıyla karşılaştırın.

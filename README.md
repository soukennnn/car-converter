# Car Converter

Blender 5 ile otomobil ve motosiklet dönüştürme aracı. Bir yerel modelden FBX, PNG dokuları, üçgen raporu ve isteğe bağlı stüdyo görselleri üretir. Otomobiller için bağımsız bir Unity URP prefabı da hazırlayabilir.

**AI asistanıyla çalışıyorsanız** asistanınıza [AGENTS.md](AGENTS.md) dosyasını ve dönüştürmek istediğiniz yerel dosyanın yolunu verin. Komut satırı sabit bir JSON sonuç biçimi kullanır.

## Hızlı başlangıç

Python 3.9+ ve Blender 5 gerekir. Dönüştürücü Blender içindeki Python ve NumPy ile çalışır. Sisteme ayrıca bpy veya NumPy kurmayın. macOS üzerinde Python 3.9.6 ve Blender 5.3.0 ile denendi. Diğer işletim sistemlerinin komut satırı sürümü doğrulanmadı.

```sh
git clone https://github.com/soukennnn/car-converter.git
cd car-converter
python3 car_converter.py --help
python3 -m unittest discover -s tests
python3 car_converter.py "$HOME/Downloads/vehicle.zip" "$HOME/Models/car-01" --preview --lod
```

Örnekteki girdi yolunu kendi dosyanıza göre değiştirin. Her çalıştırmada **yeni** bir çıktı klasörü seçin. Üst klasörler gerekirse oluşturulur. Araç aktif Unity projelerine veya bu deponun içine yazmayı reddeder.

Blender PATH içinde aranır. Mac'te varsayılan konum `/Applications/Blender.app/Contents/MacOS/Blender`. Başka bir kurulum için `--blender "/path/to/blender"` kullanın veya BLENDER ortam değişkenini tanımlayın.

## macOS paneli

Xcode Command Line Tools, /usr/bin/python3 ve standart konumda Blender varsa şu komutlarla paneli yerel olarak derleyip açabilirsiniz.

```sh
bash mac/build.sh
open "dist/Car Converter.app"
```

Model seçin, araç türünü, bütçeyi ve kaliteyi ayarlayın. Dönüştür düğmesi bir üst klasör seçtirir. Panel onun altında benzersiz bir klasör açar. Sonuçları aç düğmesi HTML raporunu gösterir. Tekrar derlemek için mevcut uygulamayı önce başka yere taşıyın. Paket yerelde imzalanır. Özel maskeler, kesin profil seçimi ve Unity çıktısı için komut satırını kullanın.

## Hangi mod?

| Mod | Kaynak | Varsayılan üçgen hedefi | Ek çıktılar |
|---|---|---:|---|
| car | PC RenderWare DFF + TXD, MMRC, uyumlu PC RSC5 WFT + WTD | 35.000 | --lod ile 30.000 ve 12.000 |
| bike | PC RenderWare DFF + TXD veya MMRC | 32.000 | 28.500 ve 11.500 |
| red75 | 235987 kırmızı G80 modunun belirli parça düzeni | 75.000 | --lod ile 35.000 ve 12.000 |

Her mod ZIP okuyabilir. Tek modeli olan arşiv önerilir. Birden fazla modelde en büyük aday seçilir. Harici doku sözlüğünü modelle aynı dizine ve aynı kök adla koyun. ZIP içerisindeki kurucular çalıştırılmaz. Yalnız güvenilir ve kullanma hakkınız olan dosyaları işleyin. Depoda dönüştürülmüş bir Red 75 örneği bulunur. Kaynak mod arşivi, sesler, oyun kodu ve hesap bilgileri dağıtıma dahil değildir. GTA V YFT/YTD, şifreli arşivler ve farklı platformlara özgü RenderWare türevleri destek kapsamında değil.

### Otomobil

```sh
python3 car_converter.py ~/Downloads/sedan.dff ~/Models/sedan-v1 --target 35000 --length 4.67 --tries 10 --original --lod --preview
```

- Hedef tüm görünen tekerlekleri kapsar. Bütçe üçgen cinsindendir. 0 azaltmayı kapatır. Kaynaktan daha fazla geometri üretilmez.
- Uzunluk metre cinsinden 1–30 arasıdır. 0 kaynak ölçeğini korur. `--threads 4` Blender iş parçacığı ayarıdır.
- Sistem varsayılan olarak 10 adayı 12 teknik açıdan puanlar. Hızlı kontrol için `--tries 1`, belirli bir adayı tekrar üretmek için `--profile 4` kullanın. İkisini aynı anda vermeyin.
- Boyalı panel normal haritası uygun yüzeylerde otomatik hesaplanır. `--no-bake` bu adımı kapatır. `--original` azaltılmamış referans geometriyi ekler. Dönüştürme yine malzeme ve parça düzenini değiştirebilir.
- `--lod` otomobil için 30.001–80.000 arası yakın hedef ister. Raporlarda Blender ve Unity üçgen sayıları farklı çıkabilir. Teslim bütçesini hedef oyun motorunda denetleyin.

### Motosiklet

```sh
python3 car_converter.py ~/Downloads/bike.zip ~/Models/bike-v1 --mode bike --target 32000 --mid 28500 --far 11500 --preview
```

Ön ve arka teker ayrı işlenir. Yakın ≥ orta ≥ uzak ≥ 1.500 olmalıdır. Uzak modeli kapatmak için `--far 0` kullanın. Otomatik temizliği sınırlamak için `--keep-logos` veya `--keep-plates` kullanabilirsiniz. Sonuclar.html doku inceleyicisinde bir bölge seçin. Kopyalanan maske kodunu yeni bir çıktıda tırnak içinde `--mask` ile verin. Örnek biçim `--mask "decal:0.12,0.20,0.28,0.33:263147"`. Birden çok kuralı noktalı virgülle ayırın.

### Red 75

[Hazır BMW M3 G80 Red modelini inceleyin](samples/red75/README.md) · [FBX + PNG indir](https://github.com/soukennnn/car-converter/releases/download/red75-v1/Red75-FBX.zip) · [Unity paketi indir](https://github.com/soukennnn/car-converter/releases/download/red75-v1/Red75-Model.unitypackage)

![Red 75](samples/red75/Preview/Genel.jpg)

```sh
python3 car_converter.py ~/Downloads/235987-bmw-m3-g80-red.zip ~/Models/red-v1 --mode red75 --profile 4 --lod --preview
```

Bu profil yalnız belirtilen model düzeni içindir. Standart tamponları ve tek tavanı seçer, orijinal jant kollarını ve diskleri korur, lastik sırtı için UV ve desen üretir, boyalı panellerde 2048 piksel normal haritası kullanır. Varsayılan ölçeği ve 75.000 hedefini değiştirmeyin. 10 adayı yeniden taramak için profil seçimini kaldırın. Diğer modellerde `--mode car --target 75000` kullanın.

## Unity paketi

Otomobil çıktısına `--unity` ve özgün bir `--id` ekleyin. Editörün çalıştırılabilir dosyasını belirtin. Unity 6000.5.0f1, URP 17.5.0, etkin yerel Unity lisansı ve en az 4 GB geçici boş alan gerekir. İlk çalıştırmada Unity paket çözümlemesi için ağ gerekebilir.

```sh
python3 car_converter.py ~/Downloads/vehicle.zip ~/Models/auto-urp --lod --id sedan_01 --unity "/Applications/Unity/Hub/Editor/6000.5.0f1/Unity.app/Contents/MacOS/Unity"
```

İçe aktarma geçici projede yapılır. Üretilen Unity/*-Model.unitypackage dosyasını önce ayrı bir URP test projesine alın. Prefab Assets/ConvertedVehicles altındadır. Modelde uygun parça hiyerarşisi gerekir. Oturma ve el hedefleri tahminidir. Oyun sürüş kodu, fiyatlandırma, katalog kaydı ve sesler bu bağımsız paketin kapsamı dışındadır.

## Sonuçları inceleme

1. `Sonuclar.html` dosyasını açın. Görsel istiyorsanız komutta `--preview` kullanın.
2. Otomobilde `arac.fbx` ile yanındaki `Textures/` klasörünü birlikte taşıyın. Birden fazla hedef varsa her model kendi alt klasöründedir. Motosiklette LOD0.fbx, LOD1.fbx ve isteğe bağlı LOD2.fbx ortak doku kullanır.
3. `rapor.json` dosyasındaki uyarılara bakın. Camların, ışıkların, plakanın, logoların ve jantların son durumunu gözle kontrol edin. Marka temizliği ve panel onarımı her modda kusursuz çalışmayabilir.
4. Hata durumunda `durum.txt`, `blender.log` ve varsa `Unity.log` dosyasını inceleyin. Günlükler yerel yollar içerebilir. Bunları herkese açık paylaşmayın. Unity aşaması başarısız olursa FBX çıktıları korunur. Yeni deneme için farklı bir klasör seçin.

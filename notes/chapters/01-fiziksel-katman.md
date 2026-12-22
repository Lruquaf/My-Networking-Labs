# Fiziksel katman: kablolar, çiftler ve duplex {#fiziksel}

Ağ iletişimi, bir uçtaki bitin karşı uçta doğru okunmasıyla başlar. Bu bölüm UTP kablo içindeki tellerin nasıl kullanıldığını, straight-through ve crossover kablonun farkını, hub ile switch arasındaki temel ayrımı ve duplex/hız uyumunu anlatıyor.

## Diferansiyel çift: neden iki tel?

::: soru
10/100 Ethernet'te PC'den switch'e giden 1 ve 2 numaralı pinler aynı sinyali mi gönderiyor? Tek bir telle yapılamaz mıydı?
:::

10BASE-T ve 100BASE-TX'te bilgi tek bir telin gerilimiyle değil, **iki telin gerilim farkıyla** taşınır. Buna diferansiyel sinyalleşme denir. Çiftin bir teli +1 V, diğeri −1 V taşıyorsa alıcı +2 V fark ölçer. Kabloya dışarıdan parazit girdiğinde bükümlü iki tel bu paraziti neredeyse eşit alır: ikisine de +0,5 V eklenirse gerilimler +1,5 V ve −0,5 V olur, fark yine +2 V'tur. Yani iki tel aynı verinin iki kopyası değil, tek bir sinyalin iki yarısıdır.

Tellerin birbirine dolanması (twisted pair) iki iletkenin parazitten aynı şekilde etkilenmesini sağlar ve komşu çiftler arasındaki karışmayı (crosstalk) azaltır. Tek telli bir sistem tasarlanabilirdi, ama parazite çok daha açık olurdu; Ethernet'in bakır standartları bu yüzden diferansiyel çiftlerle tanımlandı.

## Neden 1–2 ve 3–6?

T568B kablolamada dört çift şu pinlere yerleşir:

| Pinler | Çift (T568B) | 10/100BASE-TX'te (MDI) |
| --- | --- | --- |
| 1–2 | Turuncu | Gönderme (TX) |
| 3–6 | Yeşil | Alma (RX) |
| 4–5 | Mavi | Kullanılmaz |
| 7–8 | Kahverengi | Kullanılmaz |

::: soru
Alıcı için neden 3 ve 4 değil de 3 ve 6 kullanılıyor?
:::

Çünkü 3 ve 6 aynı bükümlü fiziksel çifte bağlanır; 3 ve 4 farklı çiftlerdendir. Diferansiyel sinyalin iki yarısını farklı çiftlere bölmek (split pair) bükümün sağladığı parazit korumasını ortadan kaldırır. Pin numaralarının ardışık olması elektriksel bir gereklilik değil; önemli olan iki pinin aynı çifte ait olması. 3–6 yerleşimi, ortadaki 4–5 çiftini telefon hatlarına bırakan eski konnektör düzeniyle uyumluluktan gelir.

::: not
1000BASE-T (Gigabit) dört çiftin hepsini **aynı anda iki yönde** kullanır. 10/100'deki "1–2 gönderir, 3–6 alır" tablosu Gigabit için geçerli değil.
:::

## MDI, MDIX ve kablo türleri

PC ve router portları klasik olarak **MDI**'dır: 1–2'den gönderir, 3–6'dan alır. Switch ve hub portları **MDIX**'tir: tam tersini yapar. Bu sayede en sık yapılan bağlantı (PC → switch) iki ucu aynı sırayla sonlandırılmış düz bir kabloyla çalışır.

| Bağlantı (Auto-MDIX yokken) | Örnek | Kablo |
| --- | --- | --- |
| MDI ↔ MDIX | PC–switch, router–switch | Straight-through |
| MDI ↔ MDI | PC–PC, router–router, PC–router | Crossover |
| MDIX ↔ MDIX | Switch–switch | Crossover |

Crossover kablo iki ucun TX ve RX çiftlerini yer değiştirir. Günümüzdeki cihazların çoğu **Auto-MDIX** destekler ve hangi çiftin gönderme, hangisinin alma olduğunu kendisi belirler; yine de CCNA soruları ve Packet Tracer'ın eski cihazları bu tabloyu bilmeni bekler.

::: lab
[Day 02 — Connecting Devices](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-02-connecting-devices.md): cihazlar arası doğru kablo seçimi.
:::

## Hub, switch ve collision domain

Hub bir Layer 1 cihazıdır: bir porttan gelen sinyali diğer tüm portlara tekrarlar, MAC adresi bilmez. Hub'a bağlı bütün cihazlar **aynı collision domain**'dedir. İki cihaz aynı anda gönderirse sinyaller çarpışır. Bu yüzden hub ortamında cihazlar **half-duplex** çalışır ve CSMA/CD kullanır: önce hattı dinler, boşsa gönderir, çarpışma algılarsa rastgele bir süre bekleyip yeniden dener.

::: soru
Half-duplex ise iki PC nasıl aynı anda gönderip çarpışma yaratabiliyor?
:::

Half-duplex "iki cihaz asla aynı anda denemez" demek değildir. İki cihaz hattı aynı anda boş bulup aynı anda göndermeye başlayabilir; çarpışma tam da budur. Half-duplex, ortak ortamda **başarılı** iletimin aynı anda tek yönde olabileceğini anlatır.

Switch'in her portu ayrı bir collision domain'dir. İki PC aynı anda farklı portlardan gönderdiğinde sinyaller aynı kabloda buluşmaz. İki frame aynı çıkış portuna yönelirse switch birini tamponda bekletir; sorun çarpışma değil **kuyruklama** olur. Point-to-point full-duplex linklerde CSMA/CD kullanılmaz.

| Cihaz | Katman | Collision domain | Broadcast domain |
| --- | --- | --- | --- |
| Hub | L1 | Tüm portlar tek domain | Tek domain |
| Switch | L2 | Her port ayrı | VLAN başına tek domain |
| Router | L3 | Her port ayrı | Her port ayrı |

## Hız, duplex ve autonegotiation

Bir linkin iki ucu aynı hızda ve uyumlu duplex ayarında çalışmalıdır. İki uç da `auto` ise ortak desteklenen en iyi modu seçerler. Bir uç elle `speed 100` / `duplex full` yapılıp diğeri `auto` bırakılırsa, auto uç hızı algılayabilir ama duplex için negotiation yapamadığından half'e düşer. Sonuç **duplex mismatch**: link up görünür ama CRC hataları, late collision'lar ve düşük performans oluşur.

```text
interface GigabitEthernet0/1
 speed 100
 duplex full
! Karşı uç da aynı değerlerle elle ayarlanmalı veya iki uç da auto kalmalı.
```

::: dikkat
`show interfaces` çıktısında late collision ve CRC sayaçlarının artması, kablo sorunu kadar duplex mismatch'in de işareti olabilir.
:::

## Kendini sına

1. 10/100BASE-TX'te bir çiftin iki teli neden aynı bilginin iki kopyası değildir?
2. 3 ve 4 numaralı pinleri alıcı çifti olarak kullanmak neden sorun yaratır?
3. Auto-MDIX olmayan iki router'ı doğrudan bağlamak için hangi kablo gerekir?
4. Switch'e aynı anda iki frame geldiğinde neden collision değil kuyruklama olur?
5. Bir uç `100/full`, diğeri `auto` ise ne olur?

::: cevap
1\) Bilgi iki telin gerilim farkındadır; parazit iki tele eşit eklendiği için fark korunur. 2) 3 ve 4 farklı çiftlerdir; split pair bükümün parazit korumasını bozar. 3) Crossover (MDI–MDI). 4) Her switch portu ayrı collision domain'dir; ortak çıkış portunda frame'ler tamponda bekler. 5) Auto uç duplex'i half seçer; duplex mismatch oluşur.
:::

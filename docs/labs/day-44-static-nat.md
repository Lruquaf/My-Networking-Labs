# Day 44 — Static NAT

Bu labda private adresli üç PC'nin internete çıkamamasının nedenini önce ping ile gördüm. Ardından R1'de inside/outside arayüzlerini belirleyip her PC'yi `100.0.0.0/24` bloğundan bir public adrese birebir eşleyen static NAT kurdum. PC'lerden isimle ping attıktan sonra NAT tablosunu inceledim ve tabloyu temizlediğimde hangi girdilerin kaldığını kontrol ettim.

| Alan | Açıklama |
| --- | --- |
| Lab dosyası | [Day 44 Lab - Static NAT.pkt](../../labs/Day%2044%20Lab%20-%20Static%20NAT.pkt) |
| Konu | Private/public adres, inside/outside, inside local/global, static NAT |
| Ortam | Cisco Packet Tracer 9.0.1 |
| Cihazlar | İki Cisco 2911 (biri INTERNET rolünde), bir 2960-24TT, üç PC ve bir server |
| İç ağ | `172.16.0.0/24`, gateway `172.16.0.254` |
| Public blok | `100.0.0.0/24` |

## Topoloji

![Day 44 — İç ağ, NAT yapan R1 ve internet](../assets/day-44-topology.svg)

| Birinci uç | İkinci uç | Kablo | Ağ |
| --- | --- | --- | --- |
| SW1 F0/1–F0/3 | PC1–PC3 | Straight-through | `172.16.0.0/24` |
| SW1 G0/1 | R1 G0/1 | Straight-through | `172.16.0.0/24` |
| R1 G0/0 | INTERNET G0/0 | Crossover | `203.0.113.0/30` |
| INTERNET G0/1 | `8.8.8.8` | Crossover | `8.8.8.0/24` |

| Cihaz | Adres | Not |
| --- | --- | --- |
| PC1 / PC2 / PC3 | `172.16.0.1` / `.2` / `.3` `/24` | DNS `8.8.8.8` |
| R1 G0/1 / G0/0 | `172.16.0.254/24` / `203.0.113.1/30` | Default route → `203.0.113.2` |
| INTERNET Loopback0 | `172.217.175.238/32` | `google.com` |
| `8.8.8.8` | `8.8.8.8/24` | DNS: `google.com → 172.217.175.238` |

INTERNET router'ının iç ağa dönüş için yalnızca `100.0.0.0/24 → 203.0.113.1` rotası var. `172.16.0.0/24` için rotası yok.

## 1. adım: NAT olmadan ping

PC1'den `ping 8.8.8.8` çalışmıyor. Paket R1'in default route'uyla INTERNET'e, oradan sunucuya ulaşıyor. Sorun dönüş yolunda: sunucunun yanıtı `172.16.0.1`'e gidiyor ve INTERNET router'ı bu adres için bir rota bilmiyor.

`172.16.0.0/12`, RFC 1918'de tanımlı private aralıkların biri. Private adresler internette yönlendirilmiyor; gerçek internet router'ları da bu ağlar için rota tutmuyor. Labdaki INTERNET router'ı bu davranışı taklit ediyor.

## 2. adım: Static NAT

```text
interface GigabitEthernet0/1
 ip nat inside
interface GigabitEthernet0/0
 ip nat outside
!
ip nat inside source static 172.16.0.1 100.0.0.1
ip nat inside source static 172.16.0.2 100.0.0.2
ip nat inside source static 172.16.0.3 100.0.0.3
```

| Terim | Bu labda | Anlamı |
| --- | --- | --- |
| Inside local | `172.16.0.1` | İç host'un iç ağda kullandığı adres |
| Inside global | `100.0.0.1` | İç host'un dışarıda göründüğü adres |
| Outside local / global | `8.8.8.8` | Dış host'un adresi; bu labda ikisi aynı |

R1, inside arayüzden gelip outside arayüzden çıkan paketin kaynak adresini inside local'den inside global'e çeviriyor. Dönüşte outside arayüzden gelen paketin hedef adresini tekrar inside local'e çeviriyor. Static NAT birebir ve kalıcı bir eşleme: her PC'nin public adresi her zaman aynı.

`100.0.0.1–3` adresleri R1'in hiçbir arayüzünde tanımlı değil. Dış dünyadan bu adreslere gelen trafiğin R1'e ulaşması için INTERNET router'ındaki `100.0.0.0/24 → 203.0.113.1` rotası gerekiyor.

## 3. adım: Tekrar ping

NAT kurulduktan sonra PC1'den `ping 8.8.8.8`'in çalışması bekleniyor (ping çıktısı dosyada saklanmıyor). Sunucu artık `100.0.0.1`'e yanıt veriyor, INTERNET router'ı bu adresi R1'e yönlendiriyor ve R1 hedefi `172.16.0.1`'e çeviriyor.

Static NAT çift yönlü çalıştığı için dış dünyadan `100.0.0.1`'e başlatılan bağlantı da PC1'e ulaşabiliyor. Bu, iç ağdaki bir sunucuyu dışarıya açmak için kullanışlı; ama sıradan istemciler için gereksiz bir açıklık.

## 4. adım: `ping google.com` ve NAT tablosu

Her PC'den `ping google.com` çalıştırdım. Her ping önce DNS sorgusu (UDP 53, `8.8.8.8`'e), sonra ICMP üretiyor. Ardından:

```text
R1# show ip nat translations
```

Beklenen tablo yapısı:

| Pro | Inside global | Inside local | Outside local | Outside global |
| --- | --- | --- | --- | --- |
| udp | `100.0.0.1:<port>` | `172.16.0.1:<port>` | `8.8.8.8:53` | `8.8.8.8:53` |
| icmp | `100.0.0.1:<id>` | `172.16.0.1:<id>` | `172.217.175.238:<id>` | `172.217.175.238:<id>` |
| — | `100.0.0.1` | `172.16.0.1` | — | — |
| — | `100.0.0.2` | `172.16.0.2` | — | — |
| — | `100.0.0.3` | `172.16.0.3` | — | — |

Protokolü olmayan son üç satır static eşlemelerin kendisi. Protokollü satırlar o anda aktif olan akışlar için oluşturulmuş geçici girdiler. Tablonun gerçek çıktısı dosyada saklanmadığından port/ID değerlerini yazmadım.

## 5. adım: NAT tablosunu temizleme

```text
R1# clear ip nat translation *
R1# show ip nat translations
```

Görevin sorusunun cevabı: temizlemeden sonra **yalnızca üç static eşleme** kalıyor. Akışlar için oluşturulan UDP/ICMP girdileri siliniyor. Static girdiler konfigürasyondan geldiği için `clear` komutu onları kaldırmıyor; ancak `no ip nat inside source static ...` ile silinebiliyorlar.

## Kontroller

```text
show ip nat translations
show ip nat statistics
show running-config | include nat
```

`show ip nat statistics` inside/outside arayüzleri, aktif çeviri sayısını ve hit/miss sayaçlarını gösteriyor. Komut geçmişinde ikisini de çalıştırdığımı görüyorum.

## Kalıcılık

INTERNET router'ının startup-config'i running-config ile aynı. R1'de inside/outside ve üç static NAT satırı yalnızca running-config'de. R1'de `copy running-config startup-config` gerekiyor.

## Öğrendiklerim

- Private adreslerin internette yönlendirilmediğini ve sorunun dönüş yolunda olduğunu gördüm.
- Inside/outside arayüz kavramını ve çevirinin ne zaman yapıldığını öğrendim.
- Inside local, inside global, outside local ve outside global terimlerini tablo üzerinde ayırdım.
- Static NAT'ın birebir ve çift yönlü olduğunu değerlendirdim.
- NAT tablosunda static girdilerle akış girdilerinin farkını gördüm.
- `clear ip nat translation *` komutunun static eşlemeleri silmediğini doğruladım.

## Sonuç

R1'de inside/outside arayüzlerini tanımlayıp üç PC için static NAT kurdum. Bu yapılandırmayla PC'ler `100.0.0.x` adresleriyle internete çıkabiliyor; temizlemeden sonra NAT tablosunda yalnızca static eşlemeler kalıyor. Ping ve NAT tablosu çıktıları dosyada saklanmadığından bunları beklenen davranış olarak yazdım. R1 konfigürasyonunun kaydedilmesi açık kalan adım.

## Kaynaklar

- [RFC 1918 — Address Allocation for Private Internets](https://www.rfc-editor.org/rfc/rfc1918.html)
- [Cisco — Configuring Network Address Translation](https://www.cisco.com/c/en/us/support/docs/ip/network-address-translation-nat/13772-12.html)

[Önceki lab](day-43-ftp-tftp.md) · [Lab kataloğu](../../README.md) · [Sonraki lab: Dynamic NAT](day-45-dynamic-nat.md)

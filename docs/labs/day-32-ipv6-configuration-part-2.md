# Day 32 — EUI-64, Link-Local Next Hop ve IPv6 Statik Rota

Bu labda IPv4'ü hazır iki LAN'a IPv6 ekledim. LAN arayüzlerinde adresin interface ID kısmını EUI-64 ile router'a ürettirdim. Router'lar arası bağlantıda global adres vermeden yalnızca `ipv6 enable` kullandım. PC1 ile PC2 arasındaki IPv6 yolu için her router'a karşı tarafın link-local adresini next hop olarak kullanan statik rotalar yazdım.

| Alan | Açıklama |
| --- | --- |
| Lab dosyası | [Day 32 Lab - IPv6 Configuration (Part 2).pkt](../../labs/Day%2032%20Lab%20-%20IPv6%20Configuration%20%28Part%202%29.pkt) |
| Konu | EUI-64, `ipv6 enable`, link-local adresler ve IPv6 statik rota |
| Ortam | Cisco Packet Tracer 9.0.1 |
| Cihazlar | İki Cisco 2911, iki 2960-24TT ve iki PC |
| IPv6 LAN'ları | `2001:db8::/64` (R1 tarafı), `2001:db8:0:1::/64` (R2 tarafı) |
| Router arası link | IPv4 `192.168.1.0/30`, IPv6 tarafında yalnızca link-local |

## Topoloji

![Day 32 — İki LAN, EUI-64 ve link-local transit bağlantı](../assets/day-32-topology.svg)

| Birinci uç | İkinci uç | Kablo | İşlev |
| --- | --- | --- | --- |
| R1 G0/0 | R2 G0/0 | Crossover | Router'lar arası transit link |
| R1 G0/1 | SW1 G0/1 | Straight-through | R1 LAN gateway bağlantısı |
| R2 G0/1 | SW2 G0/1 | Straight-through | R2 LAN gateway bağlantısı |
| SW1 F0/1 | PC1 F0 | Straight-through | PC1 erişim portu |
| SW2 F0/1 | PC2 F0 | Straight-through | PC2 erişim portu |

Switch'ler varsayılan ayarlarda; IPv4 ve IPv6 çerçevelerini aynı VLAN 1 içinde taşıyorlar.

## Başlangıç durumu: IPv4

| Cihaz / arayüz | IPv4 | Not |
| --- | --- | --- |
| R1 G0/0 | `192.168.1.1/30` | R2'ye bakan transit link |
| R2 G0/0 | `192.168.1.2/30` | R1'e bakan transit link |
| R1 G0/1 | `10.0.1.254/24` | PC1'in IPv4 gateway'i |
| R2 G0/1 | `10.0.2.254/24` | PC2'nin IPv4 gateway'i |
| PC1 | `10.0.1.2/24` | Gateway `10.0.1.254` |
| PC2 | `10.0.2.2/24` | Gateway `10.0.2.254` |

IPv4 tarafında karşı LAN'lar için statik rotalar baştan hazırdı:

```text
R1: ip route 10.0.2.0 255.255.255.0 192.168.1.2
R2: ip route 10.0.1.0 255.255.255.0 192.168.1.1
```

## EUI-64 hesaplama

Görev, adresleri yazmadan önce router'ın üreteceği interface ID'yi hesaplamamı istiyordu. EUI-64 işlemi 48 bitlik MAC adresinden 64 bitlik bir interface ID üretiyor:

1. MAC adresini ortadan ikiye böl.
2. Araya `FFFE` ekle.
3. İlk byte'ın soldan yedinci bitini (U/L biti) ters çevir.

R1 G0/1'in MAC adresi `0030.F236.4502`:

```text
MAC          00 30 F2 | 36 45 02
FFFE ekle    00 30 F2 FF FE 36 45 02
7. bit       00 → 02
Interface ID 0230:F2FF:FE36:4502
Adres        2001:db8::230:f2ff:fe36:4502/64
```

R2 G0/1 için aynı işlem:

```text
MAC          0001.63B0.B802
Interface ID 0201:63FF:FEB0:B802
Adres        2001:db8:0:1:201:63ff:feb0:b802/64
```

Baştaki sıfır kısaltıldığından `0230` grubu `230`, `0201` grubu `201` olarak görünüyor.

## Router konfigürasyonu

R1:

```text
ipv6 unicast-routing
!
interface GigabitEthernet0/1
 ipv6 address 2001:DB8::/64 eui-64
!
interface GigabitEthernet0/0
 ipv6 enable
!
ipv6 route 2001:DB8:0:1::/64 GigabitEthernet0/0 FE80::201:63FF:FEB0:B801
```

R2:

```text
ipv6 unicast-routing
!
interface GigabitEthernet0/1
 ipv6 address 2001:DB8:0:1::/64 eui-64
!
interface GigabitEthernet0/0
 ipv6 enable
!
ipv6 route 2001:DB8::/64 GigabitEthernet0/0 FE80::230:F2FF:FE36:4501
```

`eui-64` anahtar kelimesiyle yalnızca prefix'i yazıyorum, son 64 biti router dolduruyor. Komut geçmişinde `ipv6 address ?` ve `ipv6 address 2001:db8::/64 ?` ile seçenekleri inceleyip sonra `eui-64` ekledim.

## `ipv6 enable` ve link-local adresler

Görevin üçüncü adımı, router'lar arası G0/0 arayüzlerinde global adres tanımlamadan IPv6'yı açmaktı. `ipv6 enable` arayüzde IPv6 işlemeyi başlatıyor ve otomatik bir link-local adres oluşturuyor. Global adres atanmıyor.

| Arayüz | Link-local | Kullanım |
| --- | --- | --- |
| R1 G0/0 | `fe80::230:f2ff:fe36:4501` | R2'nin next hop'u |
| R2 G0/0 | `fe80::201:63ff:feb0:b801` | R1'in next hop'u |

Router'lar arası linkin IPv6 tarafında global prefix yok. Bu yüzden iki LAN'ın `/64` prefix'leri dışında üçüncü bir IPv6 subnet'i planlamam gerekmedi. Transit link yalnızca komşu router'a ulaşmak için kullanılıyor; uçtan uca trafiğin kaynağı ve hedefi her zaman LAN'lardaki global adresler.

## Statik rota: link-local next hop için çıkış arayüzü şart

Rotayı ilk denemede çıkış arayüzü olmadan yazdım:

```text
ipv6 route 2001:db8:0:1::/64 FE80::201:63FF:FEB0:B801
```

Hemen ardından aynı rotayı `g0/0` ekleyerek tekrar girdim. Son konfigürasyonda yalnızca arayüzlü sürüm var. Link-local adresler her linkte yeniden kullanılabildiği için `fe80::...` tek başına hangi linkteki komşuyu kastettiğimi belirtmiyor. Router'ın next hop'u bulabilmesi için çıkış arayüzü de gerekiyor:

```text
ipv6 route <prefix> <çıkış arayüzü> <link-local next hop>
```

Bu farkı IPv4'ten ayıran nokta şu: IPv4 next hop adresi tek başına bağlı bir subnet'e düşüyor ve hangi arayüzden çıkılacağı routing table'dan bulunuyor. `fe80::/10` ise her arayüzde ortak.

## PC ayarları

| PC | IPv6 adres | IPv6 gateway |
| --- | --- | --- |
| PC1 | `2001:db8::2/64` | `2001:db8::230:f2ff:fe36:4502` |
| PC2 | `2001:db8:0:1::2/64` | `2001:db8:0:1:201:63ff:feb0:b802` |

PC'lerin gateway'i olarak router'ların EUI-64 ile üretilen global adreslerini yazdım. Bu, önceden yaptığım EUI-64 hesabının doğru olmasına bağlı. Yanlış hesaplanmış bir gateway, Neighbor Discovery'nin çözemeyeceği bir adres anlamına gelir. Gateway olarak router'ın LAN link-local adresi de kullanılabilirdi.

PC'lerin link-local adresleri de MAC'ten türetilmiş: PC1 `fe80::260:70ff:fe35:c92e`, PC2 `fe80::201:43ff:fe8b:2d12`.

## Paket yolu

PC1'den PC2'ye (`2001:db8:0:1::2`):

1. PC1 hedefin kendi `/64`'ü dışında olduğunu görür ve paketi gateway'e (`...:4502`) gönderir.
2. R1, `2001:db8:0:1::/64` için statik rotayı seçer ve paketi G0/0'dan R2'nin link-local adresine iletir.
3. R2 için hedef doğrudan bağlı LAN; paketi G0/1'den PC2'ye teslim eder.
4. Yanıt, R2'deki `2001:db8::/64` statik rotasıyla R1'in link-local adresine döner.

Her iki yönde de rota olması gerekiyor. Sadece R1'e rota eklemek, yanıt paketinin geri dönememesi demek.

## Kontroller

R1/R2 üzerinde:

```text
show ipv6 interface brief
show ipv6 interface GigabitEthernet0/1
show ipv6 route
show ipv6 neighbors
```

PC1'de:

```text
ipconfig
ping 2001:db8:0:1::2
```

Komut geçmişinde `do sh ipv6 int br` ile adresleri ve EUI-64 sonuçlarını kontrol ettiğim görülüyor. PC'lerden alınan ping çıktıları dosyaya kaydedilmediği için uçtan uca erişimi sayısal sonuçla belirtmiyorum.

## Kalıcılık

İki router'ın startup-config'inde IPv4 ayarları var. Eklediğim `ipv6 unicast-routing`, `ipv6 address ... eui-64`, `ipv6 enable` ve `ipv6 route` satırlarının hiçbiri henüz kayıtlı değil. Kontrollerden sonra iki router'da da:

```text
copy running-config startup-config
```

## Öğrendiklerim

- EUI-64 interface ID'yi MAC adresinden elle hesapladım ve router'ın ürettiğiyle karşılaştırdım.
- U/L bitinin ters çevrilmesinin ilk grubu nasıl değiştirdiğini gördüm.
- `ipv6 enable` ile global adres olmadan link-local adres oluşturdum.
- Transit linkte global IPv6 prefix'e ihtiyaç olmadan yönlendirme yapılabildiğini gördüm.
- Link-local next hop kullanan statik rotada çıkış arayüzünün zorunlu olduğunu öğrendim.
- IPv6 statik yönlendirmenin de iki yönlü planlanması gerektiğini uyguladım.

## Sonuç

İki LAN'a EUI-64 ile IPv6 adresleri verdim, transit linkte yalnızca link-local adresleri kullandım ve iki yönlü IPv6 statik rotaları kurdum. PC'lerin IPv6 adres ve gateway'leri tanımlı. Uçtan uca ping sonuçlarının doğrulanması ve router'lardaki IPv6 ayarlarının kaydedilmesi açık kalan adımlar.

## Kaynaklar

- [Cisco — IPv6 adresleme ve EUI-64](https://www.cisco.com/c/en/us/td/docs/ios-xml/ios/ipv6_basic/configuration/xe-16/ip6b-xe-16-book/ip6-add-basic-conn-xe.html)
- [RFC 4291 — IPv6 Addressing Architecture](https://www.rfc-editor.org/rfc/rfc4291.html)

[Önceki lab](day-31-ipv6-configuration-part-1.md) · [Lab kataloğu](../../README.md) · [Sonraki lab: IPv6 Static Routes](day-33-ipv6-static-routes.md)

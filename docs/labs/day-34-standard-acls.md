# Day 34 — Standard ACL ile Ağ Politikası

Bu labda iki router arasında OSPF ile tam erişim kurdum, ardından erişimi dört politikaya göre standard ACL'lerle daralttım. R1'de numaralı, R2'de isimli standard ACL kullandım. Standard ACL'ler yalnızca kaynak adrese baktığı için hepsini hedefe en yakın arayüze, çıkış (`out`) yönünde uyguladım. Son dosyada R2'nin SRV2 tarafındaki arayüze yanlış ACL'in bağlandığını tespit ettim.

| Alan | Açıklama |
| --- | --- |
| Lab dosyası | [Day 34 Lab - Standard ACLs.pkt](../../labs/Day%2034%20Lab%20-%20Standard%20ACLs.pkt) |
| Konu | Numaralı ve isimli standard ACL, ACL yerleşimi, OSPF ile temel erişim |
| Ortam | Cisco Packet Tracer 9.0.1 |
| Cihazlar | İki Cisco 2911, dört 2960-24TT, dört PC ve iki server |
| LAN'lar | `172.16.1.0/24`, `172.16.2.0/24` (R1); `192.168.1.0/24`, `192.168.2.0/24` (R2) |
| Router arası | `203.0.113.0/30`, serial |

## Topoloji

![Day 34 — İki router, dört LAN ve standard ACL yerleşimi](../assets/day-34-topology.svg)

| Birinci uç | İkinci uç | Kablo | LAN |
| --- | --- | --- | --- |
| R1 S0/0/0 | R2 S0/0/0 | Serial (R1 DCE, 128000) | `203.0.113.0/30` |
| R1 G0/0 | SW1 G0/1 | Straight-through | `172.16.1.0/24` |
| R1 G0/1 | SW2 G0/1 | Straight-through | `172.16.2.0/24` |
| R2 G0/0 | SW3 G0/1 | Straight-through | `192.168.1.0/24` |
| R2 G0/1 | SW4 G0/1 | Straight-through | `192.168.2.0/24` |
| SW1 F0/1, F0/2 | PC1, PC2 | Straight-through | `172.16.1.0/24` |
| SW2 F0/1, F0/2 | PC3, PC4 | Straight-through | `172.16.2.0/24` |
| SW3 F0/1 | SRV1 | Straight-through | `192.168.1.0/24` |
| SW4 F0/1 | SRV2 | Straight-through | `192.168.2.0/24` |

## Adres planı

| Cihaz | IPv4 | Gateway |
| --- | --- | --- |
| PC1 | `172.16.1.1/24` | `172.16.1.254` |
| PC2 | `172.16.1.2/24` | `172.16.1.254` |
| PC3 | `172.16.2.1/24` | `172.16.2.254` |
| PC4 | `172.16.2.2/24` | `172.16.2.254` |
| SRV1 | `192.168.1.100/24` | `192.168.1.254` |
| SRV2 | `192.168.2.100/24` | `192.168.2.254` |
| R1 S0/0/0 | `203.0.113.1/30` | — |
| R2 S0/0/0 | `203.0.113.2/30` | — |

## 1. adım: OSPF ile tam erişim

ACL'leri yazmadan önce bütün LAN'ların birbirine ulaşabilmesi gerekiyordu. İki router'da OSPF process 1 açtım ve bağlı ağları area 1'e ekledim:

```text
router ospf 1
 network 172.16.1.0 0.0.0.255 area 1
 network 172.16.2.0 0.0.0.255 area 1
 network 203.0.113.0 0.0.0.3 area 1
```

R2'de aynı yapı `192.168.1.0` ve `192.168.2.0` ağlarıyla kuruldu. Tek alanlı bir OSPF tasarımında alanın area 0 olması şart değil; iki router da aynı alanda olduğu için komşuluk kurulabiliyor.

### `213` yazım hatası

Seri linki ilk denemede `213.0.113.0 0.0.0.3` olarak girdim. `show ip ospf interface brief` çıktısında seri arayüz görünmeyince wildcard'ı `0.0.0.1` ile değiştirmeyi denedim. Asıl sorun wildcard değil, adresin yanlış yazılmasıydı (`203` yerine `213`). Doğru satırı girdikten sonra komşuluk kuruldu ve `show ip route` ile karşı LAN'ların OSPF rotaları geldi.

İki yanlış satır hâlâ konfigürasyonda duruyor:

```text
 network 213.0.113.0 0.0.0.3 area 1
 network 213.0.113.0 0.0.0.1 area 1
```

Hiçbir arayüzle eşleşmedikleri için çalışmayı bozmuyorlar ama gereksizler. Temizlik için:

```text
router ospf 1
 no network 213.0.113.0 0.0.0.3 area 1
 no network 213.0.113.0 0.0.0.1 area 1
```

## 2. adım: Politikalar ve ACL yerleşimi

| Politika | ACL | Uygulandığı yer |
| --- | --- | --- |
| Yalnızca PC1 ve PC3, `192.168.1.0/24`'e erişebilir | `TO_SRV1` (isimli) | R2 G0/0 out |
| `172.16.2.0/24`, `192.168.2.0/24`'e erişemez | `TO_SRV_2` (isimli) | R2 G0/1 out olmalı |
| `172.16.1.0/24`, `172.16.2.0/24`'e erişemez | `2` (numaralı) | R1 G0/1 out |
| `172.16.2.0/24`, `172.16.1.0/24`'e erişemez | `1` (numaralı) | R1 G0/0 out |

Standard ACL yalnızca kaynak IP'ye baktığından kaynağa yakın yerleştirilirse, o kaynağın gitmesine izin verilen diğer hedeflere giden trafiği de engeller. Örneğin `172.16.2.0/24`'ü R1 G0/1 girişinde engelleseydim, PC3/PC4 hiçbir yere gidemezdi. Bu yüzden her ACL'i korunan hedefin LAN arayüzüne, `out` yönünde koydum.

### R1 — numaralı ACL'ler

```text
access-list 1 deny 172.16.2.0 0.0.0.255
access-list 1 permit any
access-list 2 deny 172.16.1.0 0.0.0.255
access-list 2 permit any
!
interface GigabitEthernet0/0
 ip access-group 1 out
interface GigabitEthernet0/1
 ip access-group 2 out
```

Her ACL'in sonunda örtük bir `deny any` var. `permit any` satırı olmasaydı, diğer LAN'lardan ve R2 tarafından gelen trafik de engellenirdi.

### R2 — isimli ACL'ler

```text
ip access-list standard TO_SRV1
 permit host 172.16.1.1
 permit host 172.16.2.1
 deny any
!
ip access-list standard TO_SRV_2
 deny 172.16.2.0 0.0.0.255
 permit any
```

Host girişlerini `permit 172.16.1.1 0.0.0.0` şeklinde, sıra numarasıyla yazdım. IOS bunları `permit host ...` olarak gösteriyor. `TO_SRV1`'deki açık `deny any`, örtük deny ile aynı işi yapıyor ama politikayı okunur kılıyor.

`TO_SRV_2`'nin ilk satırını yanlışlıkla `permit` olarak girmiştim. İsimli ACL'in avantajını kullanıp yalnızca o satırı `no 1` ile silip `1 deny 172.16.2.0 0.0.0.255` olarak yeniden yazdım. Numaralı ACL'de aynı düzeltme için tüm listeyi yeniden yazmam gerekebilirdi.

### Bulgu: R2 G0/1'e yanlış ACL bağlı

Son konfigürasyonda R2'nin iki LAN arayüzünde de aynı ACL var:

```text
interface GigabitEthernet0/0
 ip access-group TO_SRV1 out
interface GigabitEthernet0/1
 ip access-group TO_SRV1 out
```

Komut geçmişinde `TO_SRV1`'i bitirdikten sonra önce `int g0/0`, hemen ardından `int g0/1` girdiğimi ve ACL'i ilk olarak G0/1'e uyguladığımı görüyorum. Sonra G0/0'a da aynı ACL'i ekledim. `TO_SRV_2` ise tanımlı ama hiçbir arayüze bağlı değil.

Sonuç olarak SRV2'ye de yalnızca PC1 ve PC3 erişebiliyor. Bu, politikadan daha kısıtlayıcı: PC2'nin (`172.16.1.2`) SRV2'ye erişmesi gerekirken engelleniyor. Düzeltme:

```text
interface GigabitEthernet0/1
 no ip access-group TO_SRV1 out
 ip access-group TO_SRV_2 out
```

Bir arayüzde her yön için tek bir IPv4 ACL olabiliyor. `ip access-group TO_SRV_2 out` girildiğinde eskisinin yerine geçer, ancak `no` satırı niyeti açıkça gösteriyor.

## Beklenen erişim matrisi (düzeltmeden sonra)

| Kaynak → Hedef | 172.16.1.0 | 172.16.2.0 | SRV1 | SRV2 |
| --- | --- | --- | --- | --- |
| PC1 `172.16.1.1` | — | Engel (ACL 2) | İzin | İzin |
| PC2 `172.16.1.2` | — | Engel (ACL 2) | Engel | İzin |
| PC3 `172.16.2.1` | Engel (ACL 1) | — | İzin | Engel |
| PC4 `172.16.2.2` | Engel (ACL 1) | — | Engel | Engel |

Son dosyadaki haliyle SRV2 sütunu PC1: izin, PC2: engel, PC3: izin, PC4: engel şeklinde çalışıyor. PC3'ün SRV2'ye erişmesi de politikaya aykırı.

Outbound ACL'ler router'ın kendi ürettiği trafiği filtrelemiyor. Bu yüzden `TO_SRV1`'deki `deny any`, OSPF Hello paketlerini etkilemiyor; zaten LAN arayüzlerinde OSPF komşusu yok.

## Kontroller

```text
show access-lists
show ip interface GigabitEthernet0/1
show ip ospf neighbor
show ip route ospf
```

`show access-lists` çıktısındaki eşleşme sayaçları, ping testlerinin hangi satıra takıldığını gösteriyor. Komut geçmişinde R1'de testler sırasında `show access-lists`'i art arda çalıştırarak sayaçları izlediğimi görüyorum. Ping çıktıları dosyaya kaydedilmediğinden matrisi beklenen davranış olarak yazdım.

## Kalıcılık

İki router'ın startup-config'inde yalnızca adresler var. OSPF ayarları, dört ACL ve `ip access-group` satırları kaydedilmemiş. R2'deki düzeltmeden ve `213` satırlarının temizliğinden sonra her iki router'da `copy running-config startup-config` gerekiyor.

## Öğrendiklerim

- Standard ACL'in yalnızca kaynak adrese bakması nedeniyle hedefe yakın yerleştirilmesini uyguladım.
- Numaralı ve isimli standard ACL'leri aynı labda karşılaştırdım.
- İsimli ACL'de tek bir satırı sıra numarasıyla silip yeniden yazdım.
- Örtük `deny any` yüzünden `permit any` satırının gerekliliğini gördüm.
- OSPF `network` komutunda adres yazım hatasının wildcard sorunu gibi görünebileceğini fark ettim.
- Bir ACL'in tanımlı olmasının uygulanmış olması anlamına gelmediğini, arayüz bağlamasının ayrıca kontrol edilmesi gerektiğini öğrendim.

## Sonuç

OSPF ile dört LAN arasında erişim kurdum ve dört politikayı standard ACL'lerle hedefe yakın noktalarda uyguladım. R1'deki numaralı ACL'ler politikaya uygun. R2'de `TO_SRV_2` yerine `TO_SRV1` G0/1'e bağlandığı için SRV2 politikası yanlış uygulanıyor. Bu düzeltme, gereksiz `213` network satırlarının silinmesi, erişim testleri ve ayarların kaydı açık kalan adımlar.

## Kaynaklar

- [Cisco — IP Access List Overview](https://www.cisco.com/c/en/us/td/docs/ios-xml/ios/sec_data_acl/configuration/xe-16/sec-data-acl-xe-16-book/sec-access-list-overview.html)
- [Cisco — Configuring IP Access Lists](https://www.cisco.com/c/en/us/support/docs/security/ios-firewall/23602-confaccesslists.html)

[Önceki lab](day-33-ipv6-static-routes.md) · [Lab kataloğu](../../README.md) · [Sonraki lab: Extended ACLs](day-35-extended-acls.md)

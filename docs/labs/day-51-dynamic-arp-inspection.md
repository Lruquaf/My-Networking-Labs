# Day 51 — Dynamic ARP Inspection

Bu labda Day 50'deki topolojide DHCP sunucusunu ve DHCP snooping'i bu kez eksiksiz kurdum. Ardından iki switch'te Dynamic ARP Inspection (DAI) açtım. Router ve switch'lere bakan portları trusted yaptım ve ek doğrulama kontrollerinin hepsini etkinleştirdim. DAI, untrusted portlardan gelen ARP mesajlarını DHCP snooping binding tablosuyla karşılaştırarak ARP spoofing saldırılarını engelliyor.

| Alan | Açıklama |
| --- | --- |
| Lab dosyası | [Day 51 Lab - Dynamic ARP Inspection.pkt](../../labs/Day%2051%20Lab%20-%20Dynamic%20ARP%20Inspection.pkt) |
| Konu | ARP spoofing, DAI, DHCP snooping binding tablosu, `validate` kontrolleri |
| Ortam | Cisco Packet Tracer 9.0.1 |
| Cihazlar | Bir Cisco 2911, iki 2960-24TT ve üç PC |
| Ağ | `192.168.1.0/24`, gateway `192.168.1.1` |

## Topoloji

![Day 51 — DAI ve DHCP snooping trusted portları](../assets/day-51-topology.svg)

| Birinci uç | İkinci uç | DHCP snooping | DAI |
| --- | --- | --- | --- |
| R1 G0/0 | SW1 G0/2 | Trusted | Trusted |
| SW1 G0/1 | SW2 G0/1 | SW1: untrusted · SW2: trusted | İki tarafta trusted |
| SW2 F0/1–F0/3 | PC1–PC3 | Untrusted | Untrusted |

R1'de ayrıca `8.8.8.8/32` adresli bir Loopback0 hazır geliyor.

## 1. adım: DHCP sunucusu

```text
ip dhcp excluded-address 192.168.1.1 192.168.1.9
ip dhcp pool POOL1
 network 192.168.1.0 255.255.255.0
 default-router 192.168.1.1
```

## 2. adım: DHCP snooping

SW1:

```text
ip dhcp snooping
ip dhcp snooping vlan 1
no ip dhcp snooping information option
interface GigabitEthernet0/2
 ip dhcp snooping trust
```

SW2:

```text
ip dhcp snooping
ip dhcp snooping vlan 1
no ip dhcp snooping information option
interface GigabitEthernet0/1
 ip dhcp snooping trust
```

Day 50'deki iki eksik burada tamamlandı: global `ip dhcp snooping` komutu girildi ve option 82 iki switch'te kapatıldı. SW2'de option 82'yi önce unuttuğumu, sonradan eklediğimi komut geçmişinde görüyorum.

## 3. adım: DAI

SW1:

```text
ip arp inspection vlan 1
ip arp inspection validate src-mac dst-mac ip
interface range GigabitEthernet0/1 - 2
 ip arp inspection trust
```

SW2:

```text
ip arp inspection vlan 1
ip arp inspection validate src-mac dst-mac ip
interface GigabitEthernet0/1
 ip arp inspection trust
```

DAI, untrusted portlardan gelen her ARP mesajındaki gönderen IP/MAC çiftini DHCP snooping binding tablosuyla karşılaştırıyor. Tabloda olmayan bir eşleme (örneğin bir saldırganın kendini gateway olarak tanıtan gratuitous ARP'si) düşürülüyor. Trusted portlardan gelen ARP mesajları kontrol edilmiyor.

| `validate` kontrolü | Karşılaştırılan alanlar |
| --- | --- |
| `src-mac` | Ethernet başlığındaki kaynak MAC ile ARP gövdesindeki gönderen MAC |
| `dst-mac` | Ethernet başlığındaki hedef MAC ile ARP yanıtındaki hedef MAC |
| `ip` | Geçersiz IP'ler (`0.0.0.0`, `255.255.255.255`, multicast) |

`validate` komutunda seçenekleri aynı satırda vermek gerekiyor. Ayrı satırlarda girilirse her yeni satır öncekinin yerine geçiyor. Komut sırası (`dst-mac src-mac ip`) önemli değil; running-config'de `src-mac dst-mac ip` olarak görünüyor.

### Trust seçimi

Görev "router veya switch'e bağlı portları trust et" diyordu:

- SW1 G0/2 (R1) ve G0/1 (SW2) trusted. R1 adresini DHCP ile almadığı için binding tablosunda yok; port untrusted olsaydı R1'in ARP mesajları düşerdi.
- SW2 G0/1 (SW1) trusted. SW1 tarafında da trusted olduğu için iki switch arasındaki ARP trafiği iki kez kontrol edilmiyor.
- PC portları untrusted. PC'lerin ARP mesajları SW2'nin binding tablosuyla kontrol ediliyor.

DHCP snooping'de SW1 G0/1'in untrusted bırakılması doğru, DAI'de trusted olması da doğru: iki özellik farklı soruyu cevaplıyor.

## Test

Komut geçmişinin sonunda PC1'de `iponfig` yazdığımı görüyorum; yazım hatası nedeniyle komut çalışmadı ve kaydedilmiş dosyada PC1'in IP adresi yok. Bu yüzden DHCP ve DAI'nin uçtan uca çalışması dosyada doğrulanmamış.

Beklenen akış: PC1 `ipconfig /renew` ile adres alıyor, SW2 binding tablosuna PC1'in IP/MAC/port bilgisini yazıyor ve PC1'in ARP mesajları bu kayda uyduğu için geçiyor. Statik adresli bir host ise binding tablosunda olmadığı için DAI tarafından engelleniyor; bunun için `arp access-list` ile statik istisna tanımlanabiliyor.

Komut geçmişinde SW1 G0/1 ve iki switch'in VLAN 1 arayüzünde `no shutdown` girdiğimi de görüyorum; bunlar DAI ile ilgili değil.

## Kontroller

```text
show ip dhcp snooping binding
show ip arp inspection
show ip arp inspection interfaces
show ip arp inspection statistics
```

Komut geçmişinde `show run | section arp` ve `show run | section dhcp` ile yapılandırmayı kontrol ettiğimi görüyorum.

## Kalıcılık

R1'deki DHCP havuzu, iki switch'teki DHCP snooping ve DAI satırları yalnızca running-config'de. Üç cihazda `copy running-config startup-config` gerekiyor.

## Öğrendiklerim

- ARP spoofing saldırısının mantığını ve DAI'nin buna karşı nasıl çalıştığını öğrendim.
- DAI'nin DHCP snooping binding tablosuna dayandığını gördüm.
- Trusted port seçiminde DHCP almayan cihazların (router) dikkate alınması gerektiğini değerlendirdim.
- `validate` seçeneklerinin tek satırda verilmesi gerektiğini öğrendim.
- Aynı portun DHCP snooping'de untrusted, DAI'de trusted olabileceğini fark ettim.
- Day 50'deki eksikleri (global komut, option 82) bu labda tamamladım.

## Sonuç

İki switch'te DHCP snooping'i eksiksiz kurup DAI'yi tüm doğrulama kontrolleriyle açtım. Router ve switch'lere bakan portları trusted yaptım. PC1'in DHCP ile adres alıp almadığının ve DAI istatistiklerinin kontrolü ile konfigürasyonların kaydedilmesi açık kalan adımlar.

## Kaynaklar

- [RFC 826 — An Ethernet Address Resolution Protocol](https://www.rfc-editor.org/rfc/rfc826.html)
- [Cisco — Configuring Dynamic ARP Inspection (Catalyst 2960)](https://www.cisco.com/c/en/us/td/docs/switches/lan/catalyst2960/software/release/12-2_55_se/configuration/guide/scg_2960/swdynarp.html)

[Önceki lab](day-50-dhcp-snooping.md) · [Lab kataloğu](../../README.md) · [Sonraki lab: STP & HSRP Synchronization](day-52-stp-hsrp-synchronization.md)

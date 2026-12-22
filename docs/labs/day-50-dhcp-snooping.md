# Day 50 — DHCP Snooping

Bu labda R1'i DHCP sunucusu olarak yapılandırdım ve iki switch'te DHCP snooping ayarlarına başladım. Sunucuya doğru bakan uplink'leri trusted yaptım. Görevin asıl sorusu, snooping açıldıktan sonra PC1'in neden adres alamadığıydı. Bu raporda kaydedilmiş dosyanın durumunu ve sorunun nedenini ayrı ayrı anlatıyorum: dosyada snooping tam olarak açılmamış ve PC1'in adres alması doğrulanmamış.

| Alan | Açıklama |
| --- | --- |
| Lab dosyası | [Day 50 Lab - DHCP Snooping.pkt](../../labs/Day%2050%20Lab%20-%20DHCP%20Snooping.pkt) |
| Konu | DHCP snooping, trusted/untrusted port, option 82, binding tablosu |
| Ortam | Cisco Packet Tracer 9.0.1 |
| Cihazlar | Bir Cisco 2911, iki 2960-24TT ve üç PC |
| Ağ | `192.168.1.0/24`, gateway `192.168.1.1` |

## Topoloji

![Day 50 — DHCP sunucusu R1, iki switch ve istemciler](../assets/day-50-topology.svg)

| Birinci uç | İkinci uç | Snooping |
| --- | --- | --- |
| R1 G0/0 | SW1 G0/2 | SW1 G0/2 trusted |
| SW1 G0/1 | SW2 G0/1 | SW2 G0/1 trusted, SW1 G0/1 untrusted |
| SW2 F0/1–F0/3 | PC1–PC3 | Untrusted |

Yalnızca PC1 DHCP istemcisi olarak ayarlı; PC2 ve PC3'te adres yok.

## 1. adım: DHCP sunucusu

```text
ip dhcp excluded-address 192.168.1.1 192.168.1.9
ip dhcp pool POOL1
 network 192.168.1.0 255.255.255.0
 default-router 192.168.1.1
```

İlk dokuz adres havuzdan çıkarıldı, istemciler `192.168.1.10`'dan itibaren adres alıyor.

## 2. adım: DHCP snooping

Dosyadaki SW1 konfigürasyonu:

```text
ip dhcp snooping vlan 1
interface GigabitEthernet0/2
 ip dhcp snooping trust
```

Dosyadaki SW2 konfigürasyonu:

```text
ip dhcp snooping vlan 1
interface GigabitEthernet0/1
 ip dhcp snooping trust
```

DHCP snooping, untrusted portlardan gelen sunucu mesajlarını (OFFER, ACK, NAK) düşürüyor. Böylece ağa bağlanan sahte bir DHCP sunucusu istemcilere yanlış gateway veya DNS veremiyor. İstemci mesajları (DISCOVER, REQUEST) untrusted portlarda kabul ediliyor ve switch verilen adresleri binding tablosuna yazıyor. Bu tablo Day 51'deki DAI'nin temelini oluşturuyor.

Trust ayarı doğru yönde: iki switch'te de sunucuya giden yoldaki port trusted. SW1 G0/1 untrusted kalabiliyor, çünkü o porttan yalnızca istemci mesajları geliyor.

### Bulgu: Global `ip dhcp snooping` eksik

Dosyada iki switch'te de yalnızca `ip dhcp snooping vlan 1` var. DHCP snooping'i genel olarak açan `ip dhcp snooping` komutu yok. IOS'ta bu komut olmadan VLAN ayarı tek başına snooping'i etkinleştirmiyor. Day 51'de aynı adımı tekrarlarken önce bu komutu girdiğimi görüyorum.

## 3. adım: PC1'de `ipconfig /renew`

Komut geçmişinde PC1'de `iponfig /release` ve `iponfig /renew` yazdığımı görüyorum. Yazım hatası nedeniyle komutlar çalışmadı ve kaydedilmiş dosyada PC1'in IP adresi yok. Bu yüzden 3. adımın sonucu dosyada doğrulanmamış.

Görevin beklediği sorun option 82:

1. Snooping açık olduğunda SW2, PC1'in DISCOVER mesajına varsayılan olarak DHCP option 82 (relay agent information) ekliyor ve `giaddr` alanını `0.0.0.0` bırakıyor.
2. SW1, option 82 içeren bu mesajı untrusted G0/1 portundan alıyor. Varsayılan olarak untrusted bir porttan gelen option 82'li DHCP paketini düşürüyor.
3. SW1 G0/1 trusted olsaydı bile R1, `giaddr` sıfırken option 82 içeren isteği kabul etmeyebiliyor.

Görevin sorusunun cevabı: **Hayır, çalışmıyor.** Snooping açıldığında PC1 adres alamıyor; nedeni SW2'nin eklediği option 82.

## 4. adım: Düzeltme

```text
SW2(config)# no ip dhcp snooping information option
```

Option 82'yi ekleyen switch SW2 olduğu için düzeltme SW2'de yeterli. Day 51'de iki switch'te de bu komutu kullandım. Alternatifler: SW1'de `ip dhcp snooping information option allow-untrusted` veya R1'de `ip dhcp relay information trust-all`.

Kaydedilmiş dosyada bu düzeltme yok. Labın tamamlanması için:

```text
SW1(config)# ip dhcp snooping
SW2(config)# ip dhcp snooping
SW2(config)# no ip dhcp snooping information option
PC1> ipconfig /renew
```

Komut geçmişinin sonunda R1, SW1 ve SW2'de `interface vlan1` altında `no shutdown` girdiğimi görüyorum. Bunun DHCP sorunuyla ilgisi yok; R1'de VLAN 1 arayüzü yönlendirme yapmıyor.

## Kontroller

```text
show ip dhcp snooping
show ip dhcp snooping binding
show ip dhcp binding
```

PC1'de `ipconfig` ile alınan adres, R1'de `show ip dhcp binding` ile sunucu tarafındaki kayıt, switch'lerde `show ip dhcp snooping binding` ile binding tablosu kontrol ediliyor.

## Kalıcılık

R1'deki DHCP havuzu, iki switch'teki snooping satırları yalnızca running-config'de. Düzeltmeler yapıldıktan sonra üç cihazda `copy running-config startup-config` gerekiyor.

## Öğrendiklerim

- DHCP snooping'in sahte DHCP sunucularına karşı nasıl koruma sağladığını öğrendim.
- Trusted portun sunucuya giden yön olduğunu topoloji üzerinde belirledim.
- DHCP snooping'i açmak için hem global komutun hem VLAN komutunun gerektiğini fark ettim.
- Snooping'in varsayılan olarak option 82 eklediğini ve bunun zincirleme switch'lerde sorun yarattığını gördüm.
- Option 82 sorununun üç farklı yerden çözülebileceğini karşılaştırdım.
- Komut yazım hatalarının (`iponfig`) testi sessizce boşa çıkarabileceğini komut geçmişinden fark ettim.

## Sonuç

R1'de DHCP havuzunu ve iki switch'te snooping trust ayarlarını yaptım. Kaydedilmiş dosyada global `ip dhcp snooping` komutu ve option 82 düzeltmesi eksik, PC1 de adres almamış. Bu adımların eklenmesi, PC1'de `ipconfig /renew` ile testin tekrarlanması ve konfigürasyonların kaydedilmesi açık kalan adımlar. Aynı yapı Day 51'de eksiksiz kuruldu.

## Kaynaklar

- [RFC 3046 — DHCP Relay Agent Information Option](https://www.rfc-editor.org/rfc/rfc3046.html)
- [Cisco — Configuring DHCP Features (Catalyst 2960)](https://www.cisco.com/c/en/us/td/docs/switches/lan/catalyst2960/software/release/12-2_55_se/configuration/guide/scg_2960/swdhcp82.html)

[Önceki lab](day-49-port-security.md) · [Lab kataloğu](../../README.md) · [Sonraki lab: Dynamic ARP Inspection](day-51-dynamic-arp-inspection.md)

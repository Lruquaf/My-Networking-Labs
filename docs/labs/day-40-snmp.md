# Day 40 — SNMP Community'leri, Get ve Set

Bu labda R1'de biri salt okunur, biri okuma/yazma yetkili iki SNMPv2c community tanımladım. PC1'deki MIB Browser'ı bir NMS gibi kullanıp SNMP Get mesajlarıyla R1'in çalışma süresini, hostname'ini ve arayüzlerini sorguladım. Son olarak SNMP Set ile R1'in hostname'ini CLI'a girmeden değiştirdim; son dosyada R1'in adı `ROUTER`.

| Alan | Açıklama |
| --- | --- |
| Lab dosyası | [Day 40 Lab - SNMP.pkt](../../labs/Day%2040%20Lab%20-%20SNMP.pkt) |
| Konu | SNMP manager/agent, community string, Get ve Set, MIB/OID |
| Ortam | Cisco Packet Tracer 9.0.1 (SNMP desteği sınırlı) |
| Cihazlar | Bir Cisco 2911, bir 2960-24TT ve bir PC |
| Ağ | `192.168.1.0/24` — R1 `.254`, PC1 `.1` |

## Topoloji

![Day 40 — PC1 MIB Browser ve R1 SNMP agent](../assets/day-40-topology.svg)

| Birinci uç | İkinci uç | Kablo |
| --- | --- | --- |
| R1 G0/0 (`192.168.1.254/24`) | SW1 G0/1 | Straight-through |
| SW1 F0/1 | PC1 F0 (`192.168.1.1/24`) | Straight-through |

## SNMP rolleri

| Rol | Bu labda | Görevi |
| --- | --- | --- |
| Manager (NMS) | PC1 MIB Browser | Get/Set isteklerini gönderir |
| Agent | R1 | İsteklere yanıt verir, MIB değerlerini tutar |
| MIB | R1'deki nesne ağacı | Her bilgi bir OID ile adreslenir |

Get ve Set istekleri agent'ın UDP 161 portuna gidiyor. Agent'ın kendiliğinden gönderdiği Trap/Inform mesajları ise manager'ın UDP 162 portunu kullanıyor; bu labda trap yapılandırmadım.

## 1. adım: Community'ler

```text
snmp-server community Cisco1 RO
snmp-server community Cisco2 RW
```

SNMPv1/v2c'de community string bir parola gibi çalışıyor. İsteği yapan taraf doğru community'yi göndermezse agent yanıt vermiyor. `RO` community'si yalnızca Get, `RW` community'si Get ve Set yapabiliyor.

Community string'ler ağda şifrelenmeden, düz metin olarak taşınıyor. Paketleri görebilen biri RW community'sini öğrenirse cihazın ayarlarını değiştirebilir. Gerçek ağlarda kimlik doğrulama ve şifreleme sunan SNMPv3 tercih edilmeli; en azından community'lere erişim ACL'i bağlanmalı.

## 2. adım: SNMP Get ile sorgular

MIB Browser'da R1'in adresini (`192.168.1.254`) ve okuma için `Cisco1` community'sini girdim. Görevdeki sorular ve karşılık gelen MIB nesneleri:

| Soru | MIB nesnesi | OID |
| --- | --- | --- |
| R1 ne kadar süredir çalışıyor? | `sysUpTime` | `1.3.6.1.2.1.1.3` |
| R1'in hostname'i ne? | `sysName` | `1.3.6.1.2.1.1.5` |
| R1'in kaç arayüzü var? | `ifNumber` | `1.3.6.1.2.1.2.1` |
| Bu arayüzler hangileri? | `ifDescr` (ifTable) | `1.3.6.1.2.1.2.2.1.2` |

`sysUpTime` saniyenin yüzde biri (timeticks) cinsinden dönüyor. `ifDescr` tablosu her arayüz için bir satır içeriyor; bir 2911'de üç GigabitEthernet arayüzünün yanında, varsa VLAN veya Null gibi mantıksal arayüzler de bu listede görünebiliyor. Bu yüzden `ifNumber` değeri fiziksel port sayısından büyük olabilir.

`system` grubunun diğer nesneleri (`sysDescr` ile IOS sürümü, `sysContact`, `sysLocation`) de aynı yöntemle okunabiliyor.

MIB Browser çıktıları dosyada saklanmadığından sorguların sayısal sonuçlarını burada yazmadım.

## 3. adım: SNMP Set ile hostname değiştirme

`sysName` nesnesine `Cisco2` (RW) community'siyle Set mesajı gönderip değeri `ROUTER` yaptım.

Bunun etkisi konfigürasyonda görülüyor:

| Konfigürasyon | Hostname |
| --- | --- |
| startup-config | `R1` |
| running-config | `ROUTER` |

Komut geçmişinde `hostname` komutu yok. Değişiklik tamamen SNMP Set üzerinden yapılmış. SNMP ile yapılan değişiklik de running-config'e yazılıyor ve kaydedilmeden startup-config'e geçmiyor. R1 yeniden başlatılırsa adı tekrar `R1` olur.

Set'in `Cisco1` (RO) ile denenmesi başarısız olur; agent yazma isteğini RO community'si için reddeder. Bu, iki community'yi ayırmanın amacını gösteren basit bir test.

## Packet Tracer'ın sınırları

Görev notunun da belirttiği gibi Packet Tracer'da SNMP desteği çok sınırlı. Trap, SNMPv3 ve gelişmiş MIB'ler beklendiği gibi çalışmıyor. Bu labı SNMP'nin temel Get/Set mantığını ve community yetkilerini görmek için kullandım.

## Kontroller

```text
show running-config | include snmp|hostname
show snmp community
show snmp
```

## Kalıcılık

R1'in startup-config'inde community'ler yok ve hostname hâlâ `R1`. SNMP Set'in kalıcı olması isteniyorsa `copy running-config startup-config` gerekiyor. Lab amacıyla yapılan bir değişiklikse kaydetmeden bırakmak da bilinçli bir tercih olabilir.

## Öğrendiklerim

- SNMP manager, agent ve MIB rollerini ayırdım.
- RO ve RW community'lerinin farklı yetkiler verdiğini uyguladım.
- `sysUpTime`, `sysName`, `ifNumber` ve `ifDescr` nesnelerini Get ile sorguladım.
- SNMP Set ile CLI kullanmadan cihaz konfigürasyonunu değiştirdim.
- SNMP ile yapılan değişikliğin de running-config'e yazıldığını ve kaydedilmesi gerektiğini gördüm.
- SNMPv2c community'lerinin düz metin taşındığını ve SNMPv3'ün neden tercih edildiğini değerlendirdim.

## Sonuç

R1'de RO/RW community'lerini tanımladım, MIB Browser ile Get sorguları yaptım ve SNMP Set ile hostname'i `ROUTER` olarak değiştirdim. Get sorgularının sonuçları dosyada yok. Community'lerin ve yeni hostname'in kalıcı olması için konfigürasyonun kaydedilmesi açık kalan adım.

## Kaynaklar

- [RFC 3416 — SNMPv2 Protocol Operations](https://www.rfc-editor.org/rfc/rfc3416.html)
- [RFC 3418 — MIB for SNMP (system group)](https://www.rfc-editor.org/rfc/rfc3418.html)

[Önceki lab](day-39-dhcp.md) · [Lab kataloğu](../../README.md) · [Sonraki lab: Syslog](day-41-syslog.md)

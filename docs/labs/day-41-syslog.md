# Day 41 — Syslog: Console, VTY, Buffer ve Syslog Sunucusu

Bu labda R1'in log mesajlarını dört farklı hedefte inceledim: console hattı, Telnet ile bağlanılan VTY hattı, router'ın kendi belleğindeki buffer ve harici bir syslog sunucusu. Bir arayüzü kapatıp açarak mesaj ürettim, mesajların severity seviyesini okudum ve log zaman damgalarını açtım. VTY oturumunda mesajların neden görünmediğini `terminal monitor` ile çözdüm.

| Alan | Açıklama |
| --- | --- |
| Lab dosyası | [Day 41 Lab - Syslog.pkt](../../labs/Day%2041%20Lab%20-%20Syslog.pkt) |
| Konu | Syslog mesaj formatı, severity seviyeleri, logging hedefleri, `terminal monitor` |
| Ortam | Cisco Packet Tracer 9.0.1 |
| Cihazlar | Bir Cisco 2911, bir 2960-24TT, iki PC ve bir server |
| Ağ | `192.168.1.0/24` — R1 `.1`, PC1 `.12`, SRV1 `.100` |
| Erişim | Console (PC2) ve Telnet (PC1); yerel kullanıcı ile `login local` |

## Topoloji

![Day 41 — Console, Telnet ve syslog sunucusu](../assets/day-41-topology.svg)

| Birinci uç | İkinci uç | Kablo | Amaç |
| --- | --- | --- | --- |
| PC2 RS-232 | R1 Console | Rollover | Out-of-band console erişimi |
| R1 G0/0 | SW1 G0/1 | Straight-through | LAN |
| SW1 F0/1 | PC1 | Straight-through | Telnet client |
| SW1 F0/2 | SRV1 | Straight-through | Syslog sunucusu |

R1'de görevde verilen yerel kullanıcı ve enable parolası hazır geliyordu. Console ve VTY hatlarında `login local`, VTY'de `transport input telnet` tanımlı. Parolalar `enable password` ve `password 0` ile düz metin saklanıyor; gerçek bir cihazda `enable secret` ve `username ... secret` kullanılmalı.

## Syslog mesaj formatı ve severity

Arayüzü kapatıp açtığımda console'da beklenen mesajlar şu biçimde (dosyada ekran çıktısı saklanmıyor):

```text
%LINK-5-CHANGED: Interface GigabitEthernet0/0, changed state to administratively down
%LINEPROTO-5-UPDOWN: Line protocol on Interface GigabitEthernet0/0, changed state to down
%LINK-3-UPDOWN: Interface GigabitEthernet0/0, changed state to up
%LINEPROTO-5-UPDOWN: Line protocol on Interface GigabitEthernet0/0, changed state to up
```

Format `%FACILITY-SEVERITY-MNEMONIC: açıklama`. Görevin sorusunun cevabı: arayüzün yönetimsel olarak kapatılması ve line protocol mesajları **severity 5 (notification)**, arayüzün fiziksel olarak up olması mesajı **severity 3 (error)**.

| Seviye | Anahtar kelime | Anlamı |
| --- | --- | --- |
| 0 | emergencies | Sistem kullanılamaz |
| 1 | alerts | Hemen müdahale gerekli |
| 2 | critical | Kritik durum |
| 3 | errors | Hata durumu |
| 4 | warnings | Uyarı |
| 5 | notifications | Normal ama önemli durum |
| 6 | informational | Bilgilendirme |
| 7 | debugging | Debug mesajları |

Bir hedef için seviye belirlendiğinde o seviye ve daha önemli (sayıca küçük) bütün seviyeler gönderiliyor. `debugging` (7) seçmek, 0–7 arasındaki her şeyi göndermek anlamına geliyor.

## 1. adım: Console ve zaman damgası

Console üzerinden G0/0'ı kapatıp syslog mesajını gördükten sonra tekrar açtım. Ardından:

```text
service timestamps log datetime msec
```

Bu ayardan sonra arayüzü bir kez daha kapatıp açarak mesajların başına tarih, saat ve milisaniye eklendiğini kontrol ettim. Zaman damgası olmadan mesajın ne zaman oluştuğu yalnızca o anda ekrana bakan kişi tarafından bilinebiliyor. Doğru zaman damgası için cihaz saatinin de doğru olması gerekiyor; bu, Day 37'deki NTP'nin pratik karşılığı.

## 2. adım: Telnet ve VTY'de logging

PC1'den `telnet 192.168.1.1` ile R1'e bağlandım ve kullanılmayan G0/1 arayüzünü açtım. Console'da mesaj üretmesi gereken bu işlem VTY oturumunda hiçbir syslog mesajı göstermedi.

Görevin sorusunun cevabı: IOS, syslog mesajlarını varsayılan olarak yalnızca console hattına gösteriyor. VTY (ve AUX) hatlarına giden mesajlar `logging monitor` hedefi üzerinden gidiyor ve her oturumda ayrıca `terminal monitor` ile açılması gerekiyor. Packet Tracer'da `logging monitor` komutu yok ama varsayılan olarak etkin.

```text
R1# terminal monitor
```

Önce `terminal logging` yazmayı denedim; böyle bir komut yok. `terminal monitor` sonrası G0/1'i kapatıp açtığımda mesajlar Telnet oturumunda göründü. `terminal monitor` yalnızca o oturum için geçerli ve konfigürasyona yazılmıyor; Telnet bağlantısı kapandığında ayar da kayboluyor.

G0/1'e kablo bağlı olmadığı için `no shutdown` sonrası arayüz up olmuyor; yine de durum değişikliği log mesajı üretiyor.

## 3. adım: Buffer

```text
logging buffered 8192
```

Buffer, mesajları router'ın RAM'inde saklıyor ve `show logging` ile sonradan okunabiliyor. Bu, oturum açık değilken oluşan mesajları görmenin yolu. Buffer dolduğunda en eski mesajların üzerine yazılıyor; RAM'de olduğu için cihaz yeniden başlatılınca içerik siliniyor.

Son running-config'de `logging buffered` satırı görünmüyor. Packet Tracer 8192 baytı varsayılan değer olarak kabul edip satırı göstermiyor olabilir. Buffer boyutunu ve seviyesini `show logging` çıktısının başındaki "Buffer logging" satırından doğrulamak gerekiyor.

## 4. adım: Syslog sunucusu

```text
logging host 192.168.1.100
logging trap debugging
```

IOS `logging host` komutunu konfigürasyonda kısa haliyle, `logging 192.168.1.100` olarak gösteriyor. `logging trap` sunucuya gönderilecek seviyeyi belirliyor; `debugging` ile bütün seviyeler gidiyor. SRV1'de Syslog servisi açık.

Syslog mesajları sunucuya UDP 514 üzerinden gönderiliyor. UDP olduğu için teslim garantisi yok; ağda bir sorun olduğunda tam da o sırada oluşan mesajlar kaybolabiliyor. Bu yüzden sunucuya ek olarak yerel buffer da tutmak mantıklı.

Komut geçmişinde sunucu ayarından sonra G0/1'i bir kez daha kapatıp açtığımı görüyorum. Bu mesajların SRV1'in Services → Syslog ekranında görünmesi bekleniyor; ekran içeriği dosyada saklanmadığından kayıt sayısını yazmadım.

## Hedeflerin karşılaştırması

| Hedef | Komut | Kalıcı mı? | Kim görür? |
| --- | --- | --- | --- |
| Console | `logging console` (varsayılan) | Hayır, ekrana yazılır | Console'a bağlı kişi |
| VTY | `logging monitor` + `terminal monitor` | Hayır | `terminal monitor` açmış Telnet/SSH oturumu |
| Buffer | `logging buffered` | Yeniden başlatmaya kadar | `show logging` çalıştıran herkes |
| Sunucu | `logging host` + `logging trap` | Sunucuda saklanır | Merkezi log sistemi |

## Kontroller

```text
show logging
show running-config | include logging|timestamps
```

## Kalıcılık

R1'in startup-config'inde `no service timestamps log datetime msec` duruyor; zaman damgası ayarı ve syslog sunucusu satırları yalnızca running-config'de. SW1'in startup-config'i running-config ile aynı. R1'de `copy running-config startup-config` gerekiyor.

## Öğrendiklerim

- Syslog mesaj formatını ve facility/severity/mnemonic parçalarını okudum.
- Sekiz severity seviyesini ve bir seviyenin daha önemli bütün seviyeleri kapsadığını öğrendim.
- Zaman damgası olmayan log mesajının değerinin düştüğünü ve NTP ile bağlantısını gördüm.
- VTY oturumlarında mesajların görünmesi için `terminal monitor` gerektiğini uyguladım.
- Buffer ve harici sunucunun farklı ihtiyaçlara cevap verdiğini karşılaştırdım.
- Syslog'un UDP 514 kullandığını ve bunun teslim garantisi açısından anlamını değerlendirdim.

## Sonuç

R1'de log mesajlarını console, VTY, buffer ve SRV1 üzerinde inceledim. Zaman damgalarını açtım, Telnet oturumunda `terminal monitor` ile mesajları görünür yaptım ve debugging seviyesinde sunucuya gönderimi etkinleştirdim. Buffer boyutunun `show logging` ile doğrulanması, sunucudaki kayıtların kontrolü ve R1 konfigürasyonunun kaydedilmesi açık kalan adımlar.

## Kaynaklar

- [RFC 5424 — The Syslog Protocol](https://www.rfc-editor.org/rfc/rfc5424.html)
- [Cisco — System Message Logging](https://www.cisco.com/c/en/us/td/docs/routers/access/wireless/software/guide/SysMsgLogging.html)

[Önceki lab](day-40-snmp.md) · [Lab kataloğu](../../README.md) · [Sonraki lab: SSH](day-42-ssh.md)

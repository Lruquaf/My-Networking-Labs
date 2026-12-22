# Day 43 — TFTP ve FTP ile IOS Yükseltme

Bu labda iki router'ın IOS imajını bir sunucudan indirip yükselttim. R1'de dosyayı TFTP, R2'de FTP ile aldım. Her iki router'da yeni imajı `boot system` ile açılış imajı yaptım, konfigürasyonu kaydedip yeniden başlattım, yeni sürümle açıldığını kontrol ettim ve eski imajı flash'tan sildim.

| Alan | Açıklama |
| --- | --- |
| Lab dosyası | [Day 43 Lab - FTP & TFTP.pkt](../../labs/Day%2043%20Lab%20-%20FTP%20%26%20TFTP.pkt) |
| Konu | TFTP ve FTP ile dosya aktarımı, `boot system`, IOS yükseltme, flash yönetimi |
| Ortam | Cisco Packet Tracer 9.0.1 |
| Cihazlar | İki Cisco 2911, bir 2960-24TT ve bir server |
| Sunucu | SRV1 — `10.0.0.1/24`, TFTP ve FTP servisleri açık |
| Yeni imaj | `c2900-universalk9-mz.SPA.155-3.M4a.bin` |
| Eski imaj | `c2900-universalk9-mz.SPA.151-4.M4.bin` |

## Topoloji

![Day 43 — SRV1'den R1'e TFTP, R2'ye FTP](../assets/day-43-topology.svg)

| Birinci uç | İkinci uç | Kablo | Ağ |
| --- | --- | --- | --- |
| SRV1 F0 | SW1 F0/1 | Straight-through | `10.0.0.0/24` |
| SW1 G0/1 | R1 G0/1 | Straight-through | `10.0.0.0/24` |
| R1 G0/0 | R2 G0/0 | Crossover | `192.168.12.0/30` |

## 1. adım: Adresleme ve yönlendirme

| Cihaz / arayüz | IPv4 |
| --- | --- |
| SRV1 | `10.0.0.1/24`, gateway `10.0.0.254` |
| R1 G0/1 | `10.0.0.254/24` |
| R1 G0/0 | `192.168.12.1/30` |
| R2 G0/0 | `192.168.12.2/30` |

```text
R2(config)# ip route 10.0.0.0 255.255.255.0 192.168.12.1
```

R1'in iki ağı da doğrudan bağlı olduğu için ek rotaya ihtiyacı yok. R2'nin SRV1'e ulaşabilmesi için `10.0.0.0/24`'e tek bir statik rota yeterli; SRV1'in dönüş trafiği default gateway olarak R1'i kullanıyor. Arayüzleri adres verdikten sonra `no shutdown` ile açtım ve `show ip interface brief` ile up/up olduklarını kontrol ettim.

## 2–3. adım: R1'de TFTP ile yükseltme

```text
R1# show version
R1# copy tftp: flash:
  Address or name of remote host? 10.0.0.1
  Source filename? c2900-universalk9-mz.SPA.155-3.M4a.bin
  Destination filename? [enter]
R1# show flash:
R1(config)# boot system flash c2900-universalk9-mz.SPA.155-3.M4a.bin
R1# write
R1# reload
R1# show version
R1# delete flash:
  Delete filename? c2900-universalk9-mz.SPA.151-4.M4.bin
R1# show flash:
```

Adımların mantığı:

| Adım | Neden? |
| --- | --- |
| `show version` önce | Mevcut sürümü ve açılış imajını görmek |
| `copy tftp: flash:` | Yeni imajı flash'a indirmek |
| `show flash:` | Dosyanın tam boyutla geldiğini ve yer olduğunu doğrulamak |
| `boot system flash ...` | Router'ın bir sonraki açılışta hangi imajı yükleyeceğini belirtmek |
| `write` | `boot system` satırını startup-config'e kaydetmek |
| `reload` | Yeni imajla açılmak |
| `show version` sonra | Yeni imajın yüklendiğini doğrulamak |
| `delete flash:` | Artık kullanılmayan eski imajı silip yer açmak |

`boot system` satırı kaydedilmeden yeniden başlatılsaydı router startup-config'te bu satırı bulamaz ve flash'taki ilk geçerli imajı, muhtemelen eski sürümü, yüklerdi. Eski imajı yeni imajla açıldığını doğrulamadan silmemek de önemli: yeni imaj bozuksa geri dönülecek bir dosya kalmaz.

TFTP kimlik doğrulaması yapmıyor ve UDP 69 kullanıyor. Kullanıcı adı/parola sorulmadan dosya aktarılıyor.

## 4–5. adım: R2'de FTP ile yükseltme

```text
R2(config)# ip ftp username jeremy
R2(config)# ip ftp password <parola>
R2# copy ftp: flash:
  Address or name of remote host? 10.0.0.1
  Source filename? c2900-universalk9-mz.SPA.155-3.M4a.bin
R2(config)# boot system flash c2900-universalk9-mz.SPA.155-3.M4a.bin
R2# write
R2# reload
R2# show version
R2# delete flash:c2900-universalk9-mz.SPA.151-4.M4.bin
```

FTP kimlik doğrulaması istiyor. SRV1'de `jeremy` kullanıcısı tanımlı ve okuma/yazma/silme/listeleme yetkilerine sahip. IOS'ta `ip ftp username` ve `ip ftp password` router'ın FTP client olarak kullanacağı bilgileri belirliyor. FTP TCP kullanıyor: kontrol bağlantısı TCP 21, veri bağlantısı ayrı bir TCP bağlantısı.

Komut geçmişinde iki küçük düzeltme var:

- `ip ftp username jeremy password ...` ile ikisini tek satırda girmeyi denedim; IOS'ta bunlar ayrı komutlar. Yalnızca kullanıcı adı kaydedildi, parolayı ikinci komutla ekledim.
- `delete flash: c2900-...` yazdığımda iki nokta üst üste ile dosya adı arasındaki boşluk yüzünden IOS dosya adını ayrı bir parametre olarak gördü. Boşluksuz `flash:c2900-...` ile sildim.

Görev notu FTP aktarımının yaklaşık bir dakika sürebileceğini belirtiyor. Komut geçmişinde `copy ftp: flash:` ile bir sonraki komut arasında yaklaşık altı dakika var.

`ip ftp password` parolayı running-config'de düz metin olarak saklıyor. Gerçek ortamda bunun yerine aktarım sırasında `copy ftp://kullanıcı@sunucu/dosya flash:` biçiminde girip parolayı konfigürasyona yazmamak daha güvenli.

## Son durum

| Router | Flash'ta kalan imaj | `boot system` | Kayıtlı mı? |
| --- | --- | --- | --- |
| R1 | Yalnızca `...155-3.M4a.bin` | Yeni imaj | Evet (`write`) |
| R2 | Yalnızca `...155-3.M4a.bin` | Yeni imaj | Evet (`write`) |

Kaydedilmiş dosyada iki router'ın flash'ında da yalnızca yeni imaj var; eski `151-4.M4` imajı silinmiş. Yeni sürümle açılan router'ların running-config'inde ayrıca `license boot module c2900 technology-package FoundationSuiteK9` satırı ve farklı bir `version` satırı görünüyor; bunlar yeni imajın kendi varsayılanları. Startup-config, yeniden başlatmadan önce eski imajla yazıldığı için bu iki satır orada eski haliyle duruyor.

## TFTP ve FTP karşılaştırması

| Özellik | TFTP | FTP |
| --- | --- | --- |
| Taşıma | UDP 69 | TCP 21 (kontrol) + ayrı veri bağlantısı |
| Kimlik doğrulama | Yok | Kullanıcı adı / parola |
| Dizin listeleme, silme | Yok | Var |
| Güvenilirlik | Uygulama katmanında basit onay | TCP |
| Şifreleme | Yok | Yok (SFTP/FTPS gerekir) |

## Kontroller

```text
show version
show flash:
show running-config | include boot|ftp
show startup-config | include boot
```

## Öğrendiklerim

- IOS imajını TFTP ve FTP ile flash'a indirdim.
- `boot system` ile açılış imajını belirledim ve bu satırın kaydedilmeden etkisiz kalacağını gördüm.
- Yeni imajla açılışı doğrulamadan eski imajı silmemenin nedenini değerlendirdim.
- IOS'ta FTP kullanıcı adı ve parolasının ayrı komutlarla girildiğini öğrendim.
- `flash:` ile dosya adı arasındaki boşluğun komutu değiştirdiğini fark ettim.
- TFTP'nin kimlik doğrulamasız, FTP'nin ise kullanıcı tabanlı olduğunu karşılaştırdım.

## Sonuç

İki router'ı TFTP ve FTP ile yeni IOS sürümüne yükselttim, açılış imajlarını kaydedip yeniden başlattım ve eski imajları flash'tan sildim. Bu labda konfigürasyonlar yeniden başlatmadan önce kaydedildi. Yeniden başlatmadan sonra oluşan yeni lisans/sürüm satırlarının da kaydedilmesi isteğe bağlı bir son adım.

## Kaynaklar

- [RFC 1350 — The TFTP Protocol (Revision 2)](https://www.rfc-editor.org/rfc/rfc1350.html)
- [RFC 959 — File Transfer Protocol](https://www.rfc-editor.org/rfc/rfc959.html)

[Önceki lab](day-42-ssh.md) · [Lab kataloğu](../../README.md) · [Sonraki lab: Static NAT](day-44-static-nat.md)

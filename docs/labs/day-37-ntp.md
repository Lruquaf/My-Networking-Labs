# Day 37 — NTP Hiyerarşisi, Saat Dilimi ve Kimlik Doğrulama

Bu labda üç router'ın saatini önce elle ayarladım, saat dilimini tanımladım ve ardından NTP ile senkronize ettim. R1'i internetteki `1.1.1.1` sunucusuna bağladım ve iç ağdaki R2/R3 için stratum 8 NTP master yaptım. R2 ve R3'ün R1'e MD5 kimlik doğrulamasıyla senkronize olmasını istedim. Son dosyada R3'ün sunucu tanımında anahtarın, R1'de ise donanım saatini güncelleme ayarının eksik kaldığını tespit ettim.

| Alan | Açıklama |
| --- | --- |
| Lab dosyası | [Day 37 Lab - NTP.pkt](../../labs/Day%2037%20Lab%20-%20NTP.pkt) |
| Konu | Software clock, saat dilimi, NTP client/server, stratum, NTP authentication |
| Ortam | Cisco Packet Tracer 9.0.1 |
| Cihazlar | Dört Cisco 2911 (biri INTERNET rolünde) ve bir server |
| Dış NTP sunucusu | SRV1 — `1.1.1.1/24` |
| Yönlendirme | R1'de default route, tüm router'larda OSPF area 0 (hazır geldi) |

## Topoloji

![Day 37 — NTP sunucusu, R1 master ve iç router'lar](../assets/day-37-topology.svg)

| Birinci uç | İkinci uç | Ağ |
| --- | --- | --- |
| SRV1 F0 | INTERNET G0/1 | `1.1.1.0/24` |
| INTERNET G0/0 | R1 G0/0 | `203.0.113.0/30` |
| R1 G0/1 | R2 G0/0 | `192.168.12.0/30` |
| R1 G0/2 | R3 G0/0 | `192.168.13.0/30` |
| R2 G0/1 | R3 G0/1 | `192.168.23.0/30` |

Bütün bağlantılar crossover. INTERNET router'ı SRV1'in gateway'i (`1.1.1.2`) ve R1'e geri dönmek için `0.0.0.0/0 → 203.0.113.1` default rotası var.

## 1. adım: Software clock

```text
R1# clock set 12:00:00 Dec 30 2026
R2# clock set 12:00:00 Dec 30 2026
R3# clock set 12:00:00 Dec 30 2026
```

`clock set` bir konfigürasyon komutu değil, privileged EXEC komutu; running-config'de görünmüyor. R2'de önce `set clock ...` yazmayı denedim; IOS bunu `setup` komutunun kısaltması olarak yorumladı. Doğru sözdizimi `clock set`.

Görev tarihi **Dec 30 2020** olarak istiyordu; ben yıl olarak 2026 girdim. NTP senkronizasyonu kurulduktan sonra elle verilen saat zaten sunucudan gelen saatle değişeceği için bu fark sonucu etkilemiyor. Ancak görevin ilk adımı tam olarak istenen değerle yapılmamış.

## 2. adım: Saat dilimi

Üç router'da:

```text
clock timezone TUR 2
```

Burada bir hata var. Türkiye 2016'dan bu yana yaz/kış saati uygulamadan sürekli **UTC+3** kullanıyor. `+2` değeri eski kış saatine karşılık geliyor. Doğru ayar:

```text
no clock timezone TUR 2
clock timezone TRT 3
```

Saat dilimi adı (`TUR`, `TRT`) yalnızca gösterim için kullanılan bir etiket; asıl belirleyici UTC'ye göre fark. NTP her zaman UTC taşıdığı için yanlış saat dilimi senkronizasyonu bozmuyor, ama `show clock` çıktısını ve log zaman damgalarını bir saat geri gösteriyor.

## 3. adım: R1'i `1.1.1.1`'e senkronize etme

```text
R1(config)# ntp server 1.1.1.1
```

SRV1'de NTP servisi kimlik doğrulama olmadan açık. Görevin soruları:

| Soru | Cevap |
| --- | --- |
| `1.1.1.1` hangi stratum? | Referans saat olarak davrandığı için stratum 1 olması beklenir |
| R1 hangi stratum? | Stratum 1 sunucuya senkronize olduğunda bir fazlası, stratum 2 |

Stratum, referans saate olan atlama sayısı. Bir NTP client senkronize olduğu sunucunun stratum değerinin bir fazlasını alır. Bu değerleri `show ntp status` ve `show ntp associations` ile doğrulamak gerekiyor; çıktılar dosyada saklanmadığından tabloyu beklenen değerlerle yazdım.

## 4. adım: R1 master, R2/R3 kimlik doğrulamalı client

R1:

```text
ntp master 8
ntp authenticate
ntp authentication-key 1 md5 <anahtar>
ntp trusted-key 1
```

`ntp master 8` running-config'de yalnızca `ntp master` olarak görünüyor, çünkü varsayılan stratum zaten 8. Bu ayar R1'in kendi saatini yetkili kaynak olarak sunmasını sağlıyor. R1 `1.1.1.1`'e senkronize olduğu sürece client'lara stratum 2 olarak hizmet veriyor. Dış sunucuya ulaşamazsa kendi saatini stratum 8 olarak sunuyor.

R2:

```text
ntp authenticate
ntp authentication-key 1 md5 <anahtar>
ntp trusted-key 1
ntp server 192.168.12.1 key 1
```

R3:

```text
ntp authenticate
ntp authentication-key 1 md5 <anahtar>
ntp trusted-key 1
ntp server 192.168.13.1
```

Kimlik doğrulamanın üç parçası var:

| Komut | İşlev |
| --- | --- |
| `ntp authenticate` | Kimlik doğrulamayı açar; client yalnızca doğrulanmış kaynağa senkronize olur |
| `ntp authentication-key 1 md5 ...` | Anahtar numarası 1 için paylaşılan MD5 anahtarını tanımlar |
| `ntp trusted-key 1` | Anahtar 1'i güvenilir olarak işaretler |
| `ntp server ... key 1` | Bu sunucuyla iletişimde anahtar 1'i kullanır |

Anahtar running-config'de `7` tipiyle saklanıyor. Type 7 kolayca geri çözülebilen bir gizleme yöntemi; gerçek bir anahtarı korumak için yeterli değil. Bu raporda anahtarın kendisini yazmadım.

### Komut geçmişinden düzeltmeler

- R2 ve R3'te ilk denemede `ntp server 192.168.12.1 1` yazdım. IOS sondaki `1`'i anahtar olarak değil, geçersiz bir parametre olarak gördü ve sunucuyu anahtarsız ekledi. Doğrusu `key 1`.
- R3'te sunucu olarak önce R1'in R2'ye bakan adresini (`192.168.12.1`) kullandım. OSPF sayesinde erişilebilir olsa da R3'ün R1'e doğrudan bağlı adresi `192.168.13.1`. Packet Tracer'da `ntp source` olmadığı için görev R1'in fiziksel arayüz adreslerini kullanmamı istiyordu. Sunucuyu `192.168.13.1` olarak değiştirdim.

### Bulgu: R3'te `key 1` eksik

R3'ü `192.168.13.1`'e yeniden yönlendirirken sunucu satırını `key 1` olmadan girdim:

```text
ntp server 192.168.13.1
```

R3'te `ntp authenticate` açık olduğu için bu sunucudan gelen zamanı doğrulanmamış kabul edip senkronize olmayabilir. Görev de R3'ün kimlik doğrulamayla senkronize olmasını istiyordu. Düzeltme:

```text
R3(config)# ntp server 192.168.13.1 key 1
```

### R1'deki `ntp authenticate` hakkında not

R1, R2 ve R3'e kimlik doğrulamalı yanıt verebilmek için anahtara ve `trusted-key`'e ihtiyaç duyuyor. `ntp authenticate` ise R1'in **kendisinin** client olarak yalnızca doğrulanmış kaynaklara senkronize olmasını şart koşuyor. `1.1.1.1` anahtarsız tanımlı olduğundan gerçek IOS'ta bu ayar R1'in dış sunucuyla senkronizasyonunu engelleyebilir. O durumda R1 kendi saatini stratum 8 master olarak sunmaya devam eder. R1'in dış senkronizasyonunu `show ntp associations` ile kontrol etmek gerekiyor.

## 5. adım: Donanım saatini güncelleme

```text
ntp update-calendar
```

Bu komut NTP ile senkronize edilen software clock'un, router kapanınca da korunan donanım takvimine (calendar) periyodik olarak yazılmasını sağlıyor. R2 ve R3'te var; **R1'de eksik**. Görev üç router'ı da kapsıyordu:

```text
R1(config)# ntp update-calendar
```

Packet Tracer'da calendar görüntülenemiyor; bu yüzden etkisini doğrudan gözlemleyemedim.

## Kontroller

```text
show clock detail
show ntp status
show ntp associations
show running-config | include ntp|clock
```

| Kontrol | Beklenen |
| --- | --- |
| R1 `show ntp associations` | `1.1.1.1` için senkronizasyon işareti (`*`) |
| R2/R3 `show ntp status` | `Clock is synchronized`, stratum R1'in bir fazlası |
| `show clock detail` | Saat kaynağının NTP olması |

Komut geçmişinde bu kontrollerin bazılarını çalıştırdığım görülüyor, ancak çıktıları dosyada yok. Senkronizasyonun gerçekleşip gerçekleşmediğini kesin olarak yazmıyorum.

## Kalıcılık

INTERNET router'ının startup-config'i running-config ile aynı. R1, R2 ve R3'te saat dilimi ve bütün NTP satırları yalnızca running-config'de duruyor. Düzeltmelerden sonra üç router'da da `copy running-config startup-config` gerekiyor.

## Öğrendiklerim

- `clock set` ile software clock'u ayarlamanın bir EXEC komutu olduğunu ve konfigürasyona yazılmadığını gördüm.
- Saat diliminin NTP'yi değil yalnızca yerel gösterimi etkilediğini öğrendim.
- Stratum'un referans saate olan uzaklığı gösterdiğini ve client'ın sunucunun bir fazlasını aldığını uyguladım.
- `ntp master` ile bir router'ı iç ağ için NTP kaynağı yaptım.
- NTP kimlik doğrulamasının dört parçasını (authenticate, key, trusted-key, server key) ayırdım.
- `key` anahtar kelimesinin unutulmasının hata yerine anahtarsız bir sunucu tanımı ürettiğini fark ettim.

## Sonuç

Üç router'da saati ve saat dilimini ayarladım. R1'i dış NTP sunucusuna bağlayıp stratum 8 master yaptım, R2'yi R1'e kimlik doğrulamalı olarak senkronize ettim. Saat diliminin UTC+3'e düzeltilmesi, R3 sunucu satırına `key 1` eklenmesi, R1'e `ntp update-calendar` eklenmesi, senkronizasyonun doğrulanması ve ayarların kaydedilmesi açık kalan adımlar.

## Kaynaklar

- [Cisco — Basic System Management: NTP](https://www.cisco.com/c/en/us/td/docs/ios-xml/ios/bsm/configuration/15-mt/bsm-15-mt-book/bsm-time-calendar-set.html)
- [RFC 5905 — Network Time Protocol Version 4](https://www.rfc-editor.org/rfc/rfc5905.html)

[Önceki lab](day-36-cdp-lldp.md) · [Lab kataloğu](../../README.md) · [Sonraki lab: DNS](day-38-dns.md)

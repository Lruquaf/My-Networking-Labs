# Day 36 — CDP ile Keşif ve LLDP'ye Geçiş

Bu labda önce CDP komşu bilgilerini kullanarak topolojideki eksik IP adreslerini ve arayüz numaralarını buldum. Ardından PC'lere bakan switch portlarında CDP'yi kapattım, CDP'yi bütün cihazlarda global olarak devre dışı bıraktım ve yerine LLDP'yi açtım. LLDP'nin gönderme/alma işlevini yalnızca başka bir ağ cihazına bağlı arayüzlerde etkinleştirdim.

| Alan | Açıklama |
| --- | --- |
| Lab dosyası | [Day 36 Lab - CDP & LLDP.pkt](../../labs/Day%2036%20Lab%20-%20CDP%20%26%20LLDP.pkt) |
| Konu | CDP komşu keşfi, CDP'yi arayüz ve global düzeyde kapatma, LLDP |
| Ortam | Cisco Packet Tracer 9.0.1 |
| Cihazlar | Üç Cisco 2911, üç 2960-24TT ve üç PC |
| Yönlendirme | EIGRP 1, `network 0.0.0.0` (hazır geldi) |

## Topoloji

![Day 36 — Üç router'lı üçgen ve LLDP'nin açık olduğu bağlantılar](../assets/day-36-topology.svg)

CDP ile bulduğum bağlantılar:

| Birinci uç | İkinci uç | Kablo | Ağ |
| --- | --- | --- | --- |
| R1 G0/1 | R2 G0/0 | Crossover | `10.0.12.0/30` |
| R1 G0/0 | R3 G0/1 | Crossover | `10.0.13.0/30` |
| R2 G0/2 | R3 G0/2 | Crossover | `10.0.23.0/30` |
| R1 G0/2 | SW1 G0/1 | Straight-through | `192.168.1.0/24` |
| R2 G0/1 | SW2 G0/2 | Straight-through | `192.168.2.0/24` |
| R3 G0/0 | SW3 G0/1 | Straight-through | `192.168.3.0/24` |
| SW1 F0/10 | PC1 | Straight-through | `192.168.1.0/24` |
| SW2 F0/1 | PC2 | Straight-through | `192.168.2.0/24` |
| SW3 F0/24 | PC3 | Straight-through | `192.168.3.0/24` |

Arayüz numaraları düzenli değil. Örneğin R1'in R3'e bakan arayüzü G0/0, LAN'ı ise G0/2. PC portları da her switch'te farklı (F0/10, F0/1, F0/24). Görev bunları tahmin etmeden, cihazlardan sorgulayarak bulmamı istiyordu.

## 1. adım: CDP ve diğer komutlarla keşif

| Cihaz / arayüz | IPv4 |
| --- | --- |
| R1 G0/0 | `10.0.13.1/30` |
| R1 G0/1 | `10.0.12.1/30` |
| R1 G0/2 | `192.168.1.254/24` |
| R2 G0/0 | `10.0.12.2/30` |
| R2 G0/1 | `192.168.2.254/24` |
| R2 G0/2 | `10.0.23.1/30` |
| R3 G0/0 | `192.168.3.254/24` |
| R3 G0/1 | `10.0.13.2/30` |
| R3 G0/2 | `10.0.23.2/30` |
| PC1 / PC2 / PC3 | `192.168.1.1`, `192.168.2.1`, `192.168.3.1` |

Kullandığım komutlar ve verdikleri bilgi:

| Komut | Ne gösteriyor? |
| --- | --- |
| `show cdp neighbors` | Komşu cihaz adı, yerel arayüz, platform ve komşunun arayüzü |
| `show cdp neighbors detail` | Yukarıdakilere ek olarak komşunun IP adresi ve IOS sürümü |
| `show ip interface brief` | Cihazın kendi arayüz adresleri ve durumları |
| `show interfaces status` | Switch'te hangi portların bağlı (connected) olduğu |

Switch'lerde `show cdp neighbors` yalnızca router'ı gösterdi; PC'ler CDP göndermiyor. PC'lerin bağlı olduğu portları `show interfaces status` çıktısındaki connected portlardan buldum. Router'larda `show cdp neighbors detail` ile komşu router'ların bağlantı adreslerini okudum.

## 2. adım: PC'ye bakan portlarda CDP'yi kapatma

```text
SW1(config)# interface FastEthernet0/10
SW1(config-if)# no cdp enable
SW2(config)# interface FastEthernet0/1
SW2(config-if)# no cdp enable
SW3(config)# interface FastEthernet0/24
SW3(config-if)# no cdp enable
```

Uç cihaz portundan CDP mesajı göndermek, o porta bağlanan herkese switch'in modelini, IOS sürümünü ve yönetim adresini açıklamak anlamına geliyor. Her değişiklikten sonra `show cdp interface <port>` ile o portta CDP'nin kapandığını kontrol ettim.

## 3. adım: CDP'yi global olarak kapatma

Altı cihazın hepsinde:

```text
no cdp run
```

SW1'de önce `disable cdp` yazmayı denedim; IOS'ta böyle bir komut yok. Doğrusu global `no cdp run`. Global olarak kapatıldıktan sonra 2. adımdaki arayüz ayarları işlevsiz kalıyor, ama konfigürasyonda duruyor. CDP ileride yeniden `cdp run` ile açılırsa PC portları kapalı kalmaya devam edecek.

## 4. adım: LLDP

LLDP, IEEE 802.1AB standardı; CDP'nin aksine üreticiden bağımsız. IOS'ta varsayılan olarak kapalı ve bu dosyada arayüzlerin Tx/Rx işlevleri de baştan kapatılmıştı (`no lldp transmit`, `no lldp receive`).

Router'larda:

```text
lldp run
interface range GigabitEthernet0/0 - 2
 lldp transmit
 lldp receive
```

Switch'lerde (SW2 için uplink G0/2, diğerleri için G0/1):

```text
lldp run
interface GigabitEthernet0/1
 lldp transmit
 lldp receive
```

| Cihaz | LLDP Tx/Rx açık arayüzler | Bağlı olduğu cihazlar |
| --- | --- | --- |
| R1 | G0/0, G0/1, G0/2 | R3, R2, SW1 |
| R2 | G0/0, G0/1, G0/2 | R1, SW2, R3 |
| R3 | G0/0, G0/1, G0/2 | SW3, R1, R2 |
| SW1 | G0/1 | R1 |
| SW2 | G0/2 | R2 |
| SW3 | G0/1 | R3 |

Router'ların üç arayüzü de başka bir ağ cihazına bağlı olduğu için hepsinde Tx/Rx açtım. Switch'lerde yalnızca router'a bakan uplink açık; PC portları ve boş portlar `no lldp transmit/receive` durumunda kalıyor.

LLDP'nin iki ayrı anahtarı var: `lldp run` global olarak protokolü çalıştırıyor, `lldp transmit/receive` arayüzde gönderme ve almayı belirliyor. Komşuluğun görünmesi için iki ucun da göndermesi ve alması gerekiyor. Her cihazda `show lldp neighbors` ile komşuların geldiğini kontrol ettim.

### Arayüz modunda girilen global komut

R1'de `lldp run`'ı yanlışlıkla `interface range` modundayken yazdım. Komut geçmişinde bir sonraki satırın `R1(config)#` isteminden geldiği görülüyor: IOS komutu arayüz modunda tanımayınca global moda çıkıp orada uyguladı. Ardından arayüz aralığına yeniden girip Tx/Rx ayarlarını yaptım. Son konfigürasyonda `lldp run` doğru şekilde global düzeyde.

## CDP ve LLDP karşılaştırması

| Özellik | CDP | LLDP |
| --- | --- | --- |
| Standart | Cisco'ya özgü | IEEE 802.1AB |
| IOS varsayılanı | Açık | Kapalı |
| Varsayılan gönderim aralığı | 60 saniye | 30 saniye |
| Varsayılan holdtime | 180 saniye | 120 saniye |
| Arayüz kontrolü | `cdp enable` (tek ayar) | `lldp transmit` ve `lldp receive` (ayrı) |

## Kontroller

```text
show cdp
show cdp interface FastEthernet0/10
show lldp
show lldp neighbors
show lldp neighbors detail
```

Komut geçmişinde her cihazda LLDP'yi açtıktan sonra `show lldp neighbors` çalıştırdığımı görüyorum. Komşu tabloları dosyaya kaydedilmediğinden komşu sayılarını sonuç olarak yazmadım. LLDP mesajları 30 saniyede bir gönderildiği için yeni açılan bir arayüzde komşunun görünmesi bu kadar sürebilir.

## Kalıcılık

Altı cihazın hiçbirinde değişiklikler kaydedilmemiş. Router'ların startup-config'inde CDP açık ve arayüzlerde `no lldp transmit/receive` duruyor. Switch'lerin startup-config'inde `no cdp run`, `lldp run` ve PC portlarındaki `no cdp enable` yok. Cihaz yeniden başlatılırsa CDP geri gelir ve LLDP kapanır. Her cihazda `copy running-config startup-config` gerekiyor.

## Öğrendiklerim

- CDP komşu bilgisiyle bilinmeyen arayüz numaralarını ve adresleri buldum.
- Uç cihazların CDP göndermediğini ve PC portlarını `show interfaces status` ile bulmak gerektiğini gördüm.
- CDP'yi arayüz düzeyinde (`no cdp enable`) ve global düzeyde (`no cdp run`) kapatmayı ayırdım.
- LLDP'nin global çalıştırma ve arayüzde Tx/Rx olmak üzere iki ayrı kontrolü olduğunu uyguladım.
- Arayüz modunda girilen global komutun IOS tarafından global modda uygulandığını fark ettim.
- Keşif protokollerini yalnızca ağ cihazlarına bakan bağlantılarda açık tutmanın güvenlik gerekçesini değerlendirdim.

## Sonuç

CDP ile topolojideki eksik adres ve arayüz bilgilerini çıkardım. PC portlarında ve ardından global olarak CDP'yi kapattım; LLDP'yi bütün cihazlarda açıp yalnızca ağ cihazları arasındaki bağlantılarda Tx/Rx'i etkinleştirdim. LLDP komşuluklarının kaydedilmiş çıktısı ve altı cihazın konfigürasyonlarının kaydı açık kalan adımlar.

## Kaynaklar

- [Cisco — Configuring LLDP and CDP](https://www.cisco.com/c/en/us/td/docs/switches/lan/catalyst2960/software/release/12-2_55_se/configuration/guide/scg_2960/swlldp.html)
- [IEEE 802.1AB — Station and Media Access Control Connectivity Discovery](https://standards.ieee.org/ieee/802.1AB/6047/)

[Önceki lab](day-35-extended-acls.md) · [Lab kataloğu](../../README.md) · [Sonraki lab: NTP](day-37-ntp.md)

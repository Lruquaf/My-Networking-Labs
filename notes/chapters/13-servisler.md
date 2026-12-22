# Ağ servisleri ve yönetim {#servisler}

Bir ağın paket taşıması yetmez; cihazların komşularını tanıması, saatlerinin doğru olması, isimlerin çözülmesi, adreslerin otomatik dağıtılması, olayların kaydedilmesi ve güvenli şekilde yönetilmesi gerekir. Bu bölüm CCNA'daki bu servisleri tek tek anlatıyor.

## CDP ve LLDP

CDP (Cisco) ve LLDP (IEEE 802.1AB) Layer 2 keşif protokolleridir: cihazlar **doğrudan bağlı** komşularına adlarını, modellerini, port bilgilerini ve yönetim adreslerini duyurur. IP yapılandırması olmadan da çalışırlar, çünkü mesajlar doğrudan Ethernet frame'i içinde gider ve router'lar tarafından iletilmez.

| | CDP | LLDP |
| --- | --- | --- |
| Standart | Cisco | IEEE |
| Varsayılan (Cisco) | Açık | Kapalı |
| Timer / holdtime | 60 / 180 sn | 30 / 120 sn |
| Global açma | `cdp run` | `lldp run` |
| Arayüzde | `cdp enable` | `lldp transmit`, `lldp receive` |

```text
show cdp neighbors
show cdp neighbors detail
show lldp neighbors
```

::: soru
CDP/LLDP ile OSPF komşuluğu arasındaki fark ne?
:::

CDP/LLDP yalnızca "karşımda kim var?" sorusunu cevaplar ve routing'e katılmaz. OSPF komşuluğu ise rota bilgisi alışverişi için kurulur ve IP gerektirir. CDP komşusu görünen bir router'la OSPF komşuluğu kurulmamış olabilir; tersi de mümkündür (aradaki switch CDP mesajını iletmez, OSPF Hello ise IP multicast olarak switch'ten geçer).

::: dikkat
CDP ve LLDP cihaz modeli, IOS sürümü ve IP adresi gibi bilgileri açık metin olarak yayar. Uç cihaz portlarında ve dış dünyaya bakan arayüzlerde kapatılmaları önerilir (`no cdp enable`). Day 36'da CDP'yi globalde kapatıp LLDP'yi yalnızca ağ cihazlarına bakan portlarda açtım.
:::

## NTP

Log'ların, sertifikaların ve kimlik doğrulama mekanizmalarının doğru çalışması için cihazların saatlerinin senkronize olması gerekir. NTP (UDP 123), saat kaynaklarını **stratum** ile hiyerarşik olarak düzenler: stratum 0 atomik saat veya GPS, stratum 1 ona doğrudan bağlı sunucu, her hop stratum'u bir artırır.

```text
clock timezone TRT 3
ntp server 216.239.35.0 prefer
ntp master 3                          ! dış kaynak yoksa kendini stratum 3 yap
ntp update-calendar                   ! donanım saatini de güncelle
ntp authentication-key 1 md5 <anahtar>
ntp authenticate
ntp trusted-key 1
ntp server 192.168.13.1 key 1
```

Bir cihaz aynı anda hem istemci hem sunucu olabilir: üst kaynağa senkronize olur, alttaki cihazlara saat verir. `ntp peer` simetrik bir ilişki kurar.

::: dikkat
Day 37'de `clock timezone TUR 2` yazmıştım; Türkiye için doğrusu `clock timezone TRT 3`. Ayrıca R3'te `ntp server 192.168.13.1` satırında `key 1` eksikti ve R1'de `ntp authenticate` açıkken kimlik doğrulamasız üst kaynakla senkronizasyon engellenebiliyordu. Authentication her iki uçta eşleşmeli.
:::

```text
show ntp status
show ntp associations
show clock detail
```

## DNS

DNS, `jeremysitlab.com` gibi isimleri IP adreslerine çevirir. İstemci sorguyu yapılandırılmış DNS sunucusuna gönderir (UDP 53); sunucu cevabı biliyorsa verir, bilmiyorsa kök, TLD ve yetkili sunuculara sorarak bulur ve önbelleğe alır.

| Kayıt | Anlamı |
| --- | --- |
| A | İsim → IPv4 |
| AAAA | İsim → IPv6 |
| CNAME | İsim → başka bir isim (takma ad) |
| MX | Alan adının e-posta sunucusu |
| NS | Alan adının yetkili DNS sunucusu |
| PTR | IP → isim (ters sorgu) |

::: soru
Default gateway DNS sunucusunu nereden biliyor? DNS sorgusunun hedef IP'si neden gateway değil?
:::

Gateway DNS sunucusunu bilmek zorunda değildir. DNS sunucusunun adresini **PC bilir**: elle girilmiştir veya DHCP ile gelmiştir. PC, DNS sorgusunun hedef IP'si olarak DNS sunucusunun adresini yazar. Sunucu başka bir subnet'teyse frame'in hedef MAC'i gateway olur; gateway paketi sıradan bir paket gibi yönlendirir. Gateway'in de DNS sunucusu olduğu durumlar (ev router'ları DNS proxy yapar) bir tasarım tercihidir, zorunluluk değildir.

Cisco router'da:

```text
ip domain lookup
ip name-server 8.8.8.8
ip domain-name example.local
ip dns server                       ! router'ı DNS sunucusu yap
ip host R2 10.0.12.2                ! statik kayıt
```

`no ip domain lookup`, yanlış yazılan komutların DNS sorgusu olarak bekletilmesini önler.

## DHCP

DHCP hostlara IP adresi, mask, gateway, DNS sunucusu ve başka seçenekleri otomatik verir. Dört mesajlık **DORA** süreci UDP 67 (sunucu) ve 68 (istemci) kullanır:

| Mesaj | Kaynak → hedef | Anlamı |
| --- | --- | --- |
| Discover | `0.0.0.0` → `255.255.255.255` | "DHCP sunucusu var mı?" |
| Offer | Sunucu → istemci | "Şu adresi önerebilirim" |
| Request | `0.0.0.0` → `255.255.255.255` | "Şu sunucunun önerisini istiyorum" |
| Ack | Sunucu → istemci | "Adres senin, şu süre için" |

Request'in de broadcast olması, teklif veren diğer sunuculara reddedildiklerini bildirmek içindir.

```text
ip dhcp excluded-address 192.168.1.1 192.168.1.10
ip dhcp pool LAN
 network 192.168.1.0 255.255.255.0
 default-router 192.168.1.1
 dns-server 8.8.8.8
 lease 0 12
!
interface GigabitEthernet0/1
 ip helper-address 10.0.0.100        ! DHCP relay
!
interface GigabitEthernet0/0
 ip address dhcp                     ! router'ı DHCP istemcisi yap
```

Broadcast'ler router'ı geçmez. Sunucu başka bir subnet'teyse istemciye bakan arayüzde **`ip helper-address`** ile router **DHCP relay** olur: broadcast'i alır, `giaddr` alanına kendi arayüz adresini yazar ve sunucuya unicast gönderir. Sunucu `giaddr`'a bakarak hangi havuzdan adres vereceğini seçer.

```text
show ip dhcp binding
show ip dhcp pool
show ip dhcp conflict
```

## SNMP

SNMP (UDP 161, trap için 162) ağ cihazlarının merkezi bir **NMS** tarafından izlenmesini ve yönetilmesini sağlar. Cihazdaki **agent**, değişkenleri **MIB** adı verilen ağaç yapısında tutar; her değişkenin bir **OID**'si vardır.

| Mesaj | Yön | Anlamı |
| --- | --- | --- |
| Get / GetNext / GetBulk | NMS → agent | Değer oku |
| Set | NMS → agent | Değer değiştir |
| Trap | Agent → NMS | Onaysız olay bildirimi |
| Inform | Agent → NMS | Onaylı olay bildirimi |

| Sürüm | Güvenlik |
| --- | --- |
| v1, v2c | Community string; açık metin |
| v3 | Kullanıcı tabanlı; authentication (auth) ve şifreleme (priv) |

```text
snmp-server community Cisco1 RO
snmp-server community Cisco2 RW
snmp-server host 192.168.1.100 version 2c Cisco1
snmp-server enable traps
```

Day 40'ta RW community ile SNMP Set kullanarak R1'in hostname'ini `ROUTER` olarak değiştirdim. Değişiklik running-config'e yazıldı ama startup-config'te hâlâ `R1` vardı: SNMP Set de kaydedilmesi gereken bir konfigürasyon değişikliğidir.

## Syslog

Cihazlar olayları syslog mesajlarıyla bildirir. Mesaj biçimi: `seq: zaman: %FACILITY-SEVERITY-MNEMONIC: açıklama`, örneğin `%LINK-3-UPDOWN: Interface GigabitEthernet0/1, changed state to up`.

| Seviye | Ad | Ezber |
| --- | --- | --- |
| 0 | Emergency | **E**very |
| 1 | Alert | **A**wesome |
| 2 | Critical | **C**isco |
| 3 | Error | **E**ngineer |
| 4 | Warning | **W**ill |
| 5 | Notification | **N**eed |
| 6 | Informational | **I**ce cream |
| 7 | Debugging | **D**aily |

Bir seviye yapılandırıldığında o seviye **ve daha önemli** (daha küçük numaralı) mesajlar kaydedilir.

```text
logging console warnings
logging monitor debugging          ! VTY oturumları için; ayrıca 'terminal monitor'
logging buffered 8192 informational
logging host 192.168.1.100
logging trap debugging
service timestamps log datetime msec
service sequence-numbers
line console 0
 logging synchronous
```

`logging synchronous`, log mesajlarının yazmakta olduğun komutu bölmesini engeller.

## SSH ve güvenli yönetim

Telnet (TCP 23) kullanıcı adı ve parola dahil her şeyi açık metin gönderir. SSH (TCP 22) oturumu şifreler.

```text
hostname SW1
ip domain-name example.local
crypto key generate rsa modulus 2048
ip ssh version 2
username admin secret <parola>
enable secret <parola>
line vty 0 15
 login local
 transport input ssh
 access-class 1 in
 exec-timeout 5 0
```

SSH için hostname ve domain-name gerekir, çünkü RSA anahtarının adı bunlardan oluşur. SSHv2 için en az 768 bitlik anahtar gerekir; 2048 önerilir. `service password-encryption` yalnızca zayıf tip 7 gizleme yapar; parolalar için `secret` (tip 5/8/9 hash) kullanılmalıdır.

::: dikkat
Day 42'de RSA anahtarı 2048 bit oluşturulmuştu ama `ip ssh version 2` yazılmamıştı; cihaz v1 ve v2'yi birlikte kabul ediyordu. Ayrıca SW2'nin hiç startup-config'i yoktu: yeniden başladığında tüm SSH yapılandırması kaybolurdu.
:::

## FTP ve TFTP

| | FTP | TFTP |
| --- | --- | --- |
| Transport | TCP 20 (veri), 21 (kontrol) | UDP 69 |
| Kimlik doğrulama | Kullanıcı adı / parola | Yok |
| Dizin listeleme, silme | Var | Yok; yalnızca dosya al/gönder |
| Güvenilirlik | TCP sağlar | TFTP kendi ACK'ini kullanır (lock-step) |

FTP iki bağlantı kullanır: kontrol bağlantısı (21) komutlar için, veri bağlantısı dosya aktarımı için. **Active** modda sunucu istemciye 20 numaralı porttan bağlanır; **passive** modda istemci sunucunun bildirdiği porta bağlanır (NAT ve güvenlik duvarı arkasında daha uygundur).

IOS imajını yükseltmek:

```text
ip ftp username <kullanıcı>
ip ftp password <parola>
copy ftp: flash:
show flash:
boot system flash c2900-universalk9-mz.SPA.155-3.M4a.bin
write memory
reload
delete flash:c2900-universalk9-mz.SPA.151-4.M4.bin   ! yeni sürüm doğrulandıktan sonra
```

Day 43'te R1'i TFTP, R2'yi FTP ile 15.5'e yükselttim: `boot system` satırını kaydettim, yeniden başlattım ve yeni sürümle açıldığını doğruladıktan **sonra** eski imajı flash'tan sildim. Yeni imaj bozuksa geri dönülecek dosya kalsın diye sıra önemli.

::: lab
[Day 36 — CDP & LLDP](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-36-cdp-lldp.md), [Day 37 — NTP](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-37-ntp.md), [Day 38 — DNS](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-38-dns.md), [Day 39 — DHCP](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-39-dhcp.md), [Day 40 — SNMP](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-40-snmp.md), [Day 41 — Syslog](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-41-syslog.md), [Day 42 — SSH](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-42-ssh.md), [Day 43 — FTP & TFTP](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-43-ftp-tftp.md).
:::

## Kendini sına

1. DHCP Request neden broadcast gönderilir?
2. `ip helper-address` hangi arayüzde yapılandırılır?
3. `logging console 4` hangi seviyeleri gösterir?
4. SNMPv2c ile v3 arasındaki temel güvenlik farkı nedir?
5. SSH için RSA anahtarı üretmeden önce hangi iki ayar gerekir?

::: cevap
1\) Teklif veren diğer sunuculara reddedildiklerini bildirmek ve istemcinin henüz adresi olmadığı için. 2) İstemcilerin bulunduğu LAN'a bakan arayüzde. 3) 0–4 (emergency'den warning'e). 4) v2c açık metin community kullanır; v3 kimlik doğrulama ve şifreleme sağlar. 5) Hostname ve `ip domain-name`.
:::

# CCNA Mega Lab — İki Ofisli Kurumsal Ağı Baştan Kurmak

Bu lab, kursun bütün yapılandırma konularını tek bir topolojide birleştiriyor. İki ofisten oluşan, yedekli core katmanı ve iki internet bağlantısı olan 31 cihazlık bir ağı dokuz bölümde sıfırdan kurdum: temel güvenlik, VLAN ve EtherChannel, IP adresleme ve HSRP, Rapid PVST+, OSPF ve statik rotalar, ağ servisleri (DHCP, DNS, NTP, SNMP, Syslog, FTP, SSH, NAT, LLDP), ACL ve Layer 2 güvenliği, IPv6 ve kablosuz ağ. Çalışma 14–21 Aralık arasında yedi oturuma yayıldı. Son oturumda eksik kalan adımları tamamladım ve hataları düzelttim.

| Alan | Açıklama |
| --- | --- |
| Lab dosyası | [CCNA Mega Lab (Jeremy's IT Lab).pka](../../labs/CCNA%20Mega%20Lab%20%28Jeremy%27s%20IT%20Lab%29.pka) |
| Konu | CCNA 200-301 sınavındaki bütün yapılandırma konuları |
| Ortam | Cisco Packet Tracer 9.0.1 (Activity dosyası, `.pka`) |
| Cihazlar | Bir 2911 router (R1), iki ISP router'ı, altı Catalyst 3650 (iki core, dört distribution), altı 2960 access switch, bir WLC-3504, iki lightweight AP, üç IP telefon, üç PC, iki laptop, bir sunucu |
| Ofisler | Office A: PC, telefon, Wi-Fi ve yönetim VLAN'ları · Office B: PC, telefon, sunucu ve yönetim VLAN'ları |
| İnternet | R1 üzerinden ISP A (birincil) ve ISP B (yedek) |

## Topoloji

![CCNA Mega Lab — R1, iki core switch, dört distribution switch, altı access switch ve uç cihazlar](../assets/ccna-mega-lab-topology.svg)

Topoloji üç katmanlı klasik kampüs tasarımını izliyor:

- **Core:** CSW1 ve CSW2 birbirine Layer 3 EtherChannel ile, R1'e ve bütün distribution switch'lere routed linklerle bağlı. Bu katmanda VLAN yok; her şey OSPF ile yönlendiriliyor.
- **Distribution:** Her ofiste iki distribution switch var (DSW-A1/A2, DSW-B1/B2). Kullanıcı VLAN'larının gateway'leri burada, HSRP ile yedekli çalışıyor. İki switch kendi aralarında Layer 2 EtherChannel ile bağlı.
- **Access:** Her access switch iki distribution switch'e de trunk ile bağlı. Uç cihazlar access portlarda.

Distribution ile core arasının routed olması, Layer 2 alanını ofis içinde tutuyor: STP yalnızca bir ofisin access ve distribution switch'leri arasında çalışıyor, core'daki yedeklilik ise OSPF'in eşit maliyetli yollarıyla sağlanıyor.

## Adresleme planı

| Ağ | VLAN | Subnet | Gateway (HSRP VIP) |
| --- | --- | --- | --- |
| Office A Management | 99 | `10.0.0.0/28` | `10.0.0.1` |
| Office A PCs | 10 | `10.1.0.0/24` | `10.1.0.1` |
| Office A Phones | 20 | `10.2.0.0/24` | `10.2.0.1` |
| Wi-Fi | 40 | `10.6.0.0/24` | `10.6.0.1` |
| Office B Management | 99 | `10.0.0.16/28` | `10.0.0.17` |
| Office B PCs | 10 | `10.3.0.0/24` | `10.3.0.1` |
| Office B Phones | 20 | `10.4.0.0/24` | `10.4.0.1` |
| Office B Servers | 30 | `10.5.0.0/24` | `10.5.0.1` |
| Noktadan noktaya linkler | — | `10.0.0.32/30` – `10.0.0.72/30` | — |
| Loopback'ler | — | `10.0.0.76/32` – `10.0.0.82/32` | — |

Bütün altyapı adresleri `10.0.0.0/25` içinde toplanmış: iki yönetim subnet'i, on bir /30 link ve yedi loopback. Kullanıcı ağları ise her biri kendi `/24`'ünde. Bu düzen, ileride altyapıyı tek bir özet rotayla ya da tek bir ACL satırıyla tanımlamayı kolaylaştırıyor.

| Cihaz | Loopback0 (OSPF RID) | Görev |
| --- | --- | --- |
| R1 | `10.0.0.76` | İnternet çıkışı, DHCP sunucusu, NTP sunucusu, NAT |
| CSW1 / CSW2 | `10.0.0.77` / `10.0.0.78` | Core |
| DSW-A1 / DSW-A2 | `10.0.0.79` / `10.0.0.80` | Office A distribution |
| DSW-B1 / DSW-B2 | `10.0.0.81` / `10.0.0.82` | Office B distribution |

## Yöntem: çalışmamı cevap ağıyla karşılaştırmak

Bir `.pka` dosyası üç ağ taşıyor: üzerinde çalıştığım ağ, başlangıç ağı ve görevi hazırlayanın cevap ağı. Packet Tracer'ın "Check Results" puanı dosyada saklanmıyor. Bu yüzden dosyayı XML'e çevirip her IOS cihazının running-config'ini cevap ağındaki karşılığıyla satır satır karşılaştırdım. Parola hash'lerini, NTP anahtarlarını ve sticky MAC adreslerini karşılaştırmadan önce maskeledim; bu değerler cihaza göre değiştiği için karşılaştırmaya katılmadı.

Sonuç:

- 20 IOS cihazın hiçbirinde cevap ağında olup benim yapılandırmamda olmayan satır yok.
- Bende fazladan olan tek satır DSW-A2'nin VLAN 40 SVI'sındaki `ip helper-address 10.0.0.76` (ayrıntısı [Bulgular](#bulgular) bölümünde).
- ISP A ve ISP B'deki IPv6 satırları başlangıç ağından geliyor; onları ben eklemedim.
- Bütün router ve switch'lerde startup-config, running-config ile aynı. Görev, kaydedilmemiş konfigürasyona puan vermiyordu.

Karşılaştırma yalnızca konfigürasyonu kapsıyor. Ping, OSPF komşulukları veya HSRP durumu gibi çalışma zamanı sonuçları dosyada saklanmadığından bunları ayrıca doğrulamam gerekiyor.

## Part 1 — Temel kurulum

Her cihaza hostname, enable secret, `cisco` adlı yerel kullanıcı ve konsol ayarları verdim.

```text
hostname DSW-A1
enable algorithm-type scrypt secret <görevdeki parola>
username cisco algorithm-type scrypt secret <görevdeki parola>
line con 0
 login local
 exec-timeout 30 0
 logging synchronous
```

Görev "mümkünse type 9, değilse type 5" diyordu. Catalyst 3650'lerde `algorithm-type scrypt` ile type 9 (scrypt) hash kullanılabildi. R1 ve 2960'larda bu seçenek yok; `enable secret` orada type 5 (MD5) hash üretti. Hash değerlerini raporda yazmadım.

## Part 2 — VLAN'lar ve Layer 2 EtherChannel

### EtherChannel

| Ofis | Switch'ler | Protokol | Mod |
| --- | --- | --- | --- |
| A | DSW-A1 ↔ DSW-A2, G1/0/4–5 | PAgP (Cisco) | `desirable` |
| B | DSW-B1 ↔ DSW-B2, G1/0/4–5 | LACP (IEEE 802.3ad) | `active` |

"İki taraf da aktif olarak EtherChannel kurmaya çalışsın" şartı, PAgP'de `desirable`, LACP'de `active` modu demek. `auto` ve `passive` modları yalnızca karşı taraftan gelen teklife cevap veriyor.

### Trunk'lar

Access ile distribution arasındaki bütün linkler ve iki EtherChannel trunk:

```text
interface GigabitEthernet1/0/1
 switchport trunk native vlan 1000
 switchport trunk allowed vlan 10,20,40,99
 switchport mode trunk
 switchport nonegotiate
```

- `switchport nonegotiate` DTP'yi kapatıyor. Trunk modu elle verildiği için müzakereye gerek yok ve DTP ile istenmeyen bir trunk kurulması engelleniyor.
- Native VLAN, hiç kullanılmayan VLAN 1000. Etiketsiz trafik hiçbir kullanıcı VLAN'ına düşmüyor; bu da double-tagging ile VLAN hopping'i zorlaştırıyor.
- İzin verilen VLAN'lar ofise göre değişiyor: Office A'da `10,20,40,99`, Office B'de `10,20,30,99`.

### VTP ve VLAN'lar

DSW-A1 ve DSW-B1'i VTPv2 server yaptım (`vtp domain JeremysITLab`, `vtp version 2`), access switch'leri `vtp mode client` ile client yaptım. VLAN'ları yalnızca server'da oluşturdum; VTP diğer switch'lere dağıttı.

| VLAN | Office A | Office B |
| --- | --- | --- |
| 10 | PCs | PCs |
| 20 | Phones | Phones |
| 30 | — | Servers |
| 40 | Wi-Fi | — |
| 99 | Management | Management |

VTP modu ve domain running-config'de görünmüyor (VLAN veritabanında, `vlan.dat` içinde tutuluyor). Bu yüzden bu adımları komut geçmişinden doğruladım.

### Access portlar

| Switch | F0/1'e bağlı | Port ayarı |
| --- | --- | --- |
| ASW-A1, ASW-B1 | LWAP1, LWAP2 | `access vlan 99` (FlexConnect yok, AP yönetim VLAN'ında) |
| ASW-A2, ASW-A3, ASW-B2 | IP telefon + arkasında PC | `access vlan 10`, `voice vlan 20` |
| ASW-B3 | SRV1 | `access vlan 30` |

Bütün access portlar `switchport mode access` ve `switchport nonegotiate` ile elle access yapıldı. AP'ler FlexConnect kullanmadığı için istemci trafiği CAPWAP tüneliyle WLC'ye gidiyor; AP'nin portunda yalnızca yönetim VLAN'ı yeterli.

ASW-A1'in WLC1'e bağlı F0/2 portu ise bir trunk:

```text
interface FastEthernet0/2
 switchport trunk native vlan 99
 switchport trunk allowed vlan 40,99
 switchport mode trunk
 switchport nonegotiate
```

Native VLAN 99 olduğu için WLC'nin etiketsiz yönetim trafiği VLAN 99'da kalıyor, Wi-Fi istemcilerinin trafiği VLAN 40 etiketiyle taşınıyor. Kullanılmayan bütün access ve distribution portlarını `shutdown` ile kapattım.

## Part 3 — IP adresleri, Layer 3 EtherChannel ve HSRP

### R1 ve routed linkler

R1'in iki internet arayüzü adresini ISP'lerden DHCP ile alıyor (`ip address dhcp`). Core ve distribution switch'lerde `ip routing` açtım; switch'ler arasındaki fiziksel linkler `no switchport` ile routed port oldu.

CSW1 ile CSW2 arasında PAgP ile bir Layer 3 EtherChannel kurdum:

```text
interface range GigabitEthernet1/0/2 - 3
 no switchport
 channel-group 1 mode desirable
interface Port-channel1
 no switchport
 ip address 10.0.0.41 255.255.255.252
```

Layer 3 EtherChannel'da `no switchport` hem üye portlarda hem de port-channel arayüzünde gerekiyor; IP adresi yalnızca port-channel'a veriliyor.

### Access switch yönetim adresleri

Access switch'ler Layer 2 cihaz. Yönetim için VLAN 99 SVI'sına adres ve `ip default-gateway` verdim. Gateway, subnet'in ilk kullanılabilir adresi olan HSRP VIP'si (`10.0.0.1` ve `10.0.0.17`).

### HSRP

Her VLAN için HSRPv2 grubu kurdum. Active router'a priority 105 (varsayılan 100'ün 5 fazlası) ve `preempt` verdim.

| Ofis | VLAN | Grup | VIP | Active |
| --- | --- | --- | --- | --- |
| A | 99 | 1 | `10.0.0.1` | DSW-A1 |
| A | 10 | 2 | `10.1.0.1` | DSW-A1 |
| A | 20 | 3 | `10.2.0.1` | DSW-A2 |
| A | 40 | 4 | `10.6.0.1` | DSW-A2 |
| B | 99 | 1 | `10.0.0.17` | DSW-B1 |
| B | 10 | 2 | `10.3.0.1` | DSW-B1 |
| B | 20 | 3 | `10.4.0.1` | DSW-B2 |
| B | 30 | 4 | `10.5.0.1` | DSW-B2 |

```text
interface Vlan10
 ip address 10.1.0.2 255.255.255.0
 standby version 2
 standby 2 ip 10.1.0.1
 standby 2 priority 105
 standby 2 preempt
```

Her ofiste VLAN'lar iki distribution switch'e paylaştırılmış. Böylece iki switch de normal durumda trafik taşıyor; biri düşerse diğeri bütün VLAN'ların active router'ı oluyor.

## Part 4 — Rapid PVST+

Bütün access ve distribution switch'lerde `spanning-tree mode rapid-pvst` açtım. Her VLAN'ın root bridge'ini o VLAN'ın HSRP active router'ıyla aynı switch yaptım:

| Switch | Priority 0 (root) | Priority 4096 (secondary) |
| --- | --- | --- |
| DSW-A1 | 10, 99 | 20, 40 |
| DSW-A2 | 20, 40 | 10, 99 |
| DSW-B1 | 10, 99 | 20, 30 |
| DSW-B2 | 20, 30 | 10, 99 |

Root ile HSRP active aynı switch olmazsa, access switch'ten çıkan trafik önce root'a, oradan distribution'lar arasındaki linkten active router'a gider. İkisini hizalamak trafiğin access switch'ten doğrudan gateway'e gitmesini sağlıyor. Bu, [Day 52'de](day-52-stp-hsrp-synchronization.md) ayrıca çalıştığım konu.

Uç cihaz portlarında PortFast ve BPDU Guard'ı arayüz modunda açtım. WLC'ye giden trunk portta PortFast'in çalışması için `spanning-tree portfast trunk` gerekiyor; düz `spanning-tree portfast` trunk portlarda etkisiz kalıyor.

## Part 5 — Statik ve dinamik routing

### OSPF

OSPF'i R1'in LAN arayüzlerinde ve bütün core/distribution switch'lerin Layer 3 arayüzlerinde area 0 ile açtım. Görev iki farklı yöntem istiyordu:

```text
! Switch'lerde: arayüzün tam adresiyle network komutu
router ospf 1
 router-id 10.0.0.79
 network 10.0.0.46 0.0.0.0 area 0
 network 10.0.0.62 0.0.0.0 area 0
 network 10.0.0.79 0.0.0.0 area 0
 passive-interface Loopback0
 passive-interface Vlan10
!
! R1'de: arayüz modunda
interface GigabitEthernet0/0
 ip ospf 1 area 0
 ip ospf network point-to-point
```

- `0.0.0.0` wildcard, network komutunun yalnızca o tam adresi taşıyan arayüzü eşlemesini sağlıyor.
- Loopback'ler ve distribution switch'lerin kullanıcı SVI'ları passive. Bu arayüzlerin ağları duyuruluyor ama oralarda Hello gönderilmiyor; kullanıcı VLAN'larında OSPF komşusu olmaması gerekiyor. Management SVI'ları (VLAN 99) passive değil, görev böyle istiyordu.
- Fiziksel linkler `point-to-point` ağ tipinde. İki uçlu bir linkte DR/BDR seçimi gereksiz; point-to-point ağ tipi seçimi atlıyor ve komşuluk daha hızlı Full oluyor. CSW1/CSW2 arasındaki Layer 3 port-channel'da Packet Tracer bu ayarı desteklemediği için varsayılan ağ tipi kaldı.

### Default route'lar ve floating route

```text
ip route 0.0.0.0 0.0.0.0 203.0.113.1
ip route 0.0.0.0 0.0.0.0 203.0.113.5 2
router ospf 1
 default-information originate
```

İki rota da yalnızca next-hop adresiyle yazılmış recursive rotalar. ISP B üzerinden gidenin AD'si 2 (statik rotanın varsayılanı 1'in bir fazlası): ISP A bağlantısı çalıştığı sürece routing table'a girmiyor, düşerse devreye giriyor. `default-information originate`, R1'i OSPF ASBR yapıyor ve default route'u bütün OSPF alanına duyuruyor.

## Part 6 — Ağ servisleri

### DHCP

R1, iki ofisin bütün istemci subnet'leri için DHCP sunucusu. Her havuzda ilk on kullanılabilir adresi hariç tuttum:

```text
ip dhcp excluded-address 10.0.0.1 10.0.0.10
ip dhcp excluded-address 10.0.0.17 10.0.0.26
ip dhcp pool A-Mgmt
 network 10.0.0.0 255.255.255.240
 default-router 10.0.0.1
 dns-server 10.5.0.4
 domain-name jeremysitlab.com
 option 43 ip 10.0.0.7
```

Hariç tutulan aralık, statik adresli altyapıyı da kapsıyor: yönetim subnet'inde VIP `.1`, distribution SVI'ları `.2–.3`, access switch'ler `.4–.6` ve WLC `.7`. Yönetim havuzlarındaki `option 43`, AP'lere WLC'nin adresini bildiriyor. Distribution switch'lerin kullanıcı SVI'larında `ip helper-address 10.0.0.76` ile DHCP broadcast'lerini R1'in loopback adresine relay ettim.

### DNS

SRV1'de dört kayıt tanımladım: `google.com`, `youtube.com` ve `jeremysitlab.com` için A kayıtları, `www.jeremysitlab.com` için `jeremysitlab.com`'u gösteren bir CNAME. Bütün router ve switch'lere `ip domain name jeremysitlab.com` ve `ip name-server 10.5.0.4` girdim.

### NTP

R1, `216.239.35.0`'dan saat alan ve kendisi stratum 5 olarak hizmet veren NTP sunucusu (`ntp master 5`). Bütün switch'ler R1'in loopback adresini anahtar 1 ile doğrulayarak kullanıyor:

```text
ntp authentication-key 1 md5 <görevdeki anahtar>
ntp trusted-key 1
ntp server 10.0.0.76 key 1
```

NTP sunucusu olarak fiziksel arayüz değil loopback adresi kullanılıyor. Loopback hiç düşmüyor ve OSPF sayesinde R1'e giden yollardan herhangi biri çalıştığı sürece erişilebilir kalıyor.

### SNMP ve Syslog

```text
snmp-server community SNMPSTRING RO
logging 10.5.0.4
logging trap debugging
logging buffered 8192
```

`RO` community yalnızca Get mesajlarına izin veriyor, Set'i reddediyor. `logging trap debugging` en ayrıntılı seviye olan 7'yi seçiyor; böylece 0–7 arasındaki bütün mesajlar SRV1'e gidiyor.

### FTP ile IOS yükseltme

R1'e FTP kullanıcı adı ve parolasını verip yeni imajı SRV1'den indirdim, `boot system` ile açılış imajı yaptım, kaydedip yeniden başlattım ve yeni sürümle açıldığını `show version` ile kontrol ettikten sonra eski imajı sildim:

```text
ip ftp username <görevdeki kullanıcı>
ip ftp password <görevdeki parola>
copy ftp: flash:
boot system flash c2900-universalk9-mz.SPA.155-3.M4a.bin
write memory
reload
delete flash:c2900-universalk9-mz.SPA.151-4.M4.bin
```

### SSH

Bütün router ve switch'lerde:

```text
crypto key generate rsa
ip ssh version 2
access-list 1 permit 10.1.0.0 0.0.0.255
line vty 0 15
 access-class 1 in
 transport input ssh
 login local
 logging synchronous
```

ACL 1 yalnızca Office A PCs subnet'inden gelen VTY bağlantılarına izin veriyor. Görev en büyük RSA modulus'unu istiyordu. Modulus cevabı komut geçmişine yalnızca DSW-A2'de 4096 olarak düşmüş; diğer cihazlarda anahtar boyutunu `show crypto key mypubkey rsa` ile doğrulamak gerekiyor.

### NAT

```text
ip nat inside source static 10.5.0.4 203.0.113.113
access-list 2 permit 10.1.0.0 0.0.0.255
access-list 2 permit 10.2.0.0 0.0.0.255
access-list 2 permit 10.3.0.0 0.0.0.255
access-list 2 permit 10.4.0.0 0.0.0.255
access-list 2 permit 10.6.0.0 0.0.0.255
ip nat pool POOL1 203.0.113.200 203.0.113.207 netmask 255.255.255.248
ip nat inside source list 2 pool POOL1 overload
```

R1'in iki LAN arayüzü `ip nat inside`, iki internet arayüzü `ip nat outside`. Static NAT, internetten SRV1'e `203.0.113.113` adresiyle erişim sağlıyor. Havuz tabanlı PAT ise beş kullanıcı subnet'ini sekiz adreslik `POOL1` havuzuna çeviriyor; `overload` ile her adres port numaralarıyla binlerce akışı taşıyabiliyor. Yönetim subnet'leri ve sunucu subnet'i ACL 2'de yok, bu yüzden internete PAT ile çıkmıyor.

Bağlantı yedekliliğini test etmek için R1'in G0/0/0 arayüzünü kapattım. Packet Tracer'da `default-information originate always` bulunmadığı için OSPF'in yeni default route'u duyurması amacıyla komutu kaldırıp yeniden girdim, routing table'ı `show ip route` ile kontrol ettim. Komut çıktıları dosyada saklanmadığı için AD 2'li rotanın devreye girdiğini burada gösteremiyorum. Ardından G0/0/0'ı açıp aynı işlemi tekrarladım.

### CDP yerine LLDP

Bütün cihazlarda `no cdp run` ve `lldp run` girdim. Access switch'lerin uç cihaza bakan F0/1 portlarında `no lldp transmit` ile LLDP gönderimini kapattım; uç cihazlara ağ altyapısı hakkında bilgi verilmiyor.

## Part 7 — ACL'ler ve Layer 2 güvenliği

### Extended ACL

```text
ip access-list extended OfficeA_to_OfficeB
 permit icmp 10.1.0.0 0.0.0.255 10.3.0.0 0.0.0.255
 deny ip 10.1.0.0 0.0.0.255 10.3.0.0 0.0.0.255
 permit ip any any
interface Vlan10
 ip access-group OfficeA_to_OfficeB in
```

Extended ACL'ler kaynağa yakın uygulanıyor. Office A PCs subnet'inin gateway'i DSW-A1 ve DSW-A2'deki VLAN 10 SVI'ları olduğu için ACL'i iki switch'te de VLAN 10'a inbound uyguladım. HSRP active router değişse bile trafik filtrelenmeye devam ediyor.

### Port security

```text
interface FastEthernet0/1
 switchport port-security
 switchport port-security maximum 2
 switchport port-security violation restrict
 switchport port-security mac-address sticky
```

| Port | Arkasındaki cihazlar | Maximum |
| --- | --- | --- |
| ASW-A1/B1 F0/1 | AP | 1 (varsayılan) |
| ASW-A2/A3/B2 F0/1 | IP telefon + PC | 2 |
| ASW-B3 F0/1 | SRV1 (sanallaştırma yok) | 1 (varsayılan) |

`restrict` modu izinsiz frame'leri düşürüyor, log ve SNMP bildirimi üretiyor ama portu kapatmıyor; geçerli cihazlar çalışmaya devam ediyor. `sticky` öğrenilen adresleri running-config'e yazıyor. Kaydedildikleri için startup-config'te de var.

### DHCP snooping ve DAI

```text
ip dhcp snooping
ip dhcp snooping vlan 10,20,40,99
no ip dhcp snooping information option
ip arp inspection vlan 10,20,40,99
ip arp inspection validate src-mac dst-mac ip
interface range GigabitEthernet0/1 - 2
 ip dhcp snooping trust
 ip arp inspection trust
interface FastEthernet0/1
 ip dhcp snooping limit rate 15
```

- Trusted portlar, distribution switch'lere giden uplink'ler. DHCP sunucusu (R1) ve gateway'ler o yönde.
- Option 82 eklemeyi kapattım. Relay agent'lar distribution switch'ler; access switch'in eklediği option 82 ve sıfır `giaddr`, relay ve sunucu tarafında isteğin düşürülmesine yol açabiliyor.
- Untrusted portlarda DHCP hızı saniyede 15 paketle, ASW-A1'in WLC'ye bağlı F0/2 portunda ise 100 paketle sınırlı. WLC'nin arkasında birçok kablosuz istemci olabildiği için bu portun sınırı daha yüksek.
- DAI'nin üç isteğe bağlı kontrolünü tek satırda açtım. Ayrı satırlar yazılsaydı her biri öncekinin yerine geçerdi.

## Part 8 — IPv6

R1, CSW1 ve CSW2'de `ipv6 unicast-routing` açtım.

| Arayüz | Adres |
| --- | --- |
| R1 G0/0/0 | `2001:db8:a::2/64` |
| R1 G0/1/0 | `2001:db8:b::2/64` |
| R1 G0/0, CSW1 G1/0/1 | `2001:db8:a1::/64 eui-64` |
| R1 G0/1, CSW2 G1/0/1 | `2001:db8:a2::/64 eui-64` |
| CSW1 Po1, CSW2 Po1 | `ipv6 enable` (yalnızca link-local) |

`ipv6 enable`, arayüzde global adres olmadan IPv6'yı açıyor ve yalnızca link-local adres üretiyor. Core switch'ler arasındaki linkte global adrese ihtiyaç yok; IPv6 routing protokolleri komşuluklarını link-local adreslerle kuruyor.

```text
ipv6 route ::/0 2001:db8:a::1
ipv6 route ::/0 GigabitEthernet0/1/0 2001:db8:b::1 2
```

İlk rota recursive, ikincisi çıkış arayüzü ve next-hop'u birlikte veren fully specified bir floating rota (AD 2).

## Part 9 — Kablosuz ağ

WLC1'i web arayüzünden (`https://10.0.0.7`, görevdeki kullanıcı bilgileriyle) yapılandırdım.

| WLC arayüzü | Adres | VLAN | Port | DHCP sunucusu |
| --- | --- | --- | --- | --- |
| management | `10.0.0.7/28`, gw `10.0.0.1` | etiketsiz (native 99) | 1 | — |
| virtual | `192.0.2.1` | — | — | — |
| Wi-Fi (dinamik) | `10.6.0.4/24`, gw `10.6.0.1` | 40 | 1 | `10.0.0.76` |

Görev notu, kurs videosunda bu arayüze `10.6.0.2` verildiğini ve bunun DSW-A1'in VLAN 40 adresiyle çakıştığını belirtiyordu. Ben `.4` kullandım.

`Wi-Fi` adlı WLAN'ı ID 1 ile oluşturup Wi-Fi dinamik arayüzüne bağladım, WPA2 Policy ve AES şifrelemesiyle PSK güvenliğini açtım ve etkinleştirdim. PSK'yi raporda yazmadım. WLC'nin AP listesinde iki AP de `default-group` içinde görünüyor; ikisi de WLC1'e kayıtlı.

Görev notunun belirttiği gibi Packet Tracer kablosuz istemcilerin Wi-Fi havuzundan adres almasını desteklemiyor. Laptop'ların adres almaması bu yüzden beklenen bir sonuç.

## Komut geçmişinden düzeltmeler

Komut geçmişi, ilk oturumlarda yaptığım hataları ve son oturumda (21 Aralık) yaptığım düzeltme turunu gösteriyor.

| Sorun | Nerede | Düzeltme |
| --- | --- | --- |
| Part 1'in 2–4. adımları (enable secret, kullanıcı, konsol) hiç yapılmamıştı | Bütün cihazlar | 21 Aralık'ta her cihaza uyguladım; 3650'lerde type 9 için `algorithm-type scrypt` kullandım |
| ASW-B3'e `ASW-A3` hostname'i verilmişti | ASW-B3 | `hostname ASW-B3` ile düzelttim |
| ASW-B3'te SRV1'in işi olan statik bir `ip host google.com` kaydı vardı | ASW-B3 | `no ip host google.com` ile sildim; DNS kayıtları SRV1'de |
| DSW-A1 G1/1/2'ye DSW-A2'nin adresi (`10.0.0.50`) girilmişti | DSW-A1 | Adresi kaldırıp `10.0.0.62` verdim |
| VLAN 10 ve 20 SVI'larına yönetim subnet'inin `/28` maskesi girilmişti | DSW-A1, DSW-A2 | Adresleri `/24` maskeyle yeniden girdim |
| Office B VLAN 10'un VIP'si (`10.3.0.1`) önce grup 1'e girilmişti; grup 1 VLAN 99'un | DSW-B1, DSW-B2 | Grup 1 satırlarını silip VLAN 10'u grup 2'ye aldım |
| VLAN 20 SVI'sında başıboş `standby 2 preempt` satırı, VLAN 20'de ikinci bir HSRP grubu açıyordu | DSW-A1 | `no standby 2 preempt` ile kaldırdım |
| ISP B rotası önce AD verilmeden girildi; o anda iki eşit default route oluştu | R1 | Rotayı hemen silip AD 2 ile yeniden girdim |
| Option 82'yi kapatmak yerine `ip dhcp snooping information option` girilmişti (zaten varsayılan) | Bütün access switch'ler | `no ip dhcp snooping information option` |
| `option 43` yalnızca A-Mgmt havuzundaydı | R1 | B-Mgmt havuzuna da ekledim; LWAP2 WLC'yi buradan buluyor |
| IPv6 adresi önce G0/0/0'a `2001:db8:a1::/64` olarak verilmişti | R1 | Kaldırıp G0/0/0'a `2001:db8:a::2/64`, G0/0'a EUI-64 adresi verdim |
| ISP B IPv6 rotası recursive girilmişti, görev fully specified istiyordu | R1 | Çıkış arayüzünü ekleyerek yeniden girdim |
| ASW-A3'te SSH yapılandırılmamıştı | ASW-A3 | RSA anahtarı, SSHv2, ACL 1 ve VTY ayarlarını ekledim |
| Kullanılmayan bazı portlar açık kalmıştı | CSW2, DSW-B2 | `interface range ... shutdown` |

DSW-A1'deki başıboş HSRP grubu, [Day 52'de](day-52-stp-hsrp-synchronization.md) bulduğum hatanın aynısı: HSRP alt komutlarında grup numarası yanlış yazılınca IOS hata vermiyor, o numarayla yeni bir grup açıyor. Her HSRP değişikliğinden sonra `show standby brief` ile VLAN başına tek grup olduğunu kontrol etmek gerekiyor.

## Bulgular

- **DSW-A2 VLAN 40'ta fazladan DHCP relay:** Görev relay'i yalnızca kablolu istemciler için istiyordu. Wi-Fi istemcileri DHCP'ye WLC'nin dinamik arayüzünde tanımlı sunucu (`10.0.0.76`) üzerinden ulaşıyor. Cevap ağında bu satır DSW-A1'de var, DSW-A2'de yok; bende ikisinde de var. Satır zararsız ama tutarlılık için iki switch'te de aynı karar verilmeli.
- **R1'de bazı satırlar görünmüyor:** `ip domain name`, `ip name-server` ve `logging buffered 8192` komutları R1'in komut geçmişinde var ve sonrasında konfigürasyon kaydedilmiş, ama son running-config'te görünmüyor. Cevap ağındaki R1'de de bu satırlar yok, dolayısıyla bu Packet Tracer'ın 2911'deki gösterim davranışı olabilir. Benzer şekilde 2960'larda `ntp authentication-key` satırı görünmüyor. Gerçek cihazda `show running-config | include domain|name-server|logging|ntp` ile doğrulanmalı.
- **ASW-B3'ün RSA anahtarı eski hostname'le üretildi:** Anahtar, hostname hâlâ `ASW-A3` iken oluşturuldu. SSH çalışmaya devam ediyor, ama anahtarın adı `ASW-A3.jeremysitlab.com`. Temiz olması için anahtar yeni hostname'le yeniden üretilebilir.
- **Çalışma zamanı sonuçları dosyada yok:** PC'lerin DHCP ile aldığı adresler, OSPF komşulukları ve HSRP durumları dosyaya kaydedilmemiş. Bunları dosyayı açıp `show ip ospf neighbor`, `show standby brief`, `show ip nat translations` ve PC'lerden `ping jeremysitlab.com` ile doğrulamak gerekiyor.

## Doğrulama komutları

```text
show etherchannel summary
show interfaces trunk
show vtp status
show spanning-tree root
show standby brief
show ip ospf neighbor
show ip route ospf
show ip dhcp binding
show ip nat translations
show ntp associations
show port-security interface FastEthernet0/1
show ip dhcp snooping binding
show ip arp inspection
show ipv6 interface brief
show lldp neighbors
```

## Neler öğrendim

- Bir kampüs ağının katmanlarını ayrı ayrı yapılandırmak kolay; zor olan katmanların birbirine uymasını sağlamak. STP root'unun HSRP active ile, HSRP'nin DHCP relay ile, DHCP snooping trust'ının fiziksel topolojiyle, NAT ACL'inin adres planıyla uyumlu olması gerekiyor.
- Adres planı tasarımın omurgası. Altyapının tek bir bloğa toplanması ve DHCP'nin ilk on adresi hariç tutması, statik adresli cihazların hiç çakışmadan aynı subnet'te yaşamasını sağladı.
- Büyük bir labda hatalar sessiz kalıyor: yanlış maske, yanlış hostname, başıboş HSRP grubu veya yanlış yazılmış bir option 82 komutu hiçbir uyarı üretmedi. Konfigürasyonu cevap ağıyla karşılaştırmak, bunları tek tek bulmanın en hızlı yoluydu.
- Packet Tracer'ın kısıtları (Layer 3 port-channel'da OSPF ağ tipi, `default-information originate always`, kablosuz istemcilerin DHCP alması) gerçek IOS'tan farklı davranışlar doğuruyor. Bu farkları rapor ederken "dosyada görünmüyor" ile "yapılandırılmamış" arasındaki ayrımı korumak gerekiyor.

## Sonuç

İki ofisli, yedekli bir kurumsal ağı dokuz bölümde kurdum ve konfigürasyonu `.pka` dosyasındaki cevap ağıyla karşılaştırdım: 20 IOS cihazda eksik satır yok, bütün cihazların konfigürasyonu kaydedilmiş. Tek fark DSW-A2'deki zararsız bir DHCP relay satırı. Açık kalan adımlar ASW-B3'ün RSA anahtarını yeni hostname'le yeniden üretmek ve çalışma zamanı sonuçlarını (OSPF, HSRP, NAT, ping) dosyayı açıp doğrulamak.

## Kaynaklar

- [Jeremy's IT Lab — CCNA 200-301](https://courses.jeremysitlab.com/p/ccna)
- [RFC 5798 — Virtual Router Redundancy Protocol](https://www.rfc-editor.org/rfc/rfc5798.html) (HSRP'nin standart karşılığı VRRP)
- [RFC 2328 — OSPF Version 2](https://www.rfc-editor.org/rfc/rfc2328.html)

[Önceki lab](day-58-wireless-lans.md) · [Lab kataloğu](../../README.md)

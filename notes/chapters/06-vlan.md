# VLAN, trunk ve inter-VLAN routing {#vlan}

VLAN, tek bir fiziksel switch altyapısı üzerinde birden çok mantıksal LAN oluşturur. Bu bölüm VLAN'ın neden gerektiğini, access ve trunk portları, 802.1Q etiketini, DTP/VTP'yi ve VLAN'lar arasında routing yapmanın üç yolunu anlatıyor.

## VLAN neden var?

Bir switch'teki bütün portlar varsayılan olarak aynı **broadcast domain**'dedir: bir PC'nin ARP broadcast'i herkese ulaşır. Ağ büyüdükçe bu hem gereksiz trafik hem güvenlik sorunu yaratır. VLAN'lar switch'i mantıksal olarak bölerek her birini ayrı bir broadcast domain yapar. VLAN 10 Mühendislik, VLAN 20 İK, VLAN 30 Satış olabilir; aralarındaki trafik ancak bir L3 cihazı üzerinden geçebilir.

::: not
İyi bir tasarımda **bir VLAN = bir subnet**. İki kavram aynı şey değil (VLAN L2, subnet L3), ama birlikte planlanır.
:::

## Access ve trunk portlar

| | Access port | Trunk port |
| --- | --- | --- |
| Taşıdığı VLAN | Tek VLAN (+ isteğe bağlı voice VLAN) | Birden çok VLAN |
| Etiket | Etiketsiz frame | 802.1Q etiketli (native VLAN hariç) |
| Bağlandığı yer | PC, yazıcı, IP telefon, AP | Switch, router, WLC, sunucu |

```text
interface range FastEthernet0/1 - 3
 switchport mode access
 switchport access vlan 10
!
interface GigabitEthernet0/1
 switchport mode trunk
 switchport trunk allowed vlan 10,20,30
 switchport trunk native vlan 1001
```

::: soru
`switchport mode access` yazmadan `switchport access vlan 10` yaptım; sorun olur mu?
:::

İki komut farklı işler yapar. `switchport access vlan 10`, port access olarak çalıştığında hangi VLAN'da olacağını söyler. `switchport mode access` ise portun **her zaman** access kalmasını sağlar. İlki tek başına yazıldığında port varsayılan DTP moduyla (2960'ta `dynamic auto`) kalır; karşıya bir PC bağlıysa yine access çalışır ve sorun görünmez. Ama karşıya trunk isteyen bir switch bağlanırsa port trunk'a dönebilir. Uç cihaz portlarında ikisini birlikte yazmak hem niyeti açık eder hem güvenlik sağlar.

Var olmayan bir VLAN'a port atandığında switch `% Access VLAN does not exist. Creating vlan 10` mesajıyla VLAN'ı kendisi oluşturur.

## 802.1Q etiketi

Trunk üzerinden giden frame'e kaynak MAC'ten sonra 4 byte'lık bir etiket eklenir:

| Alan | Bit | Anlamı |
| --- | --- | --- |
| TPID | 16 | `0x8100`: bu bir 802.1Q etiketidir |
| PCP | 3 | CoS önceliği (0–7); QoS'ta kullanılır |
| DEI | 1 | Tıkanıklıkta düşürülmeye uygun |
| VID | 12 | VLAN ID (1–4094) |

**Native VLAN**'daki frame'ler trunk'ta **etiketsiz** gider. İki ucun native VLAN'ı aynı olmalıdır; aksi halde bir uçtaki VLAN'ın trafiği karşıda başka bir VLAN'a düşer (CDP bu durumu "native VLAN mismatch" olarak bildirir). Güvenlik için native VLAN'ı kullanılmayan bir VLAN'a almak önerilir.

VLAN aralıkları: 1 (varsayılan, silinemez), 2–1001 normal, 1002–1005 eski FDDI/Token Ring için ayrılmış, 1006–4094 extended.

## DTP ve VTP

**DTP** (Dynamic Trunking Protocol) iki Cisco switch'in portu trunk yapıp yapmayacağını pazarlık etmesini sağlar.

| Bir uç \\ diğer uç | access | dynamic auto | dynamic desirable | trunk |
| --- | --- | --- | --- | --- |
| **dynamic auto** | Access | Access | Trunk | Trunk |
| **dynamic desirable** | Access | Trunk | Trunk | Trunk |
| **trunk** | Uyumsuz | Trunk | Trunk | Trunk |

İki uç da `dynamic auto` ise trunk oluşmaz. Güvenlik için trunk portlar elle `switchport mode trunk` yapılır ve `switchport nonegotiate` ile DTP kapatılır; uç cihaz portları `switchport mode access` olur.

**VTP** (VLAN Trunking Protocol) VLAN listesini switch'ler arasında senkronize eder. Server modundaki switch'te yapılan değişiklik client'lara yayılır; transparent mod kendi VLAN'larını tutar ve senkronize olmaz. Daha yüksek revision numaralı bir switch'in ağa bağlanması tüm VLAN veritabanını silebileceği için birçok ağ VTP'yi transparent veya off modda kullanır.

::: soru
Simulation Mode'da switch'lerden kendiliğinden STP ve DTP paketleri yayılıyor; bunlar nedir?
:::

Bunlar kullanıcı trafiği değil, switch'lerin kontrol trafiğidir. STP BPDU'ları her 2 saniyede bir döngü kontrolü için, DTP mesajları ise trunk pazarlığı için gönderilir. CDP/LLDP mesajları da aynı türdendir. Görünmeleri bir sorun işareti değildir.

## Inter-VLAN routing

| Yöntem | Nasıl | Artı / eksi |
| --- | --- | --- |
| Her VLAN'a ayrı router portu | Router'da VLAN başına fiziksel port | Basit ama port sayısıyla sınırlı |
| Router-on-a-stick (ROAS) | Tek trunk üzerinde alt arayüzler | Tek kablo; tüm VLAN'lar arası trafik tek linki paylaşır |
| Multilayer switch (SVI) | Switch içinde VLAN arayüzleri, `ip routing` | Hızlı, donanımda routing; kampüs ağlarının standardı |

### Router-on-a-stick

```text
interface GigabitEthernet0/0.10
 encapsulation dot1Q 10
 ip address 192.168.10.1 255.255.255.0
interface GigabitEthernet0/0.20
 encapsulation dot1Q 20
 ip address 192.168.20.1 255.255.255.0
! Native VLAN alt arayüzü: encapsulation dot1Q 1 native
```

### SVI ve multilayer switch

`interface vlan 10` fiziksel bir port oluşturmaz; switch'in içinde VLAN 10'u temsil eden **sanal bir L3 arayüzü** (SVI) oluşturur. VLAN 10'daki hostlar bu adresi gateway olarak kullanır.

```text
ip routing
interface vlan 10
 ip address 10.0.0.62 255.255.255.192
interface vlan 20
 ip address 10.0.0.126 255.255.255.192
interface GigabitEthernet1/0/2
 no switchport
 ip address 10.0.0.193 255.255.255.252
ip route 0.0.0.0 0.0.0.0 10.0.0.194
```

`no switchport`, portu bir router portu gibi L3 **routed port** yapar. SVI'nın up/up olması için VLAN'ın var olması ve o VLAN'da en az bir portun up olup STP forwarding durumunda olması gerekir.

::: soru
SNMP ile R1'in arayüzlerine bakarken bir `Vlan1` arayüzü gördüm; router'da VLAN arayüzü ne arıyor?
:::

`Vlan1` fiziksel bir port değil, VLAN 1 için oluşturulmuş bir SVI'dır. Switch'lerde yönetim IP'si genellikle bu arayüze verilir. Router'da görünmesi, Packet Tracer'daki bazı router modellerinin (lablarımdaki 2911 ve ISR4331 dahil) bu sanal arayüzü varsayılan olarak `shutdown` halde listelemesinden kaynaklanır. SNMP'nin arayüz tablosu (ifTable) bütün arayüzleri, sanal olanlar dahil, listelediği için orada da görünür. Adres verilmedikçe ve açılmadıkça routing'e katılmaz.

::: lab
[Day 16](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-16-vlans-part-1.md) ve [Day 17 — VLANs](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-17-vlans-part-2.md), [Day 18 — Multilayer Switching](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-18-multilayer-switching.md), [Day 19 — DTP & VTP](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-19-dtp-vtp.md), [Day 46 — Voice VLANs](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-46-voice-vlans.md).
:::

## Voice VLAN

IP telefonun içinde üç portlu küçük bir switch vardır: switch'e giden uplink, PC portu ve telefonun kendisi. Switch portunda:

```text
interface GigabitEthernet1/0/2
 switchport mode access
 switchport access vlan 10
 switchport voice vlan 20
```

PC'nin trafiği etiketsiz olarak VLAN 10'a, telefonun trafiği 802.1Q etiketiyle VLAN 20'ye girer. Switch voice VLAN bilgisini telefona CDP ile bildirir. Port access modunda olmasına rağmen pratikte iki VLAN taşır, ama `show interfaces trunk` çıktısında trunk olarak görünmez.

## Kendini sına

1. İki switch arasındaki port her iki uçta `dynamic auto` ise ne olur?
2. Native VLAN'daki frame'ler trunk'ta nasıl taşınır?
3. Bir SVI'nın down olmasının iki nedeni nedir?
4. ROAS'ta `encapsulation dot1Q 20` komutu ne belirler?

::: cevap
1\) Trunk oluşmaz, port access çalışır. 2) Etiketsiz. 3) VLAN'ın var olmaması veya VLAN'da up/forwarding durumunda port olmaması (ve `shutdown`). 4) Alt arayüzün hangi VLAN etiketiyle gelen frame'leri kabul edip göndereceğini.
:::

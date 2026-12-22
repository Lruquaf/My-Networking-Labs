# Routing temelleri {#routing}

Switch bir LAN içinde frame taşır; router ise farklı ağlar arasında paket yönlendirir. Bu bölüm default gateway'i, routing table'ın okunmasını, longest prefix match'i, statik ve floating static rotaları, loopback arayüzlerini ve ping/traceroute ile teşhisi anlatıyor.

## Switch ve router farklı problemleri çözer

| | L2 switch | Router |
| --- | --- | --- |
| Karar verdiği adres | Hedef MAC | Hedef IP |
| Tablo | MAC address table | Routing table |
| Bilinmeyen hedef | Flood eder | Düşürür (default route yoksa) |
| Broadcast | İletir (VLAN içinde) | İletmez |
| Paketi değiştirir mi | Hayır | Yeni L2 başlığı, TTL − 1 |

Evdeki "modem/router" tek kutuda router, switch, Wi-Fi AP, DHCP sunucusu ve NAT'ı birleştirir; kurumsal ağlarda bu işlevler ayrı cihazlardadır.

## Default gateway

Bir host'un kararı basittir:

```text
PC: 192.168.1.10/24, gateway 192.168.1.1
Hedef 192.168.1.20 → aynı subnet → ARP ile hedefin MAC'i → doğrudan gönder
Hedef 10.0.2.1     → başka subnet → ARP ile gateway'in MAC'i → gateway'e gönder
```

Her iki durumda da IP hedefi gerçek hedeftir; yalnızca frame'in hedef MAC'i değişir. Gateway yanlış veya ulaşılamazsa aynı subnet içindeki ping çalışır, dışarısı çalışmaz. Hostlar gateway'i kavramsal olarak bir default route (`0.0.0.0/0 → gateway`) olarak tutar.

## Routing table'ı okumak

```text
R1# show ip route
C     192.168.1.0/24 is directly connected, GigabitEthernet0/0
L     192.168.1.1/32 is directly connected, GigabitEthernet0/0
S     192.168.3.0/24 [1/0] via 192.168.12.2
O     10.0.3.0/24 [110/3] via 192.168.12.2, 00:05:12, GigabitEthernet0/1
S*    0.0.0.0/0 [1/0] via 203.0.113.2
```

| Kod | Anlamı |
| --- | --- |
| C | Connected: arayüzün bağlı olduğu ağ |
| L | Local: arayüzün kendi adresi (/32) |
| S | Static |
| O / D / R | OSPF / EIGRP / RIP |
| `*` | Candidate default (gateway of last resort) |
| `[110/3]` | [Administrative distance / metric] |

Bir arayüze adres verilip arayüz up olduğunda C ve L rotaları otomatik oluşur. `S 172.20.0.0/16 is directly connected, G0/1` satırındaki rota hâlâ **static**'tir; "directly connected" ifadesi yalnızca next-hop yerine çıkış arayüzü yazıldığını gösterir.

## Longest prefix match

Bir hedef birden çok rotayla eşleşebilir. Router **en uzun prefix**'i (en spesifik rotayı) seçer. `10.0.3.5` için `10.0.0.0/8`, `10.0.3.0/24` ve `0.0.0.0/0` eşleşirse `/24` kullanılır. Default route her şeyle eşleşir ama en az spesifiktir; yalnızca başka eşleşme yoksa kullanılır.

Prefix uzunluğu eşitse ve rotalar farklı kaynaklardan geliyorsa **administrative distance** (AD) karar verir; aynı protokolde ise **metric**.

| Kaynak | AD |
| --- | --- |
| Connected | 0 |
| Static | 1 |
| eBGP | 20 |
| EIGRP | 90 |
| OSPF | 110 |
| RIP | 120 |
| External EIGRP | 170 |
| iBGP | 200 |

## Statik rotalar

```text
ip route 192.168.3.0 255.255.255.0 192.168.12.2              ! next-hop
ip route 172.20.0.0 255.255.0.0 GigabitEthernet0/1           ! çıkış arayüzü
ip route 172.20.0.0 255.255.0.0 GigabitEthernet0/1 10.0.0.2  ! fully specified
ip route 0.0.0.0 0.0.0.0 203.0.113.2                         ! default route
ip route 192.168.3.0 255.255.255.0 192.168.13.3 5            ! floating (AD 5)
```

Next-hop ile yazılan rotada router önce next-hop'a nasıl gideceğini kendi tablosunda arar (**recursive lookup**): `203.0.113.2` için `C 203.0.113.0/24 ... G0/2` bulunur ve çıkış G0/2 olur. Ethernet gibi çok erişimli linklerde yalnızca çıkış arayüzü yazmak router'ı her hedef için proxy ARP'ye bağımlı kılar; next-hop veya fully specified rota daha öngörülebilirdir.

**Floating static route**, AD'si birincil rotadan yüksek tutulan yedek rotadır. Birincil rota (örneğin OSPF, AD 110) varken tabloya girmez; birincil düşünce devreye girer. Day 33'te R1–R3 kablosu dosyada eksik olduğu için trafiğin sürekli AD 3'lü yedek yoldan gittiğini gördüm.

::: soru
R2 ile R3 arasındaki transit ağ için rota girmedim, çünkü ihtiyacım yoktu. Girilebilir miydi?
:::

Evet. R1'in R3'ün arkasındaki LAN'a ulaşması için yalnızca o LAN'ın rotası yeterlidir; aradaki transit ağ (`192.168.13.0/24`) için ayrı bir rotaya gerek yoktur, çünkü paketin hedefi transit ağ değil LAN'dır. Transit ağın rotası eklenirse R1 o ağdaki adreslere de (örneğin R3'ün G0/0'ına) ping atabilir. Asıl kural: **gidiş yolunun yanında dönüş yolu da olmalı.** Ping'in başarısız olmasının en yaygın nedeni, hedef router'ın kaynağa dönüş rotasını bilmemesidir.

::: dikkat
`ip route` komutunda next-hop olarak router'ın **kendi** adresini yazmak veya karşı tarafın değil kendi tarafının ağını hedef vermek sık yapılan hatalardır. Day 34'te OSPF'teki `213.0.113.0` yazım hatası gibi küçük hatalar sessizce rotanın oluşmamasına yol açar.
:::

## Loopback adresleri ve arayüzleri {#loopback}

::: soru
Loopback adresi ile loopback interface aynı şey mi? 127.168.12.1 de loopback mi?
:::

İki farklı kavram aynı adı taşır:

- **Loopback adres bloğu** `127.0.0.0/8`: Cihazın kendisine işaret eder. Bu bloktaki herhangi bir adres (127.0.0.1, 127.168.12.1, 127.255.255.254) loopback'tir, çünkü blok ilk oktetin 127 olmasıyla tanımlanır. Bu adreslere gönderilen paket ağ kartından hiç çıkmaz; işletim sistemi içinde geri döner. Bu yüzden `ping 127.0.0.1` yalnızca TCP/IP yığınının çalıştığını test eder. İşletim sistemleri bu bloğu normal bir arayüze vermeyi engeller ve router'lar bu adresleri iletmez.
- **Cisco Loopback arayüzü** (`interface Loopback0`): Yönetici tarafından oluşturulan, hiçbir fiziksel porta bağlı olmayan sanal bir arayüzdür. Ona **herhangi bir adres** verilebilir; genellikle `10.255.255.1/32` gibi gerçek bir /32 adres verilir.

```text
interface Loopback0
 ip address 1.1.1.1 255.255.255.255
```

Loopback arayüzü kapatılmadığı sürece **her zaman up**'tır. Bu yüzden:

- OSPF ve BGP router ID'si olarak kullanılır.
- Yönetim (SSH, SNMP, syslog kaynağı) için kullanılır; router'a giden fiziksel linklerden biri kopsa bile adrese başka yoldan ulaşılır.
- Lablarda bir "internet sunucusunu" taklit eder: Day 44'te INTERNET router'ının Loopback0'ı `google.com` adresiydi.

Routing table'da `C` ve `L` rotası olarak görünür.

## Aynı subnet'te iki arayüz: overlap uyarısı

::: soru
Aynı router'ın iki arayüzüne aynı subnet'ten adres verince neden "overlaps with" hatası alıyorum? Aynı subnette olamazlar mı?
:::

Farklı router'ların arayüzleri aynı subnet'te olabilir; zaten iki router'ı bağlayan link böyledir. Ama **aynı router**'ın iki L3 arayüzü aynı subnet'te olursa routing table'da aynı ağ için iki connected rota oluşur ve router o ağdaki bir hedef için hangi porttan çıkacağını bilemez. IOS bu yüzden ikinci adresi reddeder (`% 10.0.0.0 overlaps with GigabitEthernet0/0`).

Bunu aşmanın yolları:

- İki portu aynı ağda kullanmak gerçekten gerekiyorsa portları bir switch'e taşıyıp tek bir L3 arayüzü (SVI veya alt arayüz) kullanmak.
- **VRF** (Virtual Routing and Forwarding): Router'ı birden çok bağımsız routing table'a böler. Farklı VRF'lerdeki arayüzler aynı subnet'i kullanabilir, çünkü her VRF'in tablosu ayrıdır. Servis sağlayıcılar aynı private adresleri kullanan farklı müşterileri bu şekilde ayırır (bkz. [MPLS VPN](#wan)).

## Ping ve traceroute ile teşhis

`ping` hedefin ICMP Echo Reply ile cevap verip vermediğini ve gidiş-dönüş süresini (RTT) ölçer. Cisco'da `!` başarılı yanıt, `.` zaman aşımı, `U` hedefe ulaşılamadı mesajıdır.

::: soru
İlk ping başarısız oldu, hiçbir şeyi değiştirmeden tekrar denediğimde çalıştı. Neden?
:::

En olası neden **ARP**'dir. İlk paket gönderilmeden önce PC gateway'in, router da bir sonraki hop'un MAC adresini öğrenmek zorundadır. ARP çözümlenirken bekleyen ilk paket(ler) zaman aşımına uğrayabilir; Cisco'nun 5 paketlik ping'inde sık görülen `.!!!!` çıktısı budur. İkinci denemede ARP cache'leri dolu olduğu için hepsi başarılı olur. Packet Tracer'da yeni açılan topolojilerde STP'nin portları forwarding'e alması da birkaç saniye sürebilir. Kesin neden için `show ip arp`, `show spanning-tree` ve Simulation Mode kullanılmalı.

`traceroute` (Windows'ta `tracert`) TTL'yi 1'den başlatıp artırır. TTL'si sıfıra inen her router ICMP Time Exceeded döndürdüğü için yolun her hop'u görünür hale gelir. Son satır hedefin kendi yanıtıdır. Layer 2 switch'ler TTL azaltmadığı için listede görünmez. `*` her zaman arıza demek değildir; ICMP engellenmiş veya hız sınırına takılmış olabilir.

::: soru
Paketin "discard" edilmesiyle "drop" edilmesi arasında fark var mı?
:::

Pratikte ikisi de paketin iletilmeden atılması demektir. Cisco dokümantasyonu ve sınav soruları terimleri genellikle eş anlamlı kullanır. İnce bir ayrım yapılırsa "discard" çoğunlukla bir **kural veya karar** sonucu (ACL deny, rota yok, NAT havuzu dolu) bilinçli atmayı, "drop" ise kuyruk dolması veya hata gibi **kaynak** kaynaklı kaybı anlatmak için kullanılır. Önemli olan, paketin neden atıldığını ve gönderene bir ICMP mesajı dönüp dönmediğini anlamaktır.

```text
show ip interface brief
show ip route
show ip route 192.168.3.5
show ip arp
traceroute 10.0.2.1
```

::: lab
[Day 11 — Static Routes](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-11-configuring-static-routes.md), [Day 11 — Troubleshooting Static Routes](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-11-troubleshooting-static-routes.md), [Day 24 — Floating Static Routes](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-24-floating-static-routes.md), [Day 33 — IPv6 Static Routes](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-33-ipv6-static-routes.md).
:::

## Kendini sına

1. `10.1.1.5` için `10.0.0.0/8 [110/20]` ve `10.1.1.0/24 [1/0]` rotaları varsa hangisi kullanılır? Prefix'ler aynı olsaydı?
2. `S 0.0.0.0/0 via 203.0.113.2` rotasının çıkış arayüzü nasıl bulunur?
3. Floating static rota birincil rota varken neden tabloda görünmez?
4. `ping 127.5.5.5` nereye gider?
5. Aynı router'da iki arayüze aynı subnet neden verilemez?

::: cevap
1\) `/24` (longest prefix match). Aynı prefix olsaydı AD'si düşük olan static. 2) Recursive lookup: next-hop'u içeren connected rotanın arayüzü. 3) AD'si daha yüksek olduğu için; aynı prefix için yalnızca en düşük AD'li rota tabloya girer. 4) Hiçbir yere; cihazın kendi loopback'ine döner. 5) Aynı ağ için iki connected rota oluşur ve çıkış belirsizleşir; IOS overlap hatası verir.
:::

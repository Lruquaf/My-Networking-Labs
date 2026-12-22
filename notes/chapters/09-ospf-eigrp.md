# Dinamik routing: OSPF ve EIGRP {#ospf}

Statik rotalar küçük ağlarda iş görür, ama her yeni ağda ve her link arızasında elle güncellenmeleri gerekir. Dinamik routing protokolleri router'ların topoloji bilgisini birbirleriyle paylaşmasını ve değişikliklere kendiliğinden uyum sağlamasını sağlar.

## Protokol aileleri

| | Distance vector | Link state |
| --- | --- | --- |
| Paylaşılan bilgi | "Şu ağa şu uzaklıktayım" | "Şu linklere bağlıyım, maliyetleri şu" |
| Bilgi kaynağı | Komşunun kendi hesabı | Area'daki tüm router'ların LSA'ları |
| Hesap | Komşudan gelene ekleme | Her router SPF (Dijkstra) ile kendisi hesaplar |
| Örnek | RIP, EIGRP (gelişmiş DV) | OSPF, IS-IS |

IGP'ler (OSPF, EIGRP, RIP) tek bir kurum içinde; EGP olan BGP ise kurumlar (autonomous system'ler) arasında kullanılır.

## OSPF

OSPF açık standart bir link-state protokolüdür. Her router kendi linklerini anlatan **LSA**'lar üretir. LSA'lar area içinde yayılır (flooding), her router bunları **LSDB**'sinde toplar ve SPF algoritmasıyla kendisinden her hedefe en düşük maliyetli yolu hesaplar. Seçilen yollar routing table'a aday olur.

### Komşuluk durumları

| Durum | Ne olur |
| --- | --- |
| Down | Komşudan Hello alınmadı |
| Init | Hello alındı ama içinde kendi router ID'm yok |
| 2-Way | İki taraf birbirinin Hello'sunda kendini görüyor |
| ExStart / Exchange | Master/slave seçilir, LSDB özetleri (DBD) değişilir |
| Loading | Eksik LSA'lar istenir (LSR/LSU) |
| Full | LSDB'ler senkronize |

Komşuluk kurulması için iki uçta şunlar eşleşmelidir: area ID, subnet ve mask, Hello/Dead timer'ları (Ethernet'te 10/40 sn), authentication, stub flag'i ve MTU. Router ID'ler farklı olmalıdır.

### DR ve BDR

Bir Ethernet segmentinde N router herkesle Full olsa N(N−1)/2 komşuluk gerekirdi. Bunun yerine segmentte bir **DR** ve bir **BDR** seçilir: en yüksek OSPF interface priority (varsayılan 1, 0 = seçime katılmaz), eşitse en yüksek router ID. Diğer router'lar (**DROther**) yalnızca DR ve BDR ile Full olur, birbirleriyle 2-Way'de kalır. LSA'lar DR'ye `224.0.0.6`'ya gönderilir, DR herkese `224.0.0.5` ile dağıtır. Seçim preemptive değildir: daha yüksek priority'li router sonradan gelse bile DR değişmez.

::: soru
R3 ile R5 birbirleriyle Full değil, 2-Way'de. O zaman R3, R5'in arkasındaki ağa nasıl paket gönderiyor? R1 ile R3 doğrudan komşu değilse nasıl haberleşiyor?
:::

Burada üç ayrı kavram karışıyor:

| Kavram | Ne anlatır |
| --- | --- |
| Neighbor / 2-Way | Router'lar Hello ile birbirini tanıyor |
| Full adjacency | LSDB'lerini senkronize etmek için kurulan ilişki |
| IP forwarding | Routing table'daki next-hop'a frame gönderme |

Full adjacency yalnızca **topoloji bilgisinin** nasıl paylaşılacağıyla ilgilidir. R3, R5'in LSA'larını DR üzerinden öğrenir; LSDB'si tamdır. SPF, R5'in arkasındaki `10.0.5.0/24` için R5'i next-hop seçer. Paket gönderilirken DR'ye uğranmaz: R3, ARP ile R5'in MAC'ini öğrenir ve frame'i doğrudan R5'e yollar. Aynı şekilde R1 yalnızca R2'ye komşu olsa da R2'nin yaydığı LSA'lar sayesinde R3'ün ağlarını bilir ve trafiği R1 → R2 → R3 olarak yönlendirir. **Kontrol düzlemi** (kim kiminle konuşur) ile **veri düzlemi** (paket hangi yoldan gider) ayrıdır.

### LSDB ve routing table

| | LSDB | Routing table |
| --- | --- | --- |
| Nasıl oluşur | LSA flooding | Connected, static ve protokollerin seçtiği en iyi yollar |
| İçerik | Topolojinin haritası | Hedef prefix → next-hop/çıkış |
| Area içindeki router'larda | Aynı | Her router'ın konumuna göre farklı |

### Maliyet ve yapılandırma

OSPF maliyeti = reference bandwidth / arayüz bant genişliği. Varsayılan reference 100 Mbps olduğu için FastEthernet, Gigabit ve 10 Gigabit'in hepsi 1 maliyet alır; bu yüzden `auto-cost reference-bandwidth` ağın **tüm** router'larında aynı değere yükseltilir.

```text
router ospf 1
 router-id 1.1.1.1
 network 10.0.12.0 0.0.0.3 area 0
 network 192.168.1.0 0.0.0.255 area 0
 passive-interface GigabitEthernet0/1
 default-information originate
 auto-cost reference-bandwidth 10000
!
interface GigabitEthernet0/0
 ip ospf cost 10
 ip ospf priority 255
 ip ospf network point-to-point
```

- `network` komutu wildcard mask ile eşleşen arayüzlerde OSPF'i açar ve o arayüzlerin ağlarını duyurur. Arayüz altında `ip ospf 1 area 0` aynı işi yapar.
- **Router ID** seçimi: `router-id` komutu → en yüksek loopback IP'si → en yüksek fiziksel arayüz IP'si. Değişiklik `clear ip ospf process` sonrası etkili olur.
- `passive-interface`, LAN arayüzünde Hello göndermeyi durdurur ama ağı duyurmaya devam eder.
- `default-information originate`, router'daki default route'u OSPF'e duyurur.
- `ip ospf network point-to-point`, iki router'lı Ethernet linkinde DR/BDR seçimini kaldırır.

Çok alanlı OSPF'te tüm area'lar area 0'a (backbone) bağlanır; area sınırındaki router **ABR**, başka protokollerden rota aktaran router **ASBR** olarak adlandırılır.

```text
show ip ospf neighbor
show ip ospf interface brief
show ip ospf database
show ip route ospf
show ip protocols
```

::: dikkat
`network` komutunda router'ın **kendi** arayüz adresi veya ağı yazılmalı. Day 53'te R2'de PC2'nin adresini (`10.0.2.100`) yazdığım için LAN duyurulmadı; komutu `10.0.2.1 0.0.0.0` olarak düzelttim.
:::

## EIGRP

EIGRP, Cisco tarafından geliştirilmiş (sonradan kısmen açılmış) gelişmiş bir distance vector protokolüdür. Komşuluk kurar, yalnızca değişiklikleri gönderir ve DUAL algoritmasıyla döngüsüz yedek yolları önceden hesaplar.

| Terim | Anlamı |
| --- | --- |
| Feasible distance (FD) | Router'ın hedefe toplam metric'i |
| Reported distance (RD) | Komşunun kendi hedefe metric'i |
| Successor | En düşük FD'li yol (tabloya girer) |
| Feasible successor | RD'si successor'ın FD'sinden küçük olan yedek yol; döngüsüz olduğu garanti |

Metric varsayılan olarak yoldaki **en düşük bant genişliği** ve **toplam gecikmeden** hesaplanır. EIGRP, `variance` komutuyla eşit olmayan maliyetli yollar arasında yük paylaşımı yapabilen tek IGP'dir.

```text
router eigrp 100
 network 10.0.0.0 0.0.0.255
 passive-interface GigabitEthernet0/1
 no auto-summary
 variance 2
```

AS numarası iki router'da aynı olmalıdır. Komşuluk için K değerleri de eşleşmelidir.

::: lab
[Day 25 — EIGRP](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-25-eigrp-configuration.md), [Day 26](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-26-ospf-part-1.md), [Day 27](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-27-ospf-part-2.md) ve [Day 28 — OSPF](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-28-ospf-part-3.md), [Day 53 — GRE üzerinden OSPF](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-53-gre-tunnels.md).
:::

## Kendini sına

1. Bir OSPF komşuluğu Init'te kalıyorsa ne anlaşılır?
2. DROther'lar birbirleriyle hangi durumdadır ve bu veri trafiğini engeller mi?
3. Reference bandwidth 100 Mbps iken Gigabit linkin maliyeti nedir? Neden sorundur?
4. EIGRP'de feasible successor koşulu nedir?

::: cevap
1\) Hello'lar tek yönlü gidiyor; karşı taraf benim Hello'mu almıyor veya parametreler uyuşmuyor. 2) 2-Way; hayır, veri routing table'daki next-hop'a doğrudan gider. 3) 1; FastEthernet ile aynı maliyet olduğundan hızlı ve yavaş link ayırt edilmez. 4) RD < successor'ın FD'si.
:::

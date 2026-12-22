# Ethernet, MAC adresleri ve ARP {#ethernet}

Ethernet, aynı yerel ağdaki iki cihaz arasında frame taşımanın kurallarıdır. Bu bölüm frame'in alanlarını, MAC adresinin yapısını, IP'nin yanında neden ayrıca MAC'e ihtiyaç duyulduğunu ve iki adres arasındaki köprüyü kuran ARP'yi anlatıyor.

## Ethernet II frame

| Alan | Boyut | Görevi |
| --- | --- | --- |
| Preamble | 7 byte | Alıcının saatini senkronize eder |
| SFD | 1 byte | Frame'in başladığını işaretler |
| Destination MAC | 6 byte | Yerel teslimat hedefi |
| Source MAC | 6 byte | Gönderen arayüz |
| EtherType | 2 byte | İçerikteki protokol: IPv4 `0x0800`, ARP `0x0806`, IPv6 `0x86DD` |
| Payload | 46–1500 byte | Taşınan paket; 46 byte'tan kısaysa dolgu eklenir |
| FCS | 4 byte | CRC-32 ile hata tespiti |

Frame boyutu 64–1518 byte olarak tanımlanır (14 byte başlık + 46–1500 byte veri + 4 byte FCS). Preamble ve SFD fiziksel katmanın parçası sayılır ve bu hesaba girmez. 802.1Q VLAN etiketi frame'e 4 byte daha ekler. Minimum 64 byte, CSMA/CD döneminde gönderenin çarpışmayı frame bitmeden fark edebilmesi için gereken süreden gelir.

FCS yalnızca hata **tespit eder**: bozuk frame düşürülür, düzeltilmez. Kaybı fark edip yeniden göndermek üst katmanların (örneğin TCP'nin) işidir.

::: soru
Ethernet dışında başka frame türleri var mı? Bu frame'e Ethernet protokolü olduğu için mi Ethernet frame diyoruz?
:::

Evet: frame, onu tanımlayan L2 protokolünün adını alır. Wi-Fi'de 802.11 frame'i (üç-dört adres alanı taşır), seri linklerde PPP veya HDLC frame'i kullanılır. PPP gibi point-to-point protokollerde karşıda tek bir cihaz olduğu için MAC adresi alanı yoktur.

## MAC adresinin yapısı

MAC adresi 48 bittir ve genellikle `0060.471C.1D19` veya `00:60:47:1C:1D:19` biçiminde yazılır. İlk 24 bit üreticinin IEEE'den aldığı **OUI**'dir, kalan 24 bit üreticinin cihaza verdiği seri numarasıdır.

::: soru
LAA ve UAA nedir? Bir cihazın her arayüzünün ayrı MAC adresi mi var?
:::

| Tür | Anlamı | İlk byte'ın 2. biti (U/L) |
| --- | --- | --- |
| UAA (Universally Administered) | Üreticinin verdiği, küresel benzersiz olması amaçlanan adres (BIA) | 0 |
| LAA (Locally Administered) | Yöneticinin veya yazılımın elle verdiği adres | 1 |

İlk byte'ın en düşük biti (I/G) adresin unicast (0) veya multicast/broadcast (1) olduğunu gösterir. Örneğin `02-xx-xx-...` ile başlayan bir adres LAA'dır. Telefonların Wi-Fi'de kullandığı rastgele MAC adresleri ve sanal makine arayüzleri genellikle LAA'dır.

Her **Ethernet arayüzünün** kendi MAC adresi vardır: bir router'ın G0/0 ve G0/1 portları farklı MAC'lere sahiptir; bir PC'nin kablolu ve kablosuz kartları da öyle. Switch'in her portunun da bir MAC'i olur, ama bu adresler kullanıcı frame'lerinde kaynak olarak kullanılmaz; STP BPDU'ları gibi kontrol mesajlarında görünür. Switch'in yönetim arayüzü (SVI) ayrıca bir MAC kullanır. Arayüze `mac-address` komutuyla LAA atanabilir; bu labda HSRP sanal MAC'i veya IPv6 EUI-64'te görülen durumlar bu adreslerin nereden geldiğini anlamak için önemlidir.

::: dikkat
MAC adresleri benzersiz olmak üzere tasarlanır ama garanti değildir: sanal arayüzler, LAA ve MAC spoofing aynı adresi iki cihazda görünür kılabilir. Aynı VLAN'da iki porttan aynı kaynak MAC görülürse switch tablosu sürekli değişir (**MAC flapping**). Port security bu riski azaltır.
:::

## Switch MAC tablosu

Switch her frame'in **kaynak** MAC'ini öğrenir ve geldiği portla tablosuna yazar. **Hedef** MAC'e göre iletir:

- Hedef tabloda varsa yalnızca o porta gönderir (known unicast).
- Hedef tabloda yoksa geldiği port hariç VLAN'daki tüm portlara gönderir (unknown unicast flooding).
- Broadcast (`FFFF.FFFF.FFFF`) ve çoğu multicast her zaman flood edilir.

Öğrenilen dinamik girdiler varsayılan 300 saniye trafik görülmezse silinir (`show mac address-table`).

## MAC neden, IP neden?

::: soru
Bütün ağı baştan sona IP adresleri ve routing üzerine kursak olmaz mıydı? Neden LAN'da ayrıca MAC adresine ihtiyaç var?
:::

İki adres farklı soruları cevaplar:

- **IP adresi hiyerarşiktir.** `192.168.2.0/24` gibi bir prefix, binlerce hostu tek satırla özetler ve router'ların dünya ölçeğinde yol bulmasını sağlar. Adres, cihazın **nerede** olduğunu söyler.
- **MAC adresi düzdür.** Konum bilgisi taşımaz; yalnızca aynı yerel linkteki **hangi arayüze** teslim edileceğini söyler.

Bu ayrım L3'ü L2'den bağımsız kılar: IP paketi bir linkte Ethernet, sonraki linkte PPP, sonra Wi-Fi ile taşınabilir. Her link kendi yerel adreslemesini kullanır, IP değişmeden kalır. Tamamen IP tabanlı bir yerel teslimat mimarisi tasarlanabilirdi, ama o zaman her L2 teknolojisinin IP'ye özel olması gerekirdi; katmanlamanın getirdiği esneklik kaybolurdu.

```text
PC1 ── SW1 ── R1 ── SW2 ── PC2
192.168.1.10/24          192.168.2.20/24

1. link:  Kaynak MAC = PC1        Hedef MAC = R1 G0/0
2. link:  Kaynak MAC = R1 G0/1    Hedef MAC = PC2
Her iki linkte: Kaynak IP = 192.168.1.10   Hedef IP = 192.168.2.20
```

## ARP: IP'den MAC'e

PC1 bir paketi göndermeden önce şu kararı verir: hedef kendi subnet'imde mi? Değilse paket **default gateway**'e gidecektir. Her iki durumda da Ethernet frame'i oluşturmak için bir sonraki hop'un MAC adresi gerekir. ARP bu boşluğu doldurur:

1. **ARP Request** (broadcast, hedef MAC `FFFF.FFFF.FFFF`): "192.168.1.1 kimde? MAC'ini 192.168.1.10'a söylesin."
2. **ARP Reply** (unicast): "192.168.1.1 bende, MAC'im 0060.4767.BC01."
3. PC1 eşlemeyi ARP cache'ine yazar (`arp -a`; Cisco'da `show ip arp`).

::: not
ARP, hedef **uzak** olsa bile yalnızca **yerel next-hop** için çalışır. PC, internetteki bir sunucunun MAC adresini asla öğrenmez; yalnızca gateway'in MAC'ini öğrenir.
:::

IPv6'da ARP yoktur; aynı işi ICMPv6 tabanlı **Neighbor Discovery** (Neighbor Solicitation / Advertisement) yapar.

::: lab
[Day 06 — Ethernet LAN Switching](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-06-ethernet-lan-switching.md): MAC öğrenme ve ARP. [Day 49 — Port Security](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-49-port-security.md): MAC adresi değiştirerek ihlal oluşturma.
:::

## Kendini sına

1. Bir switch, hedef MAC'i tablosunda olmayan bir unicast frame'i ne yapar?
2. `02:1A:2B:3C:4D:5E` adresi UAA mı LAA mı?
3. PC1 uzak bir sunucuya ping atarken ARP ile kimin MAC adresini öğrenir?
4. Bozuk FCS'li bir frame'i kim yeniden gönderir?

::: cevap
1\) VLAN'daki, geldiği port hariç tüm portlara flood eder. 2) LAA; ilk byte `02`'nin U/L biti 1. 3) Default gateway'in. 4) Ethernet göndermez; frame düşürülür, gerekiyorsa TCP gibi üst katman tekrar gönderir.
:::

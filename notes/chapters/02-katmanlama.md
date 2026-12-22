# Katmanlama ve encapsulation {#katmanlama}

Ağ protokolleri katmanlar halinde tasarlanır: her katman yalnızca kendi problemini çözer ve üstündeki katmana bir hizmet sunar. Bu ayrım sayesinde aynı web sayfası Wi-Fi, Ethernet veya fiber üzerinden değişmeden taşınabilir.

## TCP/IP modeli

| Katman | PDU | Sorumluluk | Örnek |
| --- | --- | --- | --- |
| Application (L5–7) | Data | Uygulamanın konuştuğu dil | HTTP, DNS, SSH |
| Transport (L4) | Segment / datagram | Süreçten sürece iletişim, port numaraları | TCP, UDP |
| Network (L3) | Packet | Ağlar arası uçtan uca adresleme ve yönlendirme | IPv4, IPv6 |
| Data Link (L2) | Frame | Aynı link üzerindeki komşuya teslimat | Ethernet, 802.11, PPP |
| Physical (L1) | Bit | Sinyalin ortam üzerinden iletimi | Bakır, fiber, radyo |

OSI modeli L5 Session ve L6 Presentation katmanlarını ayrı sayar; TCP/IP bunları uygulama katmanında birleştirir. CCNA'da cihazları ve protokolleri anlatırken OSI numaraları kullanılır: "L2 switch", "L3 switch", "L4 port" gibi.

## Encapsulation ve de-encapsulation

Gönderen tarafta her katman üstten aldığı veriye kendi başlığını ekler:

```text
[ Ethernet header | IP header | TCP header | HTTP verisi | Ethernet FCS ]
   L2               L3          L4           L7            L2 trailer
```

Alıcı tarafta işlem tersine işler: her katman kendi başlığını okuyup kaldırır ve içeriği bir üst katmana verir. Bir katmanın başlığı, bir üst katmanın kim olduğunu söyleyen bir alan taşır: Ethernet'te **EtherType** (IPv4 için `0x0800`), IP'de **Protocol** (TCP için 6), TCP/UDP'de **port numarası** (HTTPS için 443).

## Uçtan uca ve hop-to-hop

Katmanlamanın en önemli sonucu, adreslerin iki farklı kapsamda çalışmasıdır:

| Kapsam | Katman | Yolculuk boyunca |
| --- | --- | --- |
| Uçtan uca | L3 (IP) ve L4 (port) | Kaynak ve hedef değişmez (NAT hariç) |
| Hop-to-hop | L2 (MAC) | Her router'da frame yeniden oluşturulur, MAC'ler değişir |

Router bir frame aldığında L2 başlığını atar, IP başlığına bakarak yönlendirme kararı verir, TTL'yi bir azaltır ve paketi çıkış linkine uygun yeni bir L2 başlığıyla gönderir. Switch ise normal L2 iletimde frame'in MAC adreslerini değiştirmez.

## Kargo benzetmesi ve sınırları

::: soru
Kargo benzetmesinde Ethernet tam olarak nereye oturuyor?
:::

Divriği'deki bir sahaftan Mudanya'daki bir eve kitap gönderildiğini düşün. Paketin üzerindeki **nihai teslimat adresi** IP hedef adresine benzer ve yol boyunca değişmez. Divriği → Sivas → Ankara → Bursa → Mudanya aktarma merkezlerinin her biri, bir sonraki merkezi kendi tablosuna bakarak seçer; bu router'ın routing table'ı kullanmasıdır. İki merkez arasındaki **taşıma fişi** ise yalnızca o aşama için geçerlidir ve her merkezde yenisi kesilir: bu Layer 2 adreslemedir.

Ethernet bu benzetmede aktarma merkezi değil, **iki komşu merkez arasındaki taşıma kurallarıdır**: kamyonun nasıl yükleneceği, fişin nasıl yazılacağı. Merkezlerin kendisi router'lardır.

::: dikkat
Benzetme sınırlıdır: IP adresi NAT ile değişebilir; MAC adresi bir kamyon plakası değildir; iki router arasında Ethernet yerine PPP gibi MAC adresi kullanmayan bir L2 protokolü olabilir. Akılda tutulacak fikir yalnızca "uçtan uca hedef" ile "yerel teslimat adresinin" ayrı olmasıdır.
:::

## Packet Tracer'da In Layers / Out Layers

Simulation Mode'da bir PDU'ya tıklandığında iki sütun görünür:

- **In Layers:** Cihazın aldığı PDU'yu katman katman nasıl işlediği.
- **Out Layers:** Cihazın gönderdiği PDU'nun katmanları.

Bir switch'te iki sütundaki MAC adresleri aynıdır; yalnızca giriş ve çıkış portu değişir. Bir router'da In Layers'daki L2 başlığı alınan frame'e, Out Layers'daki L2 başlığı yeni oluşturulan frame'e aittir: kaynak MAC router'ın çıkış arayüzü, hedef MAC bir sonraki hop olur. L3'teki kaynak ve hedef IP aynı kalır, TTL bir azalır.

::: lab
[Day 03 — OSI Model](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-03-osi-model.md) ve [Day 12 — Life of a Packet](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-12-life-of-a-packet.md): katmanlar ve her hop'ta değişen başlıklar.
:::

## Kendini sına

1. Ethernet'teki EtherType ile IP'deki Protocol alanı hangi farklı soruları cevaplar?
2. Bir paket üç router'dan geçerken hangi alanlar değişir, hangileri değişmez?
3. Switch'te In Layers ve Out Layers'daki MAC adresleri neden aynıdır?

::: cevap
1\) EtherType frame'in içinde hangi L3 protokolü olduğunu (IPv4/ARP/IPv6), Protocol paketin içinde hangi L4 protokolü olduğunu (TCP/UDP/ICMP/OSPF) söyler. 2) Her hop'ta kaynak/hedef MAC değişir, TTL azalır ve IPv4 checksum yeniden hesaplanır; kaynak/hedef IP ve portlar NAT yoksa değişmez. 3) Switch frame'i yeniden oluşturmaz, yalnızca doğru porta iletir.
:::

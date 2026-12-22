# WAN, VPN, MPLS ve GRE {#wan}

Bir şirketin şubelerini birbirine ve internete bağlayan ağlara WAN denir. Bu bölüm VPN'in neden gerektiğini, site-to-site ve remote-access VPN'leri, MPLS'in nasıl çalıştığını ve GRE tünellerini anlatıyor.

::: soru
VPN'den ve özellikle MPLS'ten hiçbir şey anlamadım. Bunlara neden gerek var ve nasıl çalışıyorlar?
:::

## Problem

İstanbul ve Ankara ofislerinin LAN'ları `10.0.1.0/24` ve `10.0.2.0/24`. İki ofis birbirine nasıl bağlanır?

| Seçenek | Artı | Eksi |
| --- | --- | --- |
| Kiralık hat (leased line) | Özel, garantili | Pahalı, esnek değil |
| İnternet | Ucuz, her yerde | Private adresler yönlendirilmez, trafik şifresiz |
| Servis sağlayıcının MPLS ağı | Garantili performans, kurum içi gibi | İnternetten pahalı |

İnternet üzerinden bağlanmanın iki engeli var: private adresler internette yönlendirilmez ve trafik başkalarının ağlarından açık metin geçer. **VPN** bu iki engeli tünel ve şifreleme ile aşar.

## Site-to-site VPN

İki ofisin router'ları (veya güvenlik duvarları) arasında kalıcı bir **IPsec** tüneli kurulur. Ofisteki cihazlar VPN'in varlığından habersizdir.

```text
PC1 10.0.1.10 → PC2 10.0.2.20

İstanbul router'ı paketi şifreler ve yeni bir IP başlığıyla sarar:
[ Yeni IP: 198.51.100.1 → 203.0.113.1 | ESP | şifreli (orijinal IP paketi) ]

İnternet yalnızca dış başlığı görür ve paketi Ankara'ya yönlendirir.
Ankara router'ı dış başlığı atar, şifreyi çözer ve orijinal paketi LAN'a iletir.
```

IPsec gizlilik (şifreleme), bütünlük (değiştirilmediğinin kontrolü) ve kimlik doğrulama sağlar. Standart IPsec yalnızca unicast taşır; OSPF gibi multicast kullanan routing protokolleri için **GRE over IPsec** veya Cisco **DMVPN** kullanılır.

## Remote-access VPN

Evden veya yoldan çalışan bir kullanıcının cihazı, üzerindeki VPN istemcisiyle (örneğin Cisco AnyConnect) şirketin VPN sunucusuna bağlanır. Genellikle **TLS** kullanılır. Kullanıcıya şirket ağından bir iç adres verilir ve trafiği tünelden gider.

| | Site-to-site | Remote-access |
| --- | --- | --- |
| Uçlar | İki ağ cihazı | Kullanıcı cihazı ↔ VPN sunucusu |
| Süreklilik | Kalıcı | Kullanıcı bağlandığında |
| Protokol | Genellikle IPsec | Genellikle TLS (veya IPsec) |
| Son kullanıcı | Fark etmez | Yazılım çalıştırır |

## MPLS

MPLS bir şifreleme veya VPN protokolü değil, **servis sağlayıcının kendi ağı içinde paket iletme yöntemidir**.

Normal IP routing'de her router her paket için hedef IP'yle routing table'da longest prefix match yapar. MPLS'te ise paket servis sağlayıcı ağına girerken bir **etiket** (label) alır. Ağ içindeki router'lar (**P** router'lar) IP başlığına bakmaz; yalnızca etikete bakar, etiketi değiştirir ve paketi iletir. Ağdan çıkışta etiket kaldırılır.

| Rol | Ad | Görevi |
| --- | --- | --- |
| CE | Customer Edge | Müşterinin router'ı; MPLS'ten habersiz |
| PE | Provider Edge | Etiketi ekler/kaldırır; müşteriye bakar |
| P | Provider | Yalnızca etikete göre iletir |

### MPLS VPN

Asıl değer **MPLS Layer 3 VPN**'dedir. Servis sağlayıcı, aynı altyapı üzerinde yüzlerce müşteriyi birbirinden ayırır. A şirketi de B şirketi de `10.0.0.0/8` kullanabilir; PE router'larda her müşteri için ayrı bir **VRF** (ayrı routing table) tutulur ve paketler iki katmanlı etiketle taşınır: dış etiket PE'ye gitmek için, iç etiket hangi müşterinin VRF'ine ait olduğunu söylemek için. Müşterinin CE router'ı PE ile OSPF, EIGRP veya BGP konuşarak rotalarını paylaşır; sağlayıcı bu rotaları diğer şubelerine taşır.

::: soru
MPLS VPN de IPsec gibi şifreli mi?
:::

Hayır. MPLS VPN'deki "private" kelimesi şifrelemeden değil, **ayrımdan** gelir: müşterinin trafiği diğer müşterilerin ve internetin trafiğinden VRF'ler ve etiketlerle ayrılır, ama sağlayıcının ağında açık metin taşınır. Şifreleme isteniyorsa MPLS üzerinden ayrıca IPsec kurulur.

| | Site-to-site IPsec | Remote-access | MPLS L3 VPN |
| --- | --- | --- | --- |
| Taşıyan ağ | İnternet | İnternet | Sağlayıcının MPLS ağı |
| Kim kurar | Müşteri | Müşteri | Sağlayıcı |
| Şifreleme | Var | Var | Yok (ayrım var) |
| Performans garantisi | Yok | Yok | SLA ile var |

**Metro Ethernet** ise sağlayıcının şubeler arasında Layer 2 Ethernet hizmeti sunmasıdır; şubeler aynı LAN'daymış gibi bağlanır. **SD-WAN**, MPLS, internet ve 4G/5G gibi birden çok WAN bağlantısını merkezi bir denetleyiciyle uygulama bazında yöneten yaklaşımdır.

## GRE tünelleri

GRE, bir protokolü başka bir protokolün içine saran basit bir tünel protokolüdür. İki uç arasında sanal bir point-to-point link kurar ve **multicast taşıyabildiği** için routing protokollerini tünel üzerinden çalıştırmayı sağlar. GRE şifreleme yapmaz.

```text
interface Tunnel10
 ip address 192.168.1.1 255.255.255.252
 tunnel source GigabitEthernet0/0/0
 tunnel destination 200.0.0.2
!
router ospf 1
 network 192.168.1.1 0.0.0.0 area 0
 network 10.0.1.1 0.0.0.0 area 0
ip route 0.0.0.0 0.0.0.0 100.0.0.1
```

GRE paketi 4 byte'lık GRE başlığı ve 20 byte'lık yeni IP başlığıyla sarar; tünel MTU'su bu yüzden 1476 olur. Tünel hedefine giden yol **tünelin kendisi üzerinden öğrenilmemelidir**; aksi halde router tünelin dış paketlerini tünele sokmaya çalışır ve tünel sürekli düşer (**recursive routing**). Day 53'te bunu önlemek için public arayüzleri OSPF'e eklemedim ve tünel hedefini default route ile öğrettim.

<figure><img src="../docs/assets/day-53-topology.svg" alt="Day 53 topolojisi"><figcaption>Day 53: servis sağlayıcı üzerinden R1–R2 GRE tüneli ve OSPF.</figcaption></figure>

::: lab
[Day 53 — GRE Tunnels](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-53-gre-tunnels.md).
:::

## Kendini sına

1. Site-to-site VPN'de ofisteki PC'ler VPN'in farkında mıdır?
2. MPLS ağındaki P router'ları neye bakarak iletir?
3. İki müşteri aynı private adresleri kullanıyorsa MPLS VPN onları nasıl ayırır?
4. GRE neden tek başına güvenli değildir?

::: cevap
1\) Hayır; tüneli router'lar kurar. 2) Etikete. 3) PE'lerde müşteri başına VRF ve iç etiketlerle. 4) Şifreleme yapmaz; trafik açık metin taşınır.
:::

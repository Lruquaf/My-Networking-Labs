# Day 53 — GRE Tüneli

Bu labda servis sağlayıcı ağı üzerinden bağlanan iki ofis router'ı (R1, R2) arasında bir GRE tüneli kurdum. Ardından OSPF'i tünel arayüzlerinde çalıştırarak iki ofisin LAN'larını birbirine duyurdum. Servis sağlayıcı router'ları ofis ağlarını bilmiyor; ofisler arası trafik tünel içinde, sağlayıcının yalnızca bildiği public adreslerle taşınıyor.

| Alan | Açıklama |
| --- | --- |
| Lab dosyası | [Day 53 Lab - GRE Tunnels.pkt](../../labs/Day%2053%20Lab%20-%20GRE%20Tunnels.pkt) |
| Konu | GRE tünel arayüzü, tunnel source/destination, tünel üzerinden OSPF |
| Ortam | Cisco Packet Tracer 9.0.1 |
| Cihazlar | Dört Cisco 2911 (ikisi servis sağlayıcı), iki 2960-24TT ve iki PC |
| Tünel ağı | `192.168.1.0/30` |

## Topoloji

![Day 53 — Servis sağlayıcı üzerinden R1–R2 GRE tüneli](../assets/day-53-topology.svg)

| Birinci uç | İkinci uç | Ağ |
| --- | --- | --- |
| PC1 — SW1 — R1 G0/0 | Office A LAN | `10.0.1.0/24` (R1 `.1`, PC1 `.100`) |
| R1 G0/0/0 | SPR1 G0/0/0 | `100.0.0.0/30` (R1 `.2`, SPR1 `.1`) |
| SPR1 G0/0 | SPR2 G0/0 | `10.0.0.0/24` |
| SPR2 G0/0/0 | R2 G0/0/0 | `200.0.0.0/30` (SPR2 `.1`, R2 `.2`) |
| R2 G0/0 — SW2 — PC2 | Office B LAN | `10.0.2.0/24` (R2 `.1`, PC2 `.100`) |
| R1 Tunnel10 | R2 Tunnel10 | `192.168.1.0/30` |

SPR1 ve SPR2 hazır geldi ve aralarında EIGRP 12 çalıştırıyor. Sağlayıcı ağı `100.0.0.0/30` ve `200.0.0.0/30` ağlarını biliyor, ofis LAN'larını bilmiyor.

## 1. adım: Default route

R1 ve R2'nin tünelin karşı ucuna ulaşabilmesi için sağlayıcıya default route girdim:

```text
R1(config)# ip route 0.0.0.0 0.0.0.0 100.0.0.1
R2(config)# ip route 0.0.0.0 0.0.0.0 200.0.0.1
```

## 2. adım: GRE tüneli

R1:

```text
interface Tunnel10
 ip address 192.168.1.1 255.255.255.252
 tunnel source GigabitEthernet0/0/0
 tunnel destination 200.0.0.2
```

R2:

```text
interface Tunnel10
 ip address 192.168.1.2 255.255.255.252
 tunnel source GigabitEthernet0/0/0
 tunnel destination 100.0.0.2
```

| Komut | Anlamı |
| --- | --- |
| `tunnel source` | Dış (GRE) başlığın kaynak adresi; burada G0/0/0'ın public adresi |
| `tunnel destination` | Dış başlığın hedefi; karşı router'ın public adresi |
| `ip address` | Tünelin içindeki sanal point-to-point ağ |

Varsayılan tünel modu `gre ip`. GRE, orijinal IP paketini 4 baytlık GRE başlığı ve 20 baytlık yeni bir IP başlığıyla sarıyor. Bu 24 baytlık ek yük yüzünden tünel arayüzünün MTU'su otomatik olarak 1476 oldu (1500 − 24).

GRE tek başına şifreleme sağlamıyor; trafik sağlayıcı ağında açık metin olarak taşınıyor. Gerçek bir kurulumda GRE genellikle IPsec ile birlikte (GRE over IPsec) kullanılıyor.

Tünel ağına ilk olarak `/32` maske verdim, sonra `/30` olarak düzelttim. Tünel kurulduktan sonra R1'den `ping 192.168.1.2` attım; komut geçmişinde bu ping'i iki kez çalıştırdığımı görüyorum.

## 3. adım: Tünel üzerinden OSPF

R1:

```text
router ospf 1
 network 192.168.1.1 0.0.0.0 area 0
 network 10.0.1.1 0.0.0.0 area 0
 passive-interface GigabitEthernet0/0
```

R2:

```text
router ospf 1
 network 192.168.1.2 0.0.0.0 area 0
 network 10.0.2.1 0.0.0.0 area 0
 passive-interface GigabitEthernet0/0
```

OSPF yalnızca tünel arayüzünde ve LAN arayüzünde açık; public arayüzler (G0/0/0) OSPF'e dahil değil. Komşuluk tünel içinden kuruluyor ve LAN'lar karşı tarafa `Tunnel10` üzerinden öğreniliyor. LAN arayüzleri passive: OSPF hello göndermiyor ama ağları duyuruluyor.

R2'de ilk olarak `network 10.0.2.100 0.0.0.0 area 0` yazdım. Bu PC2'nin adresi, R2'nin değil; hiçbir R2 arayüzüyle eşleşmediği için LAN duyurulmadı. Satırı silip `10.0.2.1` olarak düzelttim.

### Neden public arayüzler OSPF'e eklenmedi

Tünel hedefi (`200.0.0.2`) OSPF ile tünel üzerinden öğrenilseydi router, tünelin dış paketlerini de tünele yönlendirmeye çalışırdı. Bu "recursive routing" hatası tünelin sürekli inip kalkmasına yol açıyor. Hedefin default route ile fiziksel arayüzden bilinmesi bunu önlüyor.

## Beklenen yönlendirme

R1'in yönlendirme tablosunda:

| Ağ | Kaynak | Çıkış |
| --- | --- | --- |
| `10.0.1.0/24` | Connected | G0/0 |
| `10.0.2.0/24` | OSPF (O) | Tunnel10, `192.168.1.2` |
| `192.168.1.0/30` | Connected | Tunnel10 |
| `0.0.0.0/0` | Static | `100.0.0.1` |

PC1'den PC2'ye giden paket R1'de GRE ile sarılıyor (dış başlık `100.0.0.2 → 200.0.0.2`), sağlayıcı ağında bu dış adreslere göre yönlendiriliyor ve R2'de açılıyor.

Komut geçmişinde R1'de `show ip route` ile tabloyu kontrol ettiğimi görüyorum; PC1–PC2 ping'i komut geçmişinde yok ve çıktılar dosyada saklanmadığından uçtan uca bağlantıyı beklenen davranış olarak yazdım.

## Kontroller

```text
show interfaces Tunnel10
show ip ospf neighbor
show ip route ospf
ping 10.0.2.100 source 10.0.1.1
```

## Kalıcılık

SPR1 ve SPR2'nin startup-config'i running-config ile aynı. R1 ve R2'de tünel arayüzü, OSPF ve default route yalnızca running-config'de. İki router'da `copy running-config startup-config` gerekiyor.

## Öğrendiklerim

- GRE tünelinin iki uzak siteyi sanal bir point-to-point link ile bağladığını uyguladım.
- `tunnel source` ve `tunnel destination` adreslerinin dış başlıkta kullanıldığını öğrendim.
- GRE ek yükünün tünel MTU'sunu 1476'ya düşürdüğünü gördüm.
- Servis sağlayıcının ofis ağlarını bilmeden trafiği taşıyabildiğini değerlendirdim.
- OSPF'i tünel üzerinden çalıştırırken public arayüzleri dışarıda tutmanın recursive routing'i önlediğini öğrendim.
- OSPF `network` komutunda router'ın kendi adresinin kullanılması gerektiğini R2'deki hatayla fark ettim.

## Sonuç

R1 ile R2 arasında servis sağlayıcı üzerinden bir GRE tüneli kurdum ve OSPF'i tünel ile LAN arayüzlerinde çalıştırdım. İki ofisin LAN'ları birbirine tünel üzerinden duyuruluyor. PC1–PC2 bağlantısının ping ile doğrulanması ve iki router'ın konfigürasyonunun kaydedilmesi açık kalan adımlar.

## Kaynaklar

- [RFC 2784 — Generic Routing Encapsulation (GRE)](https://www.rfc-editor.org/rfc/rfc2784.html)
- [Cisco — GRE Tunnel Keepalives and Recursive Routing](https://www.cisco.com/c/en/us/support/docs/ip/generic-routing-encapsulation-gre/63760-gre-keepalives-63760.html)

[Önceki lab](day-52-stp-hsrp-synchronization.md) · [Lab kataloğu](../../README.md) · [Sonraki lab: Wireless LANs](day-58-wireless-lans.md)

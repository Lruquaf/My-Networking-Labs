# Day 33 — IPv6 Statik Rotalar ve Floating Yedek Yol

Bu labda üç router'lı bir IPv6 ağında yönlendirmeyi açtım, PC'lerin adreslerini SLAAC ile otomatik aldırdım ve iki LAN arasında statik rotalar yazdım. Görev, R1 ile R3 arasındaki doğrudan yolun birincil, R2 üzerinden giden seri yolun ise yalnızca yedek olarak kullanılmasını istiyordu. Bunu yedek rotalara daha yüksek administrative distance vererek floating static route şeklinde kurdum.

| Alan | Açıklama |
| --- | --- |
| Lab dosyası | [Day 33 Lab - IPv6 Static Routes.pkt](../../labs/Day%2033%20Lab%20-%20IPv6%20Static%20Routes.pkt) |
| Konu | IPv6 statik rota türleri, SLAAC, link-local next hop ve floating static route |
| Ortam | Cisco Packet Tracer 9.0.1 |
| Cihazlar | Üç Cisco 2911, iki 2960-24TT ve iki PC |
| LAN'lar | `2001:db8:0:1::/64` (R1), `2001:db8:0:3::/64` (R3) |
| Router arası | R1–R3 `2001:db8:0:13::/64`; seri linkler yalnızca link-local |

## Topoloji

![Day 33 — Birincil Ethernet yolu ve R2 üzerinden seri yedek yol](../assets/day-33-topology.svg)

| Birinci uç | İkinci uç | Kablo | İşlev |
| --- | --- | --- | --- |
| R1 G0/0 | SW1 G0/1 | Straight-through | PC1 LAN'ı |
| R3 G0/0 | SW2 G0/1 | Straight-through | PC2 LAN'ı |
| SW1 F0/1 | PC1 F0 | Straight-through | PC1 erişim portu |
| SW2 F0/1 | PC2 F0 | Straight-through | PC2 erişim portu |
| R1 S0/0/0 | R2 S0/0/0 | Serial | Yedek yolun ilk ayağı |
| R2 S0/0/1 | R3 S0/0/0 | Serial | Yedek yolun ikinci ayağı |

R2'nin iki seri arayüzünde `clock rate 64000` var; R2 iki seri linkin de DCE ucu.

### Kayıtlı dosyada R1–R3 kablosu yok

Lab notlarında ve arayüz etiketlerinde R1 G0/1 ile R3 G0/1 arasında `2001:db8:0:13::/64` linki çizili. İki arayüzün de IPv6 adresi tanımlı (`::1` ve `::2`). Ancak kaydedilmiş dosyanın bağlantı listesinde bu kablo bulunmuyor; topolojide kesikli çizgiyle gösterdim.

Bu durumda kaydedilmiş haliyle birincil rotanın next hop'u (`2001:db8:0:13::2`) erişilemez ve R1/R3 trafiği floating yedek rota üzerinden R2'ye yönlendirmek zorunda kalır. Kablonun yedek yolu denemek için mi çıkarıldığını yoksa hiç bağlanmadığını dosyadan anlayamıyorum. Birincil yolun davranışını görmek için kablonun yeniden takılıp routing table'ın tekrar kontrol edilmesi gerekiyor.

## Adres planı

| Cihaz / arayüz | IPv6 | Not |
| --- | --- | --- |
| R1 G0/0 | `2001:db8:0:1::1/64` | PC1 LAN gateway'i |
| R1 G0/1 | `2001:db8:0:13::1/64` | R3'e doğrudan link |
| R3 G0/0 | `2001:db8:0:3::1/64` | PC2 LAN gateway'i |
| R3 G0/1 | `2001:db8:0:13::2/64` | R1'e doğrudan link |
| R1 S0/0/0 | `fe80::202:4aff:fe23:e201` | Yalnızca link-local |
| R2 S0/0/0, S0/0/1 | `fe80::20b:beff:fed7:4901` | Yalnızca link-local |
| R3 S0/0/0 | `fe80::290:2bff:fecc:a101` | Yalnızca link-local |

Router'ların adresleri hazır geldi. Görevin bana bıraktığı kısım yönlendirmeyi açmak, PC adreslerini otomatik aldırmak ve rotaları yazmaktı.

### Seri arayüzlerin link-local adresi

Seri arayüzlerin Ethernet gibi bir MAC adresi yok. IOS bu arayüzlerde EUI-64 için router'ın ilk Ethernet arayüzünün MAC'ini kullanıyor. Bu yüzden:

- R1 S0/0/0'ın link-local adresi R1 G0/0 ile aynı: `fe80::202:4aff:fe23:e201`.
- R2'nin iki seri arayüzü aynı link-local adresi taşıyor: `fe80::20b:beff:fed7:4901`.

İki farklı arayüzde aynı link-local adresin bulunması bir çakışma değil. Link-local adres yalnızca kendi linkinde anlamlı; komşu router hangi arayüzden geldiğine göre doğru R2 arayüzüne ulaşıyor. Statik rotada çıkış arayüzünün zorunlu olmasının sebebi de bu.

## Yönlendirmeyi açma

Her router'da:

```text
ipv6 unicast-routing
```

Bu komut olmadan router'lar IPv6 paketlerini arayüzler arasında iletmiyor ve LAN'lara Router Advertisement göndermiyor. R3'te komutu `ipv u` kısaltmasıyla girdim; IOS bunu `ipv6 unicast-routing` olarak tamamladı.

## SLAAC ile PC adresleri

PC'lerde IPv6 ayarını otomatik moda aldım. PC'ler router'ın gönderdiği Router Advertisement'tan prefix'i aldı, interface ID'yi de kendi MAC adreslerinden EUI-64 ile üretti.

| PC | MAC | SLAAC adresi | Gateway |
| --- | --- | --- | --- |
| PC1 | `000A.414D.1BBC` | `2001:db8:0:1:20a:41ff:fe4d:1bbc/64` | `fe80::202:4aff:fe23:e201` (R1 G0/0) |
| PC2 | `0040.0B69.9B18` | `2001:db8:0:3:240:bff:fe69:9b18/64` | `fe80::290:2bff:fecc:a101` (R3 G0/0) |

Görevin "her PC'de hangi adres oluştu?" sorusunun cevabı bu tablo. Prefix router'dan, interface ID PC'nin kendi MAC adresinden geliyor. SLAAC ile alınan gateway, router'ın global adresi değil, RA'yı gönderen arayüzün link-local adresi.

## Statik rotalar

R1:

```text
ipv6 route 2001:DB8:0:3::/64 GigabitEthernet0/1 2001:DB8:0:13::2
ipv6 route 2001:DB8:0:3::/64 Serial0/0/0 FE80::20B:BEFF:FED7:4901 3
```

R3:

```text
ipv6 route 2001:DB8:0:1::/64 GigabitEthernet0/1 2001:DB8:0:13::1
ipv6 route 2001:DB8:0:1::/64 Serial0/0/0 FE80::20B:BEFF:FED7:4901 3
```

R2:

```text
ipv6 route 2001:DB8:0:1::/64 Serial0/0/0 FE80::202:4AFF:FE23:E201
ipv6 route 2001:DB8:0:3::/64 Serial0/0/1 FE80::290:2BFF:FECC:A101
```

| Rota türü | Örnek | Kullandığım yer |
| --- | --- | --- |
| Fully specified (arayüz + global next hop) | `G0/1 2001:db8:0:13::2` | R1/R3 birincil rota |
| Arayüz + link-local next hop | `S0/0/0 fe80::...` | Seri linklerdeki tüm rotalar |
| Floating | Sonda `3` AD değeri | R1/R3 yedek rota |

Statik rotanın varsayılan AD değeri 1. Yedek rotalara 3 verdiğim için aynı prefix'e iki rota olduğunda routing table'a birincil rota giriyor. Birincil rota geçersiz kalırsa (çıkış arayüzü düşerse) AD 3'lü rota devreye giriyor. R2'de yedek kavramı yok; iki LAN'a giden tek yolunu biliyor.

### Komut geçmişinden düzeltmeler

- R1'in birincil rotasını ilk önce yanlış çıkış arayüzüyle (`g0/0`, yani LAN tarafı) yazmışım. `show ipv6 route` ile kontrol ettikten sonra doğru arayüzle (`g0/1`) yeniden girdim ve yanlış rotayı `no ipv6 route ...` ile sildim.
- R3'te ilk denemede next hop adresini `2001:db8:0.13::1` şeklinde nokta ile yazmışım; adres geçersiz olduğundan komutu düzeltip tekrar girdim.
- R2'de PC2 LAN'ına giden rotayı önce yanlış seri arayüzden (`s0/0/0`) tanımladım. R3'e bakan arayüz `s0/0/1` olduğu için rotayı silip doğru arayüzle yeniden yazdım.

Bu düzeltmelerin üçü de seri linklerde link-local next hop kullanılırken çıkış arayüzünün ne kadar belirleyici olduğunu gösteriyor: yanlış arayüzle yazılan rota, adres doğru olsa bile yanlış linkte komşu arar.

## Kontroller

```text
show ipv6 route
show ipv6 route static
show ipv6 interface brief
show ipv6 neighbors
```

PC1'de:

```text
ipconfig
ping 2001:db8:0:3:240:bff:fe69:9b18
tracert 2001:db8:0:3:240:bff:fe69:9b18
```

| Kontrol | Beklenen |
| --- | --- |
| R1–R3 kablosu takılıyken R1 `show ipv6 route` | `2001:db8:0:3::/64` için G0/1 üzerinden AD 1 rota |
| R1–R3 kablosu yokken | Aynı prefix için S0/0/0 üzerinden AD 3 rota |
| `tracert` | Kablo durumuna göre ikinci hop'un R3 veya R2 olması |

PC ping/tracert çıktıları dosyada saklanmadığından erişim sonucunu sayısal olarak belirtmiyorum.

## Kalıcılık

Üç router'ın startup-config'inde hazır gelen IPv6 adresleri var. `ipv6 unicast-routing` ve yazdığım statik rotaların hiçbiri kaydedilmemiş. Kontrollerden sonra her router'da `copy running-config startup-config` yapılmalı.

## Öğrendiklerim

- SLAAC'ta prefix'in RA'dan, interface ID'nin PC'nin MAC'inden geldiğini gördüm.
- SLAAC ile öğrenilen gateway'in router'ın link-local adresi olduğunu fark ettim.
- Seri arayüzlerin link-local adresini ilk Ethernet MAC'inden aldığını öğrendim.
- Fully specified, link-local next hop'lu ve floating IPv6 statik rotaları birlikte kullandım.
- Yanlış çıkış arayüzüyle yazılan rotaları routing table'dan tespit edip düzelttim.
- Floating route'un yalnızca birincil rota geçersiz olduğunda devreye girdiğini planladım.

## Sonuç

Üç router'da IPv6 yönlendirmeyi açtım, PC'lere SLAAC ile adres aldırdım ve iki LAN arasında birincil + floating yedek statik rotaları kurdum. Kaydedilmiş dosyada R1–R3 kablosu bulunmadığından trafik o haliyle yedek seri yolu kullanacak durumda. Kablonun tekrar bağlanıp birincil yolun doğrulanması, ping/tracert sonuçlarının alınması ve router ayarlarının kaydedilmesi açık kalan adımlar.

## Kaynaklar

- [RFC 4862 — IPv6 Stateless Address Autoconfiguration](https://www.rfc-editor.org/rfc/rfc4862.html)
- [RFC 4291 — IPv6 Addressing Architecture](https://www.rfc-editor.org/rfc/rfc4291.html)

[Önceki lab](day-32-ipv6-configuration-part-2.md) · [Lab kataloğu](../../README.md) · [Sonraki lab: Standard ACLs](day-34-standard-acls.md)

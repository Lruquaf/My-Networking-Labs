# Day 52 — STP ve HSRP Senkronizasyonu

Bu labda iki distribution switch (DSW1, DSW2) arasında VLAN başına yük paylaşımı kurdum. Her VLAN'da aynı switch'i hem STP root bridge hem HSRP active router yaptım: VLAN 10 için DSW1, VLAN 20 için DSW2. Böylece bir VLAN'daki trafik access switch'ten doğrudan o VLAN'ın gateway'ine gidiyor ve iki distribution switch arasındaki link gereksiz yere kullanılmıyor.

| Alan | Açıklama |
| --- | --- |
| Lab dosyası | [Day 52 Lab - STP & HSRP Synchronization.pkt](../../labs/Day%2052%20Lab%20-%20STP%20%26%20HSRP%20Synchronization.pkt) |
| Konu | STP root bridge, HSRP v2, priority, preempt, VLAN başına yük paylaşımı |
| Ortam | Cisco Packet Tracer 9.0.1 |
| Cihazlar | İki Catalyst 3650-24PS, iki 2960-24TT ve iki PC |
| VLAN 10 | `10.0.10.0/24`, sanal gateway `10.0.10.254` |
| VLAN 20 | `10.0.20.0/24`, sanal gateway `10.0.20.254` |

## Topoloji

![Day 52 — İki distribution, iki access switch ve VLAN başına root/active](../assets/day-52-topology.svg)

| Birinci uç | İkinci uç | Mod |
| --- | --- | --- |
| DSW1 G1/0/3 | DSW2 G1/0/3 | Trunk |
| ASW1 G0/1 / G0/2 | DSW1 G1/0/1 / DSW2 G1/0/2 | Trunk |
| ASW2 G0/1 / G0/2 | DSW2 G1/0/1 / DSW1 G1/0/2 | Trunk |
| ASW1 F0/1 | PC1 | Access VLAN 10 |
| ASW2 F0/1 | PC2 | Access VLAN 20 |

| Cihaz | VLAN 10 SVI | VLAN 20 SVI |
| --- | --- | --- |
| DSW1 | `10.0.10.1/24` | `10.0.20.1/24` |
| DSW2 | `10.0.10.2/24` | `10.0.20.2/24` |
| Sanal IP | `10.0.10.254` | `10.0.20.254` |

PC1 `10.0.10.10/24`, PC2 `10.0.20.10/24`. İki PC de gateway olarak sanal IP'yi kullanıyor.

## Hedef

| VLAN | STP root | STP secondary root | HSRP active | HSRP standby |
| --- | --- | --- | --- | --- |
| 10 | DSW1 | DSW2 | DSW1 | DSW2 |
| 20 | DSW2 | DSW1 | DSW2 | DSW1 |

## 1. adım: STP root bridge

DSW1:

```text
spanning-tree vlan 10 root primary
spanning-tree vlan 20 root secondary
```

DSW2:

```text
spanning-tree vlan 10 root secondary
spanning-tree vlan 20 root primary
```

Bu makrolar running-config'e priority değeri olarak yazılıyor:

| Switch | VLAN 10 priority | VLAN 20 priority |
| --- | --- | --- |
| DSW1 | 24576 | 28672 |
| DSW2 | 28672 | 24576 |

`root primary` priority'yi 24576'ya (veya mevcut root'un altına), `root secondary` 28672'ye çekiyor. Access switch'ler varsayılan 32768'de kaldığı için root seçimi distribution katmanında kalıyor.

Sonuç olarak ASW1'de VLAN 10 için G0/1 (DSW1'e) root port oluyor; VLAN 20 için G0/2 (DSW2'ye). ASW2'de de VLAN 10 trafiği G0/2 üzerinden DSW1'e, VLAN 20 trafiği G0/1 üzerinden DSW2'ye gidiyor. Kalan uplink o VLAN için blocking durumunda.

## 2. adım: HSRP

DSW1:

```text
interface Vlan10
 standby version 2
 standby 10 ip 10.0.10.254
 standby 10 priority 105
 standby 10 preempt
interface Vlan20
 standby version 2
 standby 20 ip 10.0.20.254
 standby 20 priority 95
 standby 20 preempt
```

DSW2:

```text
interface Vlan10
 standby version 2
 standby 10 ip 10.0.10.254
 standby 10 priority 95
 standby 10 preempt
interface Vlan20
 standby version 2
 standby 20 ip 10.0.20.254
 standby 20 priority 105
 standby 20 preempt
```

Varsayılan HSRP priority 100. Active router'a 105, standby'a 95 vererek seçimi açık hale getirdim. `preempt` olmadan priority'si yüksek switch, yeniden başladıktan sonra active rolünü geri almıyor; bu da STP root ile HSRP active'in zamanla ayrışmasına yol açabiliyor.

Group numarasını VLAN numarasıyla aynı seçtim. HSRP v2 group numaralarını 0–4095 arasında destekliyor ve sanal MAC adresi `0000.0C9F.Fxxx` formatında oluşuyor (VLAN 10 için `0000.0C9F.F00A`).

### Komut geçmişinden düzeltmeler

HSRP yapılandırması komut geçmişinde epey deneme içeriyor:

- DSW1 VLAN 10'da ilk `standby ip` satırını group numarası olmadan girdim; bu group 0 oluşturdu. `no standby 0 ip ...` ile silip `standby 10 ip ...` olarak yeniden girdim.
- Bir ara VLAN 10'a `.253` ve VLAN 20 adresleri yazdım; sanal IP iki switch'te aynı olmalı. Bunları `no standby ... ip` ile temizledim.
- `standby version 2` komutunu bazı arayüzlerde group'tan sonra girdim. Version değiştiğinde mevcut group'lar yeniden başlıyor; iki switch'te aynı version olmazsa birbirlerini göremiyorlar.

### Bulgu: DSW1 VLAN 20'de artık group 10

DSW1'in `interface Vlan20` konfigürasyonunun sonunda şu satır kalmış:

```text
 standby 10 preempt
```

VLAN 20 arayüzündeyken `standby 10 preempt` yazdığım için VLAN 20'de IP adresi olmayan ikinci bir HSRP group oluştu. Sanal IP'si olmadığı için çalışmıyor ama `show standby` çıktısını karıştırıyor. Temizlik için:

```text
interface Vlan20
 no standby 10
```

## Senkronizasyon neden önemli

VLAN 10'da STP root DSW2, HSRP active DSW1 olsaydı PC1'in gateway'e giden trafiği şu yolu izlerdi: ASW1 → DSW2 (root yönü) → DSW1 (active gateway). Her paket iki distribution arasındaki linki gereksiz yere kullanır. İki rol aynı switch'te olunca trafik ASW1'den doğrudan DSW1'e gidiyor.

## Kontroller

```text
show spanning-tree vlan 10
show spanning-tree vlan 20
show spanning-tree root
show standby brief
```

Komut geçmişinde iki switch'te `show standby brief` ve `show spanning-tree vlan` ile kontrol yaptığımı görüyorum. Çıktılar dosyada saklanmadığından son durumu konfigürasyondan değerlendirdim.

## Kalıcılık

ASW1 ve ASW2'nin startup-config'i running-config ile aynı. DSW1 ve DSW2'de STP priority ve HSRP ayarları yalnızca running-config'de.

Startup-config'te trunk portlarda `switchport trunk encapsulation dot1q` satırı var, running-config'te yok. 3650 yalnızca 802.1Q desteklediği için bu farkın etkisi yok; Packet Tracer'ın gösterim farkı olarak değerlendiriyorum. DSW1'deki artık group temizlendikten sonra iki distribution switch'te `copy running-config startup-config` gerekiyor.

## Öğrendiklerim

- `spanning-tree vlan ... root primary/secondary` makrolarının priority değerlerine nasıl çevrildiğini gördüm.
- VLAN başına farklı root bridge seçerek uplink'leri paylaştırdım.
- HSRP priority ve preempt ile active router seçimini kontrol ettim.
- STP root ile HSRP active'in aynı switch'te olmasının trafik yolunu kısalttığını değerlendirdim.
- HSRP v2'de group numarasını VLAN numarasıyla eşleştirmenin okunabilirlik sağladığını gördüm.
- Yanlış arayüzde girilen bir `standby` komutunun artık group bıraktığını fark ettim.

## Sonuç

VLAN 10 için DSW1'i, VLAN 20 için DSW2'yi hem STP root hem HSRP active yaptım. Secondary root ve standby rolleri diğer switch'te. DSW1 VLAN 20'deki artık `standby 10` group'unun silinmesi ve iki distribution switch'in kaydedilmesi açık kalan adımlar.

## Kaynaklar

- [RFC 2281 — Cisco Hot Standby Router Protocol (HSRP)](https://www.rfc-editor.org/rfc/rfc2281.html)
- [Cisco — Configuring HSRP (Catalyst 3650)](https://www.cisco.com/c/en/us/td/docs/switches/lan/catalyst3650/software/release/16-3/configuration_guide/b_163_consolidated_3650_cg/b_163_consolidated_3650_cg_chapter_0111111.html)

[Önceki lab](day-51-dynamic-arp-inspection.md) · [Lab kataloğu](../../README.md) · [Sonraki lab: GRE Tunnels](day-53-gre-tunnels.md)

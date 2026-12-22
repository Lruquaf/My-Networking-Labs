# First hop redundancy: HSRP {#hsrp}

Hostlar tek bir default gateway adresi bilir. O router arızalanırsa ağ ayakta olsa bile hostlar dışarı çıkamaz. FHRP (First Hop Redundancy Protocol) iki veya daha fazla router'ın tek bir **sanal gateway** adresini paylaşmasını sağlar.

## Sanal IP ve sanal MAC

HSRP'de bir grup router ortak bir sanal IP ve sanal MAC kullanır. Hostların gateway'i bu sanal IP'dir. Grubun **active** router'ı sanal IP'ye gelen ARP isteklerine sanal MAC ile cevap verir ve trafiği iletir; **standby** router Hello'larla active'i izler. Active susarsa standby sanal IP ve MAC'i devralır. Hostlar hiçbir şey fark etmez: gateway IP'si de MAC'i de aynı kalır. Yeni active router, switch'lerin MAC tablosunu güncellemek için gratuitous ARP gönderir.

| Protokol | Standart | Roller | Sanal MAC | Multicast |
| --- | --- | --- | --- | --- |
| HSRPv1 | Cisco | Active / Standby | `0000.0C07.ACxx` | `224.0.0.2` |
| HSRPv2 | Cisco | Active / Standby | `0000.0C9F.Fxxx` | `224.0.0.102` |
| VRRP | IETF | Master / Backup | `0000.5E00.01xx` | `224.0.0.18` |
| GLBP | Cisco | AVG / AVF | `0007.B400.xxyy` | `224.0.0.102` |

HSRP ve VRRP'de grup başına tek router trafik taşır; yük paylaşımı için farklı VLAN'larda farklı router'lar active yapılır. GLBP ise aynı grupta birden çok router'ın farklı sanal MAC'lerle aynı anda trafik taşımasını sağlar.

## Yapılandırma

```text
interface Vlan10
 ip address 10.0.10.1 255.255.255.0
 standby version 2
 standby 10 ip 10.0.10.254
 standby 10 priority 105
 standby 10 preempt
```

Diğer router'da aynı grup ve sanal IP, kendi adresi ve daha düşük priority ile yapılandırılır.

::: soru
`show standby brief` tablosundaki adresler ve preempt ne anlama geliyor?
:::

```text
DSW1# show standby brief
Interface   Grp  Pri P State    Active          Standby         Virtual IP
Vl10        10   105 P Active   local           10.0.10.2       10.0.10.254
Vl20        20   95  P Standby  10.0.20.2       local           10.0.20.254
```

| Sütun | Anlamı |
| --- | --- |
| Grp | HSRP grup numarası; iki router'da aynı olmalı |
| Pri | Priority (varsayılan 100); yüksek olan active olur, eşitse yüksek IP |
| P | Preempt açık |
| State | Bu router'ın gruptaki rolü |
| Active / Standby | O roldeki router'ın **gerçek** arayüz adresi; `local` = bu router |
| Virtual IP | Hostların gateway olarak kullandığı paylaşılan adres |

**Preempt**, priority'si daha yüksek bir router'ın active rolünü geri almasına izin verir. Preempt olmadan DSW1 yeniden başladığında, aradaki sürede active olan DSW2 active kalmaya devam eder. Bu yüzden priority ayarı tek başına yetmez; active olması istenen router'da `preempt` gerekir.

Tablodaki DSW1'in VLAN 10'da active, VLAN 20'de standby olması bilinçli bir tasarımdır: her VLAN'ın trafiği farklı router'a dağıtılır.

## STP ile senkronizasyon

Bir VLAN'da HSRP active router ile STP root bridge'in aynı switch olması gerekir. Aksi halde access switch'ten gelen trafik önce STP'nin seçtiği yoldan root'a, oradan iki distribution switch arasındaki linkten active gateway'e gider; her paket gereksiz bir hop daha yapar.

| VLAN | STP root | HSRP active |
| --- | --- | --- |
| 10 | DSW1 (`root primary`) | DSW1 (priority 105) |
| 20 | DSW2 (`root primary`) | DSW2 (priority 105) |

::: dikkat
Day 52'de DSW1'in VLAN 20 arayüzündeyken `standby 10 preempt` yazdığım için VLAN 20'de adresi olmayan fazladan bir grup 10 oluştu. `standby` komutlarında grup numarasının arayüzün grubuyla eşleştiğini kontrol et. Grup numarası yazılmazsa komut grup 0'a uygulanır.
:::

```text
show standby
show standby brief
show spanning-tree vlan 10
```

::: lab
[Day 29 — HSRP Configuration](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-29-hsrp-configuration.md), [Day 52 — STP & HSRP Synchronization](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-52-stp-hsrp-synchronization.md).
:::

<figure><img src="../docs/assets/day-52-topology.svg" alt="Day 52 topolojisi"><figcaption>Day 52: VLAN başına STP root ve HSRP active rolleri.</figcaption></figure>

## Kendini sına

1. Hostlar gateway olarak hangi adresi kullanır: active router'ın gerçek adresini mi, sanal IP'yi mi?
2. Preempt kapalıyken yüksek priority'li router yeniden başlarsa ne olur?
3. HSRPv2'de grup 10'un sanal MAC'i nedir?
4. HSRP ile yük paylaşımı nasıl yapılır?

::: cevap
1\) Sanal IP. 2) Standby olarak kalır; mevcut active rolünü korur. 3) `0000.0C9F.F00A`. 4) Farklı VLAN'larda (gruplarda) farklı router'ları active yaparak.
:::

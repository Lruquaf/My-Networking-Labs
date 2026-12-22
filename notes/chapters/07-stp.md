# Spanning Tree ve EtherChannel {#stp}

Yedekli switch bağlantıları bir link koptuğunda ağın çalışmaya devam etmesini sağlar, ama aynı zamanda Layer 2 döngüleri oluşturur. STP bu döngüleri bazı portları bloklayarak keser; EtherChannel ise birden çok linki tek bir mantıksal link gibi kullanarak yedekliliği bloklamadan sağlar.

## Layer 2 döngüleri neden tehlikeli?

Ethernet frame'inde TTL yoktur. Döngülü bir topolojide bir broadcast frame switch'ler arasında sonsuza kadar dolaşır ve her switch onu tekrar flood ettiği için sayısı katlanarak artar:

- **Broadcast storm:** Linkler ve CPU'lar dolar, ağ kullanılamaz hale gelir.
- **MAC flapping:** Aynı kaynak MAC farklı portlardan gelir, MAC tablosu sürekli değişir.
- **Frame kopyaları:** Hedef aynı frame'i birden çok kez alır.

## STP nasıl çalışır?

Switch'ler her 2 saniyede bir **BPDU** gönderir. Bu mesajlardaki bilgiyle döngüsüz bir ağaç seçilir:

1. **Root bridge seçimi:** En düşük **bridge ID** kazanır. Bridge ID = priority (varsayılan 32768 + VLAN ID, yani PVST+'ta VLAN 1 için 32769) + MAC adresi. Priority eşitse en düşük MAC kazanır.
2. **Root port (RP):** Root olmayan her switch'te root'a en düşük **path cost** ile ulaşan port. Eşitlikte komşunun bridge ID'si, sonra komşunun port ID'si belirler.
3. **Designated port (DP):** Her segmentte root'a en iyi yolu ilan eden port. Root bridge'in bütün portları DP'dir.
4. Geri kalan portlar **non-designated / alternate** olur ve bloklanır.

| Hız | Klasik cost | Long-mode cost |
| --- | --- | --- |
| 10 Mbps | 100 | 2 000 000 |
| 100 Mbps | 19 | 200 000 |
| 1 Gbps | 4 | 20 000 |
| 10 Gbps | 2 | 2 000 |

::: soru
Görselde bir switch'in root port'unun bağlı olduğu komşu port neden designated port oluyor?
:::

Bir segmentte root'a giden en iyi yolu sunan port o segmentin DP'sidir. B switch'inin RP'si A'ya bağlıysa, A'nın o porttaki teklifi zaten B'nin root'a en iyi yoludur; dolayısıyla o segmentte en iyi teklif A'nındır ve A'nın portu DP olur. Bir RP'nin karşısında DP olmaması, seçilen yolun aslında forwarding yapmaması anlamına gelirdi.

### Port durumları (802.1D)

| Durum | BPDU işler | MAC öğrenir | Veri iletir | Süre |
| --- | --- | --- | --- | --- |
| Blocking | Alır | Hayır | Hayır | Max Age 20 sn'ye kadar |
| Listening | Alır/gönderir | Hayır | Hayır | Forward Delay 15 sn |
| Learning | Alır/gönderir | Evet | Hayır | Forward Delay 15 sn |
| Forwarding | Evet | Evet | Evet | — |
| Disabled | — | — | — | Admin down |

Bloklu bir portun forwarding'e geçmesi 30–50 saniye sürebilir. Forwarding'den blocking'e geçiş ise hemen olur, çünkü döngüyü kesmek öncelikli.

## RSTP

RSTP (802.1w, Cisco'da Rapid PVST+) aynı mantığı korur ama yakınsamayı saniyelerin altına indirir:

- Durumlar üçe iner: **Discarding**, Learning, Forwarding.
- Roller: Root, Designated, **Alternate** (root'a yedek yol), **Backup** (aynı segmente yedek port).
- Point-to-point linklerde **proposal/agreement** ile timer beklemeden forwarding'e geçilir.
- Edge port (PortFast) doğrudan forwarding'e geçer.

```text
spanning-tree mode rapid-pvst
spanning-tree vlan 10 root primary
spanning-tree vlan 20 root secondary
```

`root primary` priority'yi 24576'ya (veya mevcut root'un altına), `root secondary` 28672'ye çeker. Priority 4096'nın katları olmak zorundadır, çünkü alt 12 bit VLAN ID için ayrılmıştır (extended system ID).

## PortFast, BPDU Guard ve BPDU Filter

| Özellik | Ne yapar | Porta BPDU gelirse |
| --- | --- | --- |
| PortFast | Uç cihaz portunu listening/learning beklemeden forwarding'e alır | Port normal STP portuna döner |
| BPDU Guard | Uç portta BPDU'yu ihlal sayar | Port **err-disabled** olur |
| BPDU Filter (arayüzde) | Portta BPDU gönderip almayı tamamen durdurur | BPDU **yok sayılır**; döngü riski |
| BPDU Filter (global, PortFast portlar) | PortFast portlarda BPDU göndermeyi durdurur | Port PortFast ve filter'ı bırakıp normal STP'ye döner |

::: soru
SW3'ün işaretli portu PortFast olmasaydı ve oraya bir switch bağlansaydı BPDU Filter'a yine ihtiyaç olur muydu? BPDU Filter ile BPDU Guard'ın farkı ne?
:::

Normal (PortFast olmayan) bir porta switch bağlandığında STP zaten devreye girer: port listening/learning'den geçer, BPDU'lar karşılaştırılır ve gerekirse port bloklanır. Ek bir mekanizmaya gerek yoktur. PortFast ve BPDU Guard, **uç cihaz** için tasarlanmış portlarda iki ihtiyacı karşılar: PC'nin hemen ağa girmesi ve oraya bir switch bağlanırsa portun kapanması.

BPDU Guard bir **koruma**dır: "Burada BPDU görmemeliyim; görürsem portu kapatırım." Arayüz seviyesindeki BPDU Filter ise bir **susturucudur**: "Bu portta STP konuşma." Yanlış yerde kullanılırsa STP döngüyü göremez. Bu yüzden servis sağlayıcı sınırı gibi özel durumlar dışında kullanılmaz.

```text
interface FastEthernet0/1
 switchport mode access
 spanning-tree portfast
 spanning-tree bpduguard enable
!
spanning-tree portfast default
spanning-tree portfast bpduguard default
```

err-disabled bir port `shutdown` / `no shutdown` ile veya `errdisable recovery cause bpduguard` ile kurtarılır.

::: dikkat
"PortFast STP'yi kapatır" yanlıştır. PortFast'li port BPDU göndermeye devam eder ve BPDU aldığında normal STP portu gibi davranır.
:::

## EtherChannel

STP iki switch arasındaki dört paralel linkten üçünü bloklar. EtherChannel bu dört linki tek bir mantıksal **port-channel** arayüzü yapar; STP onu tek link olarak görür ve hiçbirini bloklamaz. Trafik linkler arasında bir hash ile dağıtılır (kaynak/hedef MAC veya IP); tek bir akış her zaman aynı fiziksel linkten gider.

| Protokol | Mod | Kanal oluşur mu |
| --- | --- | --- |
| LACP (802.3ad, standart) | active ↔ active/passive | Evet (passive ↔ passive hayır) |
| PAgP (Cisco) | desirable ↔ desirable/auto | Evet (auto ↔ auto hayır) |
| Statik | on ↔ on | Evet, pazarlık yok |

```text
interface range GigabitEthernet0/1 - 2
 channel-group 1 mode active
interface Port-channel1
 switchport mode trunk
```

Kanaldaki bütün portların hızı, duplex'i, access VLAN'ı veya trunk ayarları (allowed VLAN, native VLAN) aynı olmalıdır. Layer 3 EtherChannel için port-channel arayüzünde `no switchport` ve IP adresi kullanılır.

```text
show etherchannel summary
show spanning-tree
show spanning-tree vlan 10
show interfaces status err-disabled
```

::: lab
[Day 20 — Analyzing STP](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-20-analyzing-stp.md), [Day 21 — Configuring Spanning Tree](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-21-configuring-spanning-tree.md), [Day 22 — Rapid STP](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-22-rapid-stp.md), [Day 23 — EtherChannel](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-23-etherchannel.md), [Day 52 — STP & HSRP](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-52-stp-hsrp-synchronization.md).
:::

## Kendini sına

1. VLAN 10'da tüm switch'ler varsayılan priority'deyse root bridge nasıl seçilir?
2. Listening ve Learning durumlarının farkı nedir?
3. BPDU Guard'lı porta bir switch bağlanırsa ne olur? Arayüzde BPDU Filter olsaydı?
4. LACP'de iki uç `passive` ise kanal oluşur mu?

::: cevap
1\) Priority'ler eşit (32778) olduğundan en düşük MAC adresli switch. 2) İkisinde de veri iletilmez; Learning'de MAC adresleri öğrenilir. 3) Port err-disabled olur; filter'da BPDU yok sayılır ve döngü oluşabilir. 4) Hayır; en az bir uç `active` olmalı.
:::

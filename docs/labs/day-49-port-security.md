# Day 49 — Port Security

Bu labda iki switch'te farklı port security ayarları kurdum. SW1'de PC'lere bakan üç portta her porta tek MAC adresine izin verdim ve ihlalde portu kapatan `shutdown` modunu kullandım. SW2'de SW1'e bakan uplink'te dört MAC adresine izin verdim, adresleri sticky olarak öğrettim ve ihlalde yalnızca izinsiz çerçeveleri düşüren `restrict` modunu seçtim. Ardından PC1'in MAC adresini değiştirerek iki switch'te ihlal oluşturdum ve tepkilerini karşılaştırdım.

| Alan | Açıklama |
| --- | --- |
| Lab dosyası | [Day 49 Lab - Port Security.pkt](../../labs/Day%2049%20Lab%20-%20Port%20Security.pkt) |
| Konu | Port security, violation modları, sticky MAC, aging, err-disabled kurtarma |
| Ortam | Cisco Packet Tracer 9.0.1 |
| Cihazlar | Bir Cisco 2911, iki 2960-24TT ve üç PC |
| Ağ | `10.0.0.0/24`, gateway `10.0.0.254` |

## Topoloji

![Day 49 — SW1 erişim portları ve SW2 uplink'inde port security](../assets/day-49-topology.svg)

| Birinci uç | İkinci uç | Port security |
| --- | --- | --- |
| PC1 / PC2 / PC3 | SW1 F0/1 / F0/2 / F0/3 | Max 1, shutdown, aging 60 dk |
| SW1 G0/1 | SW2 G0/1 | SW2 tarafında max 4, restrict, sticky |
| SW2 G0/2 | R1 G0/0 | Yok |

| Cihaz | Adres | MAC |
| --- | --- | --- |
| PC1 | `10.0.0.1/24` | `0001.0001.0010` (önce `0001.0001.0001`) |
| PC2 | `10.0.0.2/24` | `0002.0002.0002` |
| PC3 | `10.0.0.3/24` | `0003.0003.0003` |
| SW1 VLAN 1 | `10.0.0.10/24` | `0060.471C.1D19` |
| R1 G0/0 | `10.0.0.254/24` | — |

İki switch'te de `no spanning-tree vlan 1` hazır geldi. Bu labda döngü olmadığı için etkisi yok, ama gerçek bir ağda STP'yi kapatmak riskli.

## 1. adım: SW1 erişim portları

```text
interface range FastEthernet0/1 - 3
 switchport mode access
 switchport port-security
 switchport port-security aging time 60
```

| Görev | Ayar | Konfigürasyonda |
| --- | --- | --- |
| Violation mode: Shutdown | Varsayılan | Satır görünmüyor |
| Maximum addresses: 1 | Varsayılan | Satır görünmüyor |
| Sticky learning: Disabled | Varsayılan | Satır yok |
| Aging time: 1 hour | `aging time 60` | Dakika cinsinden |

Varsayılan değerler running-config'de görünmediği için SW1'de yalnızca `aging time` satırı yazılı. `switchport port-security` komutu ancak port `access` (veya statik `trunk`) modundayken kabul ediliyor; komut geçmişinde önce port security'yi açmaya çalıştığımı, sonra `switchport mode access` girip komutu tekrarladığımı görüyorum. Bir ara SW1'de de sticky'yi açtım, görev "disabled" istediği için `no switchport port-security mac-address sticky` ile geri aldım.

Aging'in varsayılan türü `absolute`: öğrenilen adres, trafik olsun olmasın 60 dakika sonra tablodan siliniyor ve yerine yeni bir adres öğrenilebiliyor.

## 2. adım: SW2 uplink'i

```text
interface GigabitEthernet0/1
 switchport mode access
 switchport port-security
 switchport port-security maximum 4
 switchport port-security mac-address sticky
 switchport port-security violation restrict
```

SW1'in arkasında üç PC ve SW1'in kendi VLAN 1 arayüzü var; dört adreslik sınır bu yüzden tam yetiyor. Sticky ile öğrenilen adresler running-config'e yazıldı:

```text
 switchport port-security mac-address sticky 0001.0001.0001
 switchport port-security mac-address sticky 0002.0002.0002
 switchport port-security mac-address sticky 0003.0003.0003
 switchport port-security mac-address sticky 0060.471C.1D19
```

Dördüncü adres SW1'in VLAN 1 arayüzüne ait. SW1'e `10.0.0.10/24` verip `ping 10.0.0.254` ile R1'e trafik göndererek bu adresi SW2'ye öğrettim. Sticky adresler running-config'de duruyor; kaydedilmezlerse yeniden başlatmada kayboluyor ve tekrar öğreniliyor.

## 3. adım: İhlal oluşturma

PC1'in MAC adresini `0001.0001.0001`'den `0001.0001.0010`'a değiştirdim ve PC1'den trafik gönderdim. Bu tek değişiklik iki switch'te farklı ihlallere yol açıyor:

| Switch | Neden ihlal | Tepki |
| --- | --- | --- |
| SW1 F0/1 | Porta öğrenilmiş adres (`0001.0001.0001`) varken ikinci bir adres geldi, max 1 | Port err-disabled durumuna geçer, tüm trafik durur |
| SW2 G0/1 | Dört sticky adres dolu, beşinci adres geldi | Yalnızca yeni adresin çerçeveleri düşer, diğer üç host çalışmaya devam eder |

| Mod | Çerçeveyi düşürür | Syslog/SNMP | Violation sayacı | Portu kapatır |
| --- | --- | --- | --- | --- |
| protect | Evet | Hayır | Hayır | Hayır |
| restrict | Evet | Evet | Evet | Hayır |
| shutdown | Evet | Evet | Evet | Evet (err-disabled) |

Komut geçmişinde iki switch'te de ihlal sonrasında `show port-security interface` ile durumu kontrol ettiğimi görüyorum. Çıktılar dosyada saklanmadığından sayaç değerlerini yazmadım.

Not: PC1'in yeni adresi SW1'den geçemediği sürece SW2'ye de ulaşmıyor. SW2'deki ihlalin görülmesi için SW1 F0/1'in yeniden açılması ve yeni adresin SW1'de öğrenilmesi gerekiyor; F0/1'in eski adresi absolute aging ile 60 dakika sonra siliniyor veya port kapatılıp açılınca öğrenilen dinamik adresler temizleniyor.

## 4. adım: err-disabled portu kurtarma

```text
interface FastEthernet0/1
 shutdown
 no shutdown
```

Komut geçmişinin sonunda SW1 F0/1'i bu şekilde kapatıp açtım. Port tekrar `secure-up` durumuna geçiyor ve PC1'in yeni adresini öğreniyor. Otomatik kurtarma için `errdisable recovery cause psecure-violation` ve `errdisable recovery interval` kullanılabiliyor.

Bu labda bir ara range modundayken `shutdown`/`no shutdown` girdiğim için F0/1–3 portlarının üçünü birden kapatıp açtığımı da görüyorum.

## Kontroller

```text
show port-security
show port-security interface FastEthernet0/1
show port-security address
show interfaces status err-disabled
```

## Kalıcılık

R1'in startup-config'i running-config ile aynı. SW1'de port security ayarları ve VLAN 1 adresi, SW2'de port security ve dört sticky adres yalnızca running-config'de. İki switch'te `copy running-config startup-config` gerekiyor.

## Öğrendiklerim

- Port security'nin yalnızca access veya statik trunk portlarda açılabildiğini gördüm.
- Varsayılan değerlerin (max 1, shutdown) running-config'de görünmediğini fark ettim.
- Sticky adreslerin running-config'e yazıldığını ve kaydedilmesi gerektiğini öğrendim.
- Bir uplink'te izin verilecek adres sayısının arkadaki tüm cihazları (switch SVI'ı dahil) kapsaması gerektiğini değerlendirdim.
- protect, restrict ve shutdown modlarının farkını iki switch'te karşılaştırdım.
- err-disabled portu `shutdown`/`no shutdown` ile kurtardım.

## Sonuç

SW1 erişim portlarında shutdown modunda, SW2 uplink'inde restrict ve sticky ile port security kurdum. PC1'in MAC adresini değiştirerek iki switch'te ihlal oluşturdum ve SW1 F0/1'i err-disabled durumundan kurtardım. İki switch'in konfigürasyonlarının kaydedilmesi açık kalan adım.

## Kaynaklar

- [Cisco — Configuring Port Security (Catalyst 2960)](https://www.cisco.com/c/en/us/td/docs/switches/lan/catalyst2960/software/release/12-2_55_se/configuration/guide/scg_2960/swtrafc.html)

[Önceki lab](day-47-qos.md) · [Lab kataloğu](../../README.md) · [Sonraki lab: DHCP Snooping](day-50-dhcp-snooping.md)

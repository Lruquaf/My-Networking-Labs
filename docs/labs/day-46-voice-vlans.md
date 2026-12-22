# Day 46 — Voice VLAN ve Router-on-a-Stick

Bu labda PC'lerin IP telefonların arkasına bağlandığı bir kurulumda data ve ses trafiğini ayrı VLAN'lara ayırdım. Switch portlarında data için access VLAN 10, ses için voice VLAN 20 tanımladım. Router ile switch arasında iki VLAN'ı taşıyan bir trunk kurup R1'de router-on-a-stick alt arayüzlerini yapılandırdım. Simulation mode'da PC ping'inin ve telefon görüşmesinin VLAN etiketi taşıyıp taşımadığını inceledim.

| Alan | Açıklama |
| --- | --- |
| Lab dosyası | [Day 46 Lab - Voice VLANs.pkt](../../labs/Day%2046%20Lab%20-%20Voice%20VLANs.pkt) |
| Konu | Voice VLAN, IP telefonun dahili switch'i, 802.1Q etiketleme, ROAS |
| Ortam | Cisco Packet Tracer 9.0.1 |
| Cihazlar | Bir Cisco 2811 (CME), bir Catalyst 3650-24PS, iki IP Phone 7960 ve iki PC |
| Data VLAN | VLAN 10 — `192.168.10.0/24` |
| Voice VLAN | VLAN 20 — `192.168.20.0/24` |

## Topoloji

![Day 46 — PC'ler telefonların arkasında, data ve voice VLAN'ları](../assets/day-46-topology.svg)

| Birinci uç | İkinci uç | Taşınan trafik |
| --- | --- | --- |
| PC1 F0 | PH1 PC portu | PC1 data (etiketsiz) |
| PC2 F0 | PH2 PC portu | PC2 data (etiketsiz) |
| PH1 Switch portu | SW1 G1/0/2 | Data etiketsiz + voice VLAN 20 etiketli |
| PH2 Switch portu | SW1 G1/0/3 | Data etiketsiz + voice VLAN 20 etiketli |
| SW1 G1/0/1 | R1 F0/0 | Trunk: VLAN 10 ve 20 |

IP telefonun içinde üç portlu küçük bir switch var: switch'e bakan uplink, PC'ye bakan port ve telefonun kendisi. Böylece masada tek bir kablo hem telefona hem PC'ye hizmet veriyor.

R1'de telefon sistemi (CME) ayarları hazır geliyordu. R1, VLAN 20 için `VOICE` DHCP havuzuyla telefonlara adres ve `option 150` ile TFTP/çağrı sunucusu adresi (`192.168.20.1`) veriyor. Telefonlar R1'e kayıt oluyor; PH2 hat `2010`, PH1 hat `2020`.

## 1. adım: SW1 erişim portları

```text
interface range GigabitEthernet1/0/2 - 3
 switchport mode access
 switchport access vlan 10
 switchport voice vlan 20
```

| Komut | Etkisi |
| --- | --- |
| `switchport access vlan 10` | Telefonun arkasındaki PC'nin etiketsiz trafiği VLAN 10'a girer |
| `switchport voice vlan 20` | Switch, CDP ile telefona ses trafiğini VLAN 20 etiketiyle göndermesini söyler |

Port `access` modunda olsa da pratikte iki VLAN taşıyor: etiketsiz data VLAN'ı ve 802.1Q etiketli voice VLAN'ı. Klasik trunk'tan farkı, yalnızca bu iki VLAN'la sınırlı olması ve `show interfaces trunk` çıktısında trunk olarak görünmemesi. Bu ayrım `show interfaces switchport` çıktısındaki "Voice VLAN" satırında görülüyor.

VLAN 10 ve 20'yi ayrıca `vlan` komutuyla oluşturmadım; `switchport access/voice vlan` komutları bunları otomatik olarak `VLAN0010` ve `VLAN0020` isimleriyle oluşturdu.

## 2. adım: Router-on-a-stick

SW1:

```text
interface GigabitEthernet1/0/1
 switchport mode trunk
 switchport trunk allowed vlan 10,20
```

R1:

```text
interface FastEthernet0/0.10
 encapsulation dot1Q 10
 ip address 192.168.10.1 255.255.255.0
interface FastEthernet0/0.20
 encapsulation dot1Q 20
 ip address 192.168.20.1 255.255.255.0
```

Her alt arayüz bir VLAN'ın gateway'i. `encapsulation dot1Q` komutu alt arayüzün hangi etiketle gelen çerçeveleri kabul edeceğini belirliyor. R1'de önce `encapsulation dot1Q vlan 20` yazdım; komut `vlan` anahtar kelimesini almıyor, doğrusu `encapsulation dot1Q 20`.

`switchport trunk allowed vlan 10,20`, trunk'ta yalnızca kullanılan VLAN'ları bırakıyor. Native VLAN 1 izinli listede olmadığı için trunk'ta VLAN 1 trafiği taşınmıyor.

## 3. adım: PC1 → PC2 ping

Görevin sorusunun cevabı: **Hayır, etiketsiz.** PC1 ve PC2 aynı subnet'te (`192.168.10.0/24`), bu yüzden trafik router'a hiç gitmiyor. Yol PC1 → PH1 → SW1 → PH2 → PC2. PC'ler etiketsiz çerçeve gönderiyor, telefonlar data trafiğini etiketsiz geçiriyor ve SW1 bunu access VLAN 10 içinde iletiyor.

Trafik farklı bir VLAN'a gitseydi SW1 → R1 trunk'ında VLAN 10 etiketi taşırdı.

## 4. adım: PH2'den PH1'i arama

PH2'den `2020` numarası arandığında görevin sorusunun cevabı: **Evet, etiketli.** Telefonlar ses ve sinyalleşme trafiğini voice VLAN 20 etiketiyle gönderiyor:

| Segment | Etiket |
| --- | --- |
| PH2 → SW1 G1/0/3 | 802.1Q VLAN 20 |
| SW1 → R1 trunk (çağrı sinyalleşmesi, CME'ye) | 802.1Q VLAN 20 |
| SW1 → PH1 G1/0/2 | 802.1Q VLAN 20 |

Çağrı kurulumu (sinyalleşme) telefonlardan R1'deki CME'ye gidiyor. Görüşme başladıktan sonra ses paketleri iki telefon aynı VLAN'da olduğu için doğrudan switch üzerinden birbirine gidiyor. 802.1Q etiketinin içinde ayrıca 3 bitlik bir öncelik alanı (CoS/PCP) var; ses trafiği bu alanda genellikle yüksek öncelikle işaretleniyor. Bu Day 47'deki QoS konusuna bağlanıyor.

Simulation mode olay listesi dosyada saklanmadığından bu tabloları protokol davranışına göre yazdım.

## Kontroller

```text
show vlan brief
show interfaces switchport
show interfaces trunk
show cdp neighbors
```

R1'de:

```text
show ip interface brief
show ip dhcp binding
show ephone registered
```

`show vlan brief` çıktısında G1/0/2–3 portları VLAN 10 altında görünüyor; voice VLAN üyeliği bu çıktıda değil `show interfaces switchport` çıktısında görülüyor. Komut geçmişinde `show interfaces switchport` ve `show interfaces trunk` ile kontrol yaptığımı görüyorum.

## Kalıcılık

SW1'de port ve trunk ayarları, R1'de iki alt arayüz yalnızca running-config'de. İki cihazda `copy running-config startup-config` gerekiyor.

## Öğrendiklerim

- IP telefonun dahili switch'i sayesinde tek kabloyla PC ve telefonu bağladım.
- Bir access portunda data VLAN'ın etiketsiz, voice VLAN'ın etiketli taşındığını öğrendim.
- `switchport voice vlan` ayarının telefona CDP ile bildirildiğini gördüm.
- Router-on-a-stick ile iki VLAN için tek fiziksel arayüzde gateway oluşturdum.
- Aynı VLAN içindeki trafiğin router'a gitmediğini ve etiketsiz kaldığını simulation mode ile değerlendirdim.
- Ses trafiğinin etiketinin ayrıca bir öncelik alanı taşıdığını QoS ile ilişkilendirdim.

## Sonuç

SW1 portlarında data VLAN 10 ve voice VLAN 20'yi tanımladım, R1 ile SW1 arasında iki VLAN'lı trunk ve router-on-a-stick kurdum. PC trafiğinin etiketsiz, telefon trafiğinin VLAN 20 ile etiketli taşındığını inceledim. Telefon kayıtlarının ve görüşmenin `show ephone registered` ile doğrulanması ve iki cihazın konfigürasyonlarının kaydı açık kalan adımlar.

## Kaynaklar

- [Cisco — Configuring Voice VLAN](https://www.cisco.com/c/en/us/td/docs/switches/lan/catalyst3650/software/release/16-3/configuration_guide/b_163_consolidated_3650_cg/b_163_consolidated_3650_cg_chapter_01101001.html)
- [IEEE 802.1Q — Bridges and Bridged Networks](https://standards.ieee.org/ieee/802.1Q/10323/)

[Önceki lab](day-45-dynamic-nat.md) · [Lab kataloğu](../../README.md) · [Sonraki lab: QoS](day-47-qos.md)

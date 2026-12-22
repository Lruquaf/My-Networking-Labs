# Day 58 — Wireless LAN'lar: WLC ve Lightweight AP

Bu labda bir Wireless LAN Controller'ı (WLC1) ve ona bağlı iki lightweight AP'yi kullanarak iki kablosuz ağ kurdum. PC1'den WLC'nin web arayüzüne HTTPS ile bağlandım ve sekmelerdeki bilgileri inceledim. Internal ve Guest WLAN'ları için WLC'de dinamik arayüzler oluşturup her WLAN'ı kendi VLAN'ına bağladım ve iki WLAN'ı da WPA2-PSK ile yapılandırdım. Son olarak bir akıllı telefonu Internal SSID'sine bağladım.

| Alan | Açıklama |
| --- | --- |
| Lab dosyası | [Day 58 Lab - Wireless LANs.pkt](../../labs/Day%2058%20Lab%20-%20Wireless%20LANs.pkt) |
| Konu | Split-MAC mimari, CAPWAP, WLC arayüzleri, WLAN–VLAN eşlemesi, WPA2-PSK |
| Ortam | Cisco Packet Tracer 9.0.1 |
| Cihazlar | Bir WLC-3504, bir Catalyst 3650-24PS, iki lightweight AP, bir PC ve bir akıllı telefon |
| Yönetim | VLAN 10 — `172.16.1.0/24` |
| WLAN'lar | Internal → VLAN 100 (`10.0.0.0/24`), Guest → VLAN 200 (`10.1.0.0/24`) |

## Topoloji

![Day 58 — WLC1, SW1, iki lightweight AP ve kablosuz istemci](../assets/day-58-topology.svg)

| Birinci uç | İkinci uç | Mod |
| --- | --- | --- |
| WLC1 G1 | SW1 G1/0/1 | Trunk: VLAN 10, 100, 200 · native VLAN 10 |
| AP1 G0 | SW1 G1/0/2 | Access VLAN 10, PortFast |
| AP2 G0 | SW1 G1/0/3 | Access VLAN 10, PortFast |
| PC1 F0 | SW1 G1/0/4 | Access VLAN 10, PortFast |
| Smartphone0 | AP (kablosuz) | SSID Internal |

## Hazır gelen altyapı

SW1 bu labda hem L3 gateway hem DHCP sunucusu olarak hazır geldi:

| VLAN | SVI | DHCP havuzu | Not |
| --- | --- | --- | --- |
| 10 Management | `172.16.1.1/24` | `VLAN10` | `option 43 ip 172.16.1.10` |
| 100 Internal | `10.0.0.1/24` | `VLAN100` | |
| 200 Guest | `10.1.0.1/24` | `VLAN200` | |

Her havuzda ilk on adres hariç tutulmuş. VLAN 10 havuzundaki `option 43`, AP'lere WLC'nin yönetim adresini bildiriyor; AP'ler DHCP ile adres alırken WLC'yi de bu şekilde buluyor.

WLC'ye giden port trunk ve native VLAN'ı 10. WLC'nin yönetim arayüzü etiketsiz trafikle VLAN 10'da çalışıyor; WLAN trafiği VLAN 100 ve 200 etiketleriyle taşınıyor. AP portları access VLAN 10: AP ile WLC arasındaki tüm trafik (kontrol ve istemci verisi) CAPWAP tüneli içinde yönetim VLAN'ında taşınıyor.

## 1. adım: WLC arayüzüne erişim

PC1, SW1'in VLAN 10 havuzundan adres alıyor ve tarayıcıda `https://172.16.1.10` adresine bağlanıyor. Görev notundaki kullanıcı bilgileriyle giriş yaptım. Görev HTTPS kullanmayı şart koşuyordu; WLC web arayüzüne düz HTTP ile bağlanılmıyor.

## 2. adım: WLC arayüzünü tanıma

| Sekme | Gösterdiği |
| --- | --- |
| Monitor | Özet: bağlı AP sayısı, istemci sayısı, trap'ler |
| WLANs | Tanımlı WLAN'lar, SSID'ler ve güvenlik ayarları |
| Controller | Arayüzler (management, virtual, dinamik), portlar, genel ayarlar |
| Wireless | Kayıtlı AP'ler, radyo ayarları, AP grupları |
| Security | AAA/RADIUS, yerel kullanıcılar, ACL'ler |
| Management | HTTP/HTTPS, SNMP, syslog gibi yönetim ayarları |

Başlangıçta WLC'de yalnızca `management` (`172.16.1.10/24`) ve `virtual` (`192.0.2.1`) arayüzleri vardı. AP'ler CAPWAP ile WLC'ye kayıt oluyor ama yayınlanacak bir WLAN olmadığı için kablosuz istemci bağlanamıyor. Ekran çıktıları dosyada saklanmadığından sekme içeriklerini genel WLC davranışına göre özetledim.

`virtual` arayüzü `192.0.2.1` adresini kullanıyor (RFC 5737 dokümantasyon bloğu). Bu adres ağda yönlendirilmiyor; WLC'nin istemcilere DHCP relay ve web authentication sırasında gösterdiği sanal adres.

## 3. adım: Dinamik arayüzler

Controller → Interfaces altında iki dinamik arayüz oluşturdum. Dosyada kayıtlı değerler:

| Arayüz | VLAN | Adres | Gateway | DHCP sunucusu | Port |
| --- | --- | --- | --- | --- | --- |
| `management` | untagged (native 10) | `172.16.1.10/24` | `172.16.1.1` | — | 1 |
| `Internal` | 100 | `10.0.0.10/24` | `10.0.0.1` | `10.0.0.1` | 1 |
| `Guest` | 200 | `10.1.0.10/24` | `10.1.0.1` | `10.1.0.1` | 1 |

Dinamik arayüz, WLC'nin bir VLAN'daki varlığı. WLAN'a bağlı istemcilerin trafiği bu arayüz üzerinden ilgili VLAN'a çıkıyor. Arayüz adresleri havuzlardan hariç tutulan aralıkta (`.1`–`.10`), böylece DHCP ile çakışmıyor. Arayüzlerde DHCP sunucusu olarak SW1'in SVI adresleri verilmiş; WLC istemcilerin DHCP isteklerini bu adreslere iletiyor.

## 4. adım: WLAN'lar

| WLAN ID | Profil / SSID | Arayüz | VLAN | Durum |
| --- | --- | --- | --- | --- |
| 1 | Internal | `Internal` | 100 | Enabled |
| 2 | Guest | `Guest` | 200 | Enabled |

İki WLAN'ı da WPA2 ve PSK kimlik doğrulamasıyla yapılandırdım. PSK değerlerini raporda yazmıyorum. Packet Tracer bu ayarları sayısal kodlarla sakladığı için güvenlik türünü dosyadan doğrudan okuyamıyorum; iki WLAN'ın ve telefon profilinin aynı kodları taşıdığını gördüm.

İki WLAN da `default-group` AP grubunda, yani iki AP de iki SSID'yi birlikte yayınlıyor. Her SSID ayrı bir VLAN'a ve subnet'e bağlı olduğu için misafir trafiği iç ağdan L2'de ayrılıyor. Gerçek bir kurulumda Guest VLAN'ının iç ağa erişimini SW1'de bir ACL ile sınırlamak gerekiyor; bu labda böyle bir kısıtlama yok.

## 5. adım: Kablosuz istemci

Smartphone0'ın kablosuz profilini SSID `Internal` ve WPA2-PSK ile yapılandırdım. İstemcinin Internal WLAN'a bağlandıktan sonra VLAN 100 havuzundan `10.0.0.11` ve sonrası bir adres alması bekleniyor. Kaydedilmiş dosyada telefonun aktif bir IP adresi ve hangi AP ile ilişkilendiği saklanmıyor; profilde görünen `172.16.1.15` eski bir değer. Bu yüzden ilişkilendirmeyi ve adresi WLC'nin Monitor → Clients sayfasından ve telefonda `ipconfig` ile doğrulamak gerekiyor.

## Kontroller

SW1'de:

```text
show vlan brief
show interfaces trunk
show ip dhcp binding
```

WLC GUI'de: Monitor → Summary (AP ve istemci sayısı), Wireless → All APs (kayıtlı AP'ler), Monitor → Clients (bağlı istemciler ve WLAN'ları).

Komut geçmişinde SW1'de yalnızca `show running-config` çalıştırdığımı görüyorum; WLC tarafındaki tüm işlemler web arayüzünden yapıldı.

## Kalıcılık

SW1'in startup-config'i running-config ile pratikte aynı (yalnızca Packet Tracer'ın gösterim farkları var). WLC1 ve AP'ler için Packet Tracer bir startup-config saklamıyor; WLC ayarları dosyanın kendisiyle kaydediliyor. Gerçek bir WLC'de değişikliklerin kalıcı olması için GUI'deki **Save Configuration** adımı gerekiyor.

## Öğrendiklerim

- Lightweight AP ile WLC arasındaki split-MAC mimarisini ve CAPWAP tünelini öğrendim.
- AP'lerin DHCP option 43 ile WLC'yi bulduğunu gördüm.
- WLC'de management, virtual ve dinamik arayüzlerin farkını öğrendim.
- Her WLAN'ı bir dinamik arayüz üzerinden ayrı bir VLAN'a bağladım.
- WLC'ye giden trunk'ta native VLAN'ın yönetim VLAN'ı olmasının nedenini değerlendirdim.
- WLC'yi CLI yerine HTTPS üzerinden web arayüzüyle yapılandırdım.

## Sonuç

WLC1'de Internal ve Guest için VLAN 100 ve 200'e bağlı dinamik arayüzler oluşturdum, iki WLAN'ı WPA2-PSK ile açtım ve iki AP'nin de iki SSID'yi yayınlamasını sağladım. Akıllı telefonu Internal SSID'sine yapılandırdım. Telefonun AP ile ilişkilendiğinin ve VLAN 100'den adres aldığının WLC'de doğrulanması açık kalan adım.

## Kaynaklar

- [RFC 5415 — Control And Provisioning of Wireless Access Points (CAPWAP)](https://www.rfc-editor.org/rfc/rfc5415.html)
- [Cisco — Wireless LAN Controller Configuration Guide](https://www.cisco.com/c/en/us/support/wireless/3500-series-wireless-controllers/products-installation-and-configuration-guides-list.html)

[Önceki lab](day-53-gre-tunnels.md) · [Lab kataloğu](../../README.md) · [Sonraki: CCNA Mega Lab](ccna-mega-lab.md)

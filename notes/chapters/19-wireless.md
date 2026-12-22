# Kablosuz LAN'lar {#wireless}

Kablosuz ağlar aynı Ethernet mantığını radyo dalgaları üzerinden taşır, ama ortam paylaşımlı ve herkese açık olduğu için farklı erişim kuralları ve güvenlik mekanizmaları gerekir.

## Temeller

| Standart | Ad | Bant | En yüksek teorik hız |
| --- | --- | --- | --- |
| 802.11b | — | 2,4 GHz | 11 Mbps |
| 802.11a | — | 5 GHz | 54 Mbps |
| 802.11g | — | 2,4 GHz | 54 Mbps |
| 802.11n | Wi-Fi 4 | 2,4 / 5 GHz | 600 Mbps |
| 802.11ac | Wi-Fi 5 | 5 GHz | ~6,9 Gbps |
| 802.11ax | Wi-Fi 6 / 6E | 2,4 / 5 / 6 GHz | ~9,6 Gbps |

Kablosuz ortam half-duplex'tir: aynı kanalda aynı anda tek cihaz başarılı gönderebilir. Çarpışma algılanamadığı için CSMA/CD yerine **CSMA/CA** kullanılır: cihaz göndermeden önce bekler ve her unicast frame için ACK ister. 2,4 GHz bandında çakışmayan kanallar **1, 6, 11**'dir; komşu AP'ler bu kanallara dağıtılır.

| Terim | Anlamı |
| --- | --- |
| SSID | Kablosuz ağın adı |
| BSS / BSSID | Tek bir AP'nin hizmet alanı / AP radyosunun MAC adresi |
| ESS | Aynı SSID'yi yayınlayan birden çok AP; kullanıcı aralarında dolaşır (roaming) |
| IBSS | AP'siz, cihazlar arası (ad hoc) ağ |

## Güvenlik

| | Kimlik doğrulama | Şifreleme |
| --- | --- | --- |
| WEP | Paylaşılan anahtar | RC4; kırılmış, kullanılmamalı |
| WPA | PSK veya 802.1X | TKIP |
| WPA2 | PSK veya 802.1X (Enterprise) | AES-CCMP |
| WPA3 | SAE veya 802.1X | AES-GCMP; PMF zorunlu |

**Personal** modda herkes aynı parolayı (PSK) kullanır. **Enterprise** modda her kullanıcı 802.1X ve bir RADIUS sunucusu üzerinden kendi kimlik bilgileriyle doğrulanır (EAP yöntemleri: EAP-TLS, PEAP, EAP-FAST).

## Autonomous AP ve lightweight AP

::: soru
Autonomous AP'li bir slaytta VLAN'ların bütün switch'lere yayılması (stretch) bir problem olarak anlatılıyor. Neden bir VLAN'ı tüm switch'ler boyunca yaymamız gerekiyor? Bazı AP'ler bir VLAN'ı, bazıları başka bir VLAN'ı kullanamaz mı?
:::

**Autonomous AP** her şeyi kendisi yapar: SSID'leri, güvenliği, kanal ayarlarını kendi üzerinde tutar ve kablosuz istemcilerin trafiğini **doğrudan** bağlı olduğu switch'e, SSID'nin VLAN'ında bırakır. AP iki SSID yayınlıyorsa (örneğin Internal → VLAN 100, Guest → VLAN 200) switch portu iki VLAN'ı taşıyan bir **trunk** olur; AP'nin yönetim adresi ise ayrı bir yönetim VLAN'ındadır.

Farklı AP'lere farklı VLAN'lar vermek mümkündür ve küçük ağlarda yapılır. Sorun **roaming**'de çıkar:

| Senaryo | Kullanıcı AP1'den AP2'ye yürüyünce |
| --- | --- |
| İki AP de Internal'ı VLAN 100'e bırakıyor | Kullanıcı aynı subnet'te kalır; IP adresi ve açık oturumlar korunur |
| AP1 VLAN 100, AP2 VLAN 110 | Kullanıcı yeni bir subnet'e girer; yeni IP almalıdır, açık bağlantılar (görüşme, indirme) kopar |

Kesintisiz roaming için aynı SSID'yi yayınlayan bütün AP'lerin aynı VLAN'a erişmesi gerekir. AP'ler binanın her yerindeki farklı access switch'lere bağlı olduğundan, kullanıcı VLAN'larını **bütün switch'lere yaymak** gerekir. Büyük ağda bu üç sorun yaratır:

- **Büyük broadcast domain'ler:** Binlerce kablosuz istemcinin ARP/DHCP broadcast'leri her switch'e ulaşır.
- **STP:** VLAN'ların her yere yayılması büyük L2 döngüleri ve bloklanan linkler demektir.
- **Yönetim:** Her yeni SSID için VLAN'ı onlarca switch'te ve trunk'ta tanımlamak gerekir.

## WLC ve split-MAC mimarisi

**Lightweight AP**'ler bir **WLC** (Wireless LAN Controller) ile çalışır. AP yalnızca gerçek zamanlı radyo işlerini yapar (beacon, ACK, şifreleme); kimlik doğrulama, SSID–VLAN eşlemesi, kanal ve güç yönetimi WLC'dedir. Bu iş bölümüne **split-MAC** denir.

AP ile WLC arasında **CAPWAP** tüneli kurulur:

| Tünel | Port | İçerik | Şifreleme |
| --- | --- | --- | --- |
| Control | UDP 5246 | Yönetim ve yapılandırma | DTLS ile şifreli |
| Data | UDP 5247 | İstemci trafiği | Varsayılan şifresiz |

İstemci trafiği CAPWAP data tüneli içinde WLC'ye gider ve WLC onu SSID'nin VLAN'ına bırakır. AP'nin switch portu yalnızca **yönetim VLAN'ında bir access port** olur. Kullanıcı VLAN'ları yalnızca WLC'nin bağlı olduğu yerde gerekir; VLAN'ları bütün switch'lere yaymak gerekmez ve roaming WLC üzerinde kesintisiz yönetilir.

| | Autonomous | Lightweight + WLC |
| --- | --- | --- |
| Yapılandırma | Her AP'de ayrı | WLC'de merkezi |
| AP switch portu | Trunk (kullanıcı VLAN'ları + yönetim) | Access (yönetim VLAN'ı) |
| İstemci trafiği | AP'den doğrudan switch'e | CAPWAP ile WLC'ye (local mode) |
| Kullanıcı VLAN'ları | AP'lerin olduğu her switch'te | Yalnızca WLC tarafında |

AP'ler WLC'yi DHCP **option 43**, DNS (`CISCO-CAPWAP-CONTROLLER`) veya yayın ile bulur. Diğer AP modları: **FlexConnect** (şube AP'si; WLC'ye bağlantı koparsa istemci trafiğini yerel olarak switch'e bırakabilir), **monitor**, **sniffer**, **bridge/mesh**. WLC dağıtımları: unified (donanım), cloud-based, embedded (switch içinde), Mobility Express (AP içinde).

### WLC arayüzleri

| Arayüz | Görevi |
| --- | --- |
| Management | WLC'nin yönetim adresi; CAPWAP bu adresle kurulur |
| Virtual | DHCP relay ve web auth için kullanılan, yönlendirilmeyen sanal adres (örneğin `192.0.2.1`) |
| Dynamic | Her WLAN'ın bırakılacağı VLAN'daki WLC arayüzü |
| Service port | Bant dışı (out-of-band) yönetim |

Day 58'de WLC'ye giden portu native VLAN'ı yönetim VLAN'ı (10) olan bir trunk yaptım; Internal ve Guest WLAN'larını VLAN 100 ve 200'deki dinamik arayüzlere bağladım. AP'ler ise VLAN 10'da access portlara bağlıydı ve SW1'in DHCP havuzundaki option 43 ile WLC'nin yönetim adresini öğrenecek şekilde yapılandırılmıştı.

<figure><img src="../docs/assets/day-58-topology.svg" alt="Day 58 topolojisi"><figcaption>Day 58: WLC1, access portlardaki lightweight AP'ler ve WLAN–VLAN eşlemesi.</figcaption></figure>

::: lab
[Day 58 — Wireless LANs](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-58-wireless-lans.md).
:::

## Kendini sına

1. 2,4 GHz'te çakışmayan kanallar hangileridir?
2. Autonomous AP'lerde kesintisiz roaming neden VLAN'ların yayılmasını gerektirir?
3. CAPWAP control ve data tünelleri hangi portları kullanır?
4. Lightweight AP'nin switch portu neden access olabilir?

::: cevap
1\) 1, 6 ve 11. 2) İstemci aynı subnet'te kalmazsa yeni IP almak zorunda kalır ve bağlantıları kopar. 3) UDP 5246 ve 5247. 4) İstemci trafiği CAPWAP içinde yönetim VLAN'ı üzerinden WLC'ye gider; kullanıcı VLAN'larını AP'ye taşımaya gerek yoktur.
:::

# Day 39 — DHCP Server, DHCP Client ve Relay Agent

Bu labda R2'yi üç havuzlu bir DHCP sunucusu yaptım. R1'in WAN arayüzünü DHCP client olarak yapılandırıp adresini R2'den aldırdım. R1'in LAN'ındaki PC1, DHCP sunucusuyla aynı subnet'te olmadığı için R1'i DHCP relay agent yaptım. Son olarak PC'lerin CLI'ından adres talep ettim.

| Alan | Açıklama |
| --- | --- |
| Lab dosyası | [Day 39 Lab - DHCP.pkt](../../labs/Day%2039%20Lab%20-%20DHCP.pkt) |
| Konu | IOS DHCP server, excluded address, DHCP client arayüz, `ip helper-address` |
| Ortam | Cisco Packet Tracer 9.0.1 |
| Cihazlar | İki Cisco 2911, iki 2960-24TT ve iki PC |
| DHCP sunucusu | R2 |
| Ağlar | `192.168.1.0/24` (R1 LAN), `192.168.2.0/24` (R2 LAN), `203.0.113.0/30` (R1–R2) |

## Topoloji

![Day 39 — R2 DHCP sunucusu, R1 client ve relay agent](../assets/day-39-topology.svg)

| Birinci uç | İkinci uç | Kablo | Ağ |
| --- | --- | --- | --- |
| R2 G0/0 | R1 G0/0 | Crossover | `203.0.113.0/30` |
| R1 G0/1 | SW1 G0/1 | Straight-through | `192.168.1.0/24` |
| R2 G0/1 | SW2 G0/1 | Straight-through | `192.168.2.0/24` |
| SW1 F0/1 | PC1 | Straight-through | `192.168.1.0/24` |
| SW2 F0/1 | PC2 | Straight-through | `192.168.2.0/24` |

| Arayüz | Adres | Kaynak |
| --- | --- | --- |
| R2 G0/0 | `203.0.113.1/30` | Statik |
| R2 G0/1 | `192.168.2.1/24` | Statik |
| R1 G0/0 | `203.0.113.2/30` (beklenen) | DHCP client |
| R1 G0/1 | `192.168.1.1/24` | Statik |

Karşı LAN'lar için statik rotalar baştan hazırdı ve yalnızca çıkış arayüzüyle yazılmıştı:

```text
R1: ip route 192.168.2.0 255.255.255.0 GigabitEthernet0/0
R2: ip route 192.168.1.0 255.255.255.0 GigabitEthernet0/0
```

Ethernet üzerinde next hop'suz statik rota, router'ın hedef adres için doğrudan ARP sormasına ve karşı router'ın proxy ARP ile yanıt vermesine dayanır. Bu labda çalışıyor, ama next hop belirtmek daha öngörülebilir. R1'in G0/0 adresi DHCP ile geldiği için R2'deki rota bu adrese bağlı değil.

## 1. adım: R2'de DHCP havuzları

```text
ip dhcp excluded-address 192.168.1.1 192.168.1.10
ip dhcp excluded-address 192.168.2.1 192.168.2.10
ip dhcp excluded-address 203.0.113.1
!
ip dhcp pool POOL1
 network 192.168.1.0 255.255.255.0
 default-router 192.168.1.1
 dns-server 8.8.8.8
 domain-name jeremysitlab.com
!
ip dhcp pool POOL2
 network 192.168.2.0 255.255.255.0
 default-router 192.168.2.1
 dns-server 8.8.8.8
 domain-name jeremysitlab.com
!
ip dhcp pool POOL3
 network 203.0.113.0 255.255.255.252
```

| Havuz | Ağ | Dağıtılacak aralık | Gateway | DNS / domain |
| --- | --- | --- | --- | --- |
| POOL1 | `192.168.1.0/24` | `.11`–`.254` | `192.168.1.1` (R1) | `8.8.8.8` / `jeremysitlab.com` |
| POOL2 | `192.168.2.0/24` | `.11`–`.254` | `192.168.2.1` (R2) | `8.8.8.8` / `jeremysitlab.com` |
| POOL3 | `203.0.113.0/30` | Yalnızca `.2` | — | — |

`excluded-address` global bir komut; havuzun içinde değil, dışında yazılıyor. Ayrılmış adresler router arayüzleri, sunucular veya yazıcılar gibi statik adresli cihazlar için. POOL3'te `/30` içinde iki kullanılabilir adres var (`.1` ve `.2`); `.1` R2'nin kendisi olduğu için dağıtılabilecek tek adres `.2`.

POOL1'in gateway'i R1. DHCP sunucusu R2 olsa bile PC1'e verilecek default-router, PC1'in kendi subnet'indeki router olmak zorunda. Havuzu yazarken bunu görevdeki "Default Gateway: R1" ifadesine göre ayarladım.

Komut geçmişinde POOL3'ü ilk oluşturduğumda `network` satırını eklemeden çıktığımı, sonra havuza geri dönüp eklediğimi görüyorum. `network` satırı olmayan bir havuz hiçbir client'a adres vermez.

## 2. adım: R1 G0/0'ı DHCP client yapma

```text
interface GigabitEthernet0/0
 ip address dhcp
 no shutdown
```

R1 G0/0 başlangıçta kapalıydı; `no shutdown` ile açtım. Görevin sorusu: R1 hangi adresi aldı? POOL3'te dağıtılabilecek tek adres olduğu için cevap **`203.0.113.2/30`**. Bu adres kaydedilmiş konfigürasyonda görünmez; running-config'de yalnızca `ip address dhcp` satırı var. Adres `show ip interface brief` çıktısında "DHCP" yöntemiyle görülür.

## 3. adım: R1'i relay agent yapma

```text
interface GigabitEthernet0/1
 ip helper-address 203.0.113.1
```

PC1'in DHCP Discover mesajı hedef `255.255.255.255` olan bir broadcast. Router'lar broadcast'i başka subnet'e iletmediği için mesaj R2'ye hiç ulaşmaz. `ip helper-address`, R1'in G0/1'den aldığı DHCP broadcast'lerini R2'ye unicast olarak iletmesini sağlıyor.

Relay agent ayrıca mesajın `giaddr` alanına, broadcast'in geldiği arayüzün adresini (`192.168.1.1`) yazıyor. R2 hangi havuzdan adres vereceğine bu alana bakarak karar veriyor: `192.168.1.1`, POOL1'in ağına düşüyor. Bu yüzden R2 doğrudan bağlı olmadığı bir subnet için doğru havuzu seçebiliyor.

Helper adresini komut geçmişinde iki kez girip arada silmişim; son konfigürasyonda tek satır var.

## 4. adım: PC'lerden adres talep etme

PC1 ve PC2'de IP Configuration DHCP moduna alınmış durumda. Her iki PC'nin DNS alanında `8.8.8.8` kayıtlı; bu değer havuzlardan gelen seçenekle aynı. PC'lerin CLI'ında adres istemek için:

```text
ipconfig /release
ipconfig /renew
ipconfig /all
```

| PC | Havuz | Beklenen ilk adres | Gateway |
| --- | --- | --- | --- |
| PC1 | POOL1 (relay ile) | `192.168.1.11` | `192.168.1.1` |
| PC2 | POOL2 (doğrudan) | `192.168.2.11` | `192.168.2.1` |

DHCP ile alınan adresler `.pkt` dosyasında saklanmıyor; dosya her açıldığında PC'ler adresi yeniden istiyor. Bu yüzden tablodaki adresler, excluded aralığından sonraki ilk adres olarak beklenen değerler.

### DORA akışı

| Mesaj | PC2 (aynı subnet) | PC1 (relay üzerinden) |
| --- | --- | --- |
| Discover | Broadcast, doğrudan R2'ye | Broadcast R1'e, R1 unicast olarak R2'ye iletir |
| Offer | R2 → PC2 | R2 → R1 → PC1 |
| Request | Broadcast | Broadcast R1'e, R1 unicast olarak R2'ye iletir |
| Ack | R2 → PC2 | R2 → R1 → PC1 |

## Kontroller

R2'de:

```text
show ip dhcp pool
show ip dhcp binding
show ip dhcp conflict
show running-config | section dhcp
```

R1'de:

```text
show ip interface brief
show running-config interface GigabitEthernet0/1
```

`show ip dhcp binding`, hangi MAC adresine hangi IP'nin verildiğini gösteriyor. Bu labda bağlamalarda PC1 (`0030.F238.8690`), PC2 (`00E0.B087.76E5`) ve R1'in G0/0 client kimliği görünmeli. Komut geçmişinde R2'de `show run | section dhcp` ile havuzları kontrol ettiğimi görüyorum; binding çıktısı dosyada yok.

## Kalıcılık

R2'de havuzlar ve excluded-address satırları, R1'de `ip address dhcp` ve `ip helper-address` yalnızca running-config'de duruyor. İki router'da `copy running-config startup-config` gerekiyor.

## Öğrendiklerim

- IOS'ta DHCP havuzu, excluded-address ve havuz seçeneklerini yapılandırdım.
- Excluded-address'in global, havuzun ise ayrı bir alt mod olduğunu ayırdım.
- `/30` bir havuzun yalnızca bir adres dağıtabileceğini hesapladım.
- Router arayüzünü DHCP client yaptım ve adresin konfigürasyonda görünmediğini fark ettim.
- DHCP broadcast'inin router'ı geçemediğini ve relay agent'ın bunu unicast'e çevirdiğini uyguladım.
- Sunucunun doğru havuzu `giaddr` alanına göre seçtiğini öğrendim.

## Sonuç

R2'de üç DHCP havuzu kurdum, R1'in WAN arayüzüne DHCP ile `203.0.113.2` adresini aldırdım ve R1'i PC1'in LAN'ı için relay agent yaptım. PC'ler DHCP modunda ve DNS seçeneğini almış durumda. PC'lerin aldığı adreslerin `ipconfig` ve `show ip dhcp binding` ile doğrulanması ve iki router'ın konfigürasyonlarının kaydı açık kalan adımlar.

## Kaynaklar

- [Cisco — Configuring the Cisco IOS DHCP Server](https://www.cisco.com/c/en/us/td/docs/ios-xml/ios/ipaddr_dhcp/configuration/15-mt/dhcp-15-mt-book/config-dhcp-server.html)
- [RFC 2131 — Dynamic Host Configuration Protocol](https://www.rfc-editor.org/rfc/rfc2131.html)

[Önceki lab](day-38-dns.md) · [Lab kataloğu](../../README.md) · [Sonraki lab: SNMP](day-40-snmp.md)

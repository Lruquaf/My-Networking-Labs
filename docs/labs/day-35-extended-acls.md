# Day 35 — Extended ACL ile Protokol ve Port Bazlı Filtreleme

Bu labda Day 34'teki topolojiyi kullanarak üç politikayı extended ACL'lerle uyguladım. Extended ACL kaynak ile birlikte hedef adresi, protokolü ve portu da kontrol edebildiği için ACL'leri trafiğin kaynağına en yakın noktaya, R1'in LAN arayüzlerine `in` yönünde koydum. Böylece engellenecek paketler seri linke hiç çıkmadan düşürülüyor.

| Alan | Açıklama |
| --- | --- |
| Lab dosyası | [Day 35 Lab - Extended ACLs.pkt](../../labs/Day%2035%20Lab%20-%20Extended%20ACLs.pkt) |
| Konu | Extended ACL, protokol/port eşleştirme, kaynağa yakın yerleşim |
| Ortam | Cisco Packet Tracer 9.0.1 |
| Cihazlar | İki Cisco 2911, dört 2960-24TT, dört PC ve iki server |
| Yönlendirme | OSPF area 0 (`network 0.0.0.0 255.255.255.255`), hazır geldi |
| Servisler | SRV1 DNS (`192.168.1.100`), SRV2 HTTP/HTTPS (`192.168.2.100`) |

## Topoloji

![Day 35 — Extended ACL'lerin R1 girişlerine yerleşimi](../assets/day-35-topology.svg)

Kablolama ve adresleme Day 34 ile aynı:

| Cihaz | IPv4 | Gateway | DNS |
| --- | --- | --- | --- |
| PC1 | `172.16.1.1/24` | `172.16.1.254` | `192.168.1.100` |
| PC2 | `172.16.1.2/24` | `172.16.1.254` | `192.168.1.100` |
| PC3 | `172.16.2.1/24` | `172.16.2.254` | `192.168.1.100` |
| PC4 | `172.16.2.2/24` | `172.16.2.254` | `192.168.1.100` |
| SRV1 | `192.168.1.100/24` | `192.168.1.254` | — |
| SRV2 | `192.168.2.100/24` | `192.168.2.254` | — |

R1–R2 arası `203.0.113.0/30` seri link; R1 DCE ucu (`clock rate 128000`). OSPF bu labda baştan area 0 olarak, tüm arayüzleri kapsayan `network 0.0.0.0 255.255.255.255 area 0` komutuyla hazırdı. İki router'da `ip name-server 192.168.1.100` da tanımlı.

## Politikalar

| # | Politika | Eşleşme |
| --- | --- | --- |
| 1 | `172.16.2.0/24`, PC1 ile iletişim kuramaz | `ip` kaynak `172.16.2.0/24` → hedef `host 172.16.1.1` |
| 2 | `172.16.1.0/24`, SRV1'deki DNS servisine erişemez | `udp` ve `tcp` → `host 192.168.1.100 eq 53` |
| 3 | `172.16.2.0/24`, SRV2'deki HTTP/HTTPS servislerine erişemez | `tcp` → `host 192.168.2.100 eq 80` ve `eq 443` |

## R1 konfigürasyonu

```text
access-list 100 deny udp 172.16.1.0 0.0.0.255 host 192.168.1.100 eq domain
access-list 100 deny tcp 172.16.1.0 0.0.0.255 host 192.168.1.100 eq domain
access-list 100 permit ip any any
!
access-list 101 deny ip 172.16.2.0 0.0.0.255 host 172.16.1.1
access-list 101 deny tcp 172.16.2.0 0.0.0.255 host 192.168.2.100 eq www
access-list 101 deny tcp 172.16.2.0 0.0.0.255 host 192.168.2.100 eq 443
access-list 101 permit ip any any
!
interface GigabitEthernet0/0
 ip access-group 100 in
interface GigabitEthernet0/1
 ip access-group 101 in
```

ACL'leri `ip access-list extended 100/101` alt moduyla girdim. Port numaralarını `53` ve `80` olarak yazdım; IOS bunları `domain` ve `www` isimleriyle gösteriyor. `443` için isimsiz gösterim kalıyor.

### Neden DNS için hem UDP hem TCP?

DNS sorguları çoğunlukla UDP 53 kullanır. Yanıt büyük olduğunda veya zone transfer gibi işlemlerde TCP 53 devreye girer. Politika "DNS servisine erişim" dediği için iki protokolü de engelledim. Yalnızca UDP'yi engellemek, TCP üzerinden yapılan DNS trafiğini açık bırakırdı.

### `eq` eksik girilen satır

ACL 100'ün ilk satırını `... host 192.168.1.100 53` şeklinde `eq` olmadan yazdım. Komut geçmişinde bu satır port kısmı olmadan, `deny udp 172.16.1.0 0.0.0.255 host 192.168.1.100` olarak kaydedilmiş. Böyle bir satır kabul edilirse, PC1/PC2'den SRV1'e giden **bütün UDP trafiğini** engelleyen, politikadan çok daha geniş bir kural olur.

Hemen ardından `eq 53` ile doğru satırı girdim. Sonra ACL 100'de 10 ve 20 numaralı satırları silip doğru sırayla yeniden ekledim; son konfigürasyonda portsuz UDP satırı yok. Port operatörü (`eq`, `gt`, `lt`, `range`) unutulduğunda ortaya hata yerine farklı bir kural çıkabileceği için satırları her zaman `show access-lists` ile kontrol etmek gerekiyor.

ACL 101'de de 10 ve 20 numaralı satırları silip aynı içerikle aynı sıra numaralarına yeniden yazdım. Son haliyle sıralama doğru: hedef PC1'e giden her şey, ardından SRV2'deki iki web portu, en sonda `permit ip any any`.

## Yerleşim: kaynağa yakın, inbound

| ACL | Arayüz | Yön | Gerekçe |
| --- | --- | --- | --- |
| 100 | R1 G0/0 | in | Kaynak `172.16.1.0/24`, bu arayüzden giriyor |
| 101 | R1 G0/1 | in | Kaynak `172.16.2.0/24`, bu arayüzden giriyor |

Extended ACL hedef ve port da belirttiği için kaynağa yakın konduğunda diğer trafiği gereksiz yere kesmiyor. Örneğin ACL 101, PC3/PC4'ün SRV2'ye ping atmasını veya SRV1'den DNS almasını engellemiyor; yalnızca tanımlanan hedef/port kombinasyonlarını düşürüyor. Engellenen paket seri linki ve R2'yi hiç meşgul etmiyor.

## Beklenen davranış

| Test | Sonuç | Sebep |
| --- | --- | --- |
| PC3 → PC1 ping | Engel | ACL 101 satır 1 |
| PC3 → PC2 ping | İzin | Yalnızca PC1 hedefi engelli |
| PC1 → PC3 ping | Yanıt gelmez | İstek gider, PC3'ün yanıtı ACL 101'de PC1 hedefi nedeniyle düşer |
| PC1/PC2 → `nslookup` (SRV1) | Engel | ACL 100 UDP/TCP 53 |
| PC1/PC2 → SRV1 ping | İzin | ICMP engellenmiyor |
| PC3/PC4 → `http://192.168.2.100` | Engel | ACL 101 TCP 80/443 |
| PC1/PC2 → `http://192.168.2.100` | İzin | ACL 100'de web kuralı yok |
| PC3/PC4 → SRV1 DNS | İzin | ACL 101'de DNS kuralı yok |

PC1'in `172.16.2.0/24`'e başlattığı trafiğin de çalışmaması, ACL'in durum tutmamasından kaynaklanıyor. Politika "iletişim kuramaz" dediği için bu sonuç amaçla uyumlu.

`172.16.1.0/24` hostlarının DNS sunucusu SRV1 olduğundan, bu PC'ler isim çözemez. Bu yüzden web testlerini isim yerine IP adresiyle yapmak gerekiyor.

## Kontroller

```text
show access-lists
show ip interface GigabitEthernet0/0
show ip interface GigabitEthernet0/1
show ip ospf neighbor
```

PC'lerde:

```text
ping 172.16.1.1
nslookup <isim> 192.168.1.100
```

Web testi PC'lerin Web Browser uygulamasıyla yapılıyor. Komut geçmişinde ACL'leri girdikten sonra `show access-lists`'i art arda çalıştırarak eşleşme sayaçlarını izlediğimi görüyorum. Test çıktılarının kendisi dosyada saklanmadığından tabloyu beklenen davranış olarak yazdım.

## Kalıcılık

R2'nin startup-config'i running-config ile aynı; bu labda R2'de değişiklik yapmadım. R1'in startup-config'inde ise iki ACL ve `ip access-group` satırları yok. R1'de `copy running-config startup-config` gerekiyor.

## Öğrendiklerim

- Extended ACL'in kaynak, hedef, protokol ve port birlikte kontrol edebildiğini uyguladım.
- Extended ACL'i kaynağa yakın, inbound yerleştirmenin diğer trafiği etkilemediğini gördüm.
- DNS'in hem UDP hem TCP 53 kullanabildiğini hesaba kattım.
- `eq` atlandığında IOS'un satırı portsuz, daha geniş bir kural olarak kabul edebildiğini fark ettim.
- Sıra numarasıyla tek tek satır silip yeniden ekleyerek ACL'i düzelttim.
- ACL'in durum tutmamasının dönüş trafiğini de etkilediğini değerlendirdim.

## Sonuç

Üç politikayı R1'deki iki extended ACL ile uyguladım ve ACL'leri kaynağa yakın, inbound yönde yerleştirdim. Yanlışlıkla girilen portsuz UDP satırını düzelttim. Politika testlerinin sonuçlarının kaydedilmesi ve R1 konfigürasyonunun startup-config'e yazılması açık kalan adımlar.

## Kaynaklar

- [Cisco — Configuring IP Access Lists](https://www.cisco.com/c/en/us/support/docs/security/ios-firewall/23602-confaccesslists.html)
- [RFC 1035 — Domain Names: Implementation and Specification](https://www.rfc-editor.org/rfc/rfc1035.html)

[Önceki lab](day-34-standard-acls.md) · [Lab kataloğu](../../README.md) · [Sonraki lab: CDP & LLDP](day-36-cdp-lldp.md)

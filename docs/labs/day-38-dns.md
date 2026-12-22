# Day 38 — DNS İstemcileri, Router Host Tablosu ve Sorgu Akışı

Bu labda küçük bir LAN'ı internete bağladım ve isim çözümlemeyi iki farklı yolla kurdum. PC'lere ve R1'e DNS sunucusu olarak `1.1.1.1`'i verdim. R1'e ayrıca yerel `ip host` kayıtları ekleyerek iç cihazları DNS sunucusuna sormadan çözmesini sağladım. Son olarak simulation mode'da PC1'den `youtube.com`'a ping atıp mesajların sırasını inceledim.

| Alan | Açıklama |
| --- | --- |
| Lab dosyası | [Day 38 Lab - DNS.pkt](../../labs/Day%2038%20Lab%20-%20DNS.pkt) |
| Konu | DNS client ayarı, IOS `ip name-server` ve `ip host`, DNS sorgu/yanıt akışı |
| Ortam | Cisco Packet Tracer 9.0.1 |
| Cihazlar | İki Cisco 2911 (biri INTERNET rolünde), bir 2960-24TT, üç PC ve iki server |
| LAN | `192.168.0.0/24`, gateway `192.168.0.254` |
| DNS sunucusu | `1.1.1.1` |

## Topoloji

![Day 38 — LAN, R1, INTERNET router'ı, DNS sunucusu ve web sunucusu](../assets/day-38-topology.svg)

| Birinci uç | İkinci uç | Kablo | Ağ |
| --- | --- | --- | --- |
| R1 G0/0 | INTERNET G0/0 | Crossover | `203.0.113.0/30` |
| INTERNET G0/1 | `1.1.1.1` F0 | Straight-through | `1.1.1.0/30` |
| INTERNET G0/2 | `youtube.com` F0 | Straight-through | `172.217.6.0/24` |
| R1 G0/1 | SW1 G0/1 | Straight-through | `192.168.0.0/24` |
| SW1 F0/1–F0/3 | PC1–PC3 | Straight-through | `192.168.0.0/24` |

| Cihaz | IPv4 | Gateway |
| --- | --- | --- |
| PC1 / PC2 / PC3 | `192.168.0.1` / `.2` / `.3` `/24` | `192.168.0.254` |
| R1 G0/1 | `192.168.0.254/24` | — |
| R1 G0/0 | `203.0.113.1/30` | — |
| `1.1.1.1` | `1.1.1.1/30` | `1.1.1.2` |
| `youtube.com` | `172.217.6.78/24` | `172.217.6.1` |

INTERNET router'ı hazır geldi; `192.168.0.0/24`'e dönüş için R1'e statik rotası var.

## 1. adım: Default route

```text
R1(config)# ip route 0.0.0.0 0.0.0.0 203.0.113.2
```

R1'in yalnızca iki bağlı ağı var; internetteki her hedef için ayrı rota yazmak yerine bilinmeyen her şeyi INTERNET router'ına gönderen default route ekledim. `show ip route` ile `S*` girdisini ve gateway of last resort'u kontrol ettim, ardından `ping 1.1.1.1` ile dış erişimi denedim.

## 2. adım: PC'lerin DNS sunucusu

PC1, PC2 ve PC3'ün IP Configuration ekranında DNS Server alanına `1.1.1.1` yazdım. PC'ler bir isme ulaşmak istediğinde önce bu adrese DNS sorgusu gönderiyor.

DNS sunucusu PC'lerle aynı subnet'te değil. Sorgu paketi önce default gateway'e (R1) gidiyor, R1 de default route ile INTERNET router'ına iletiyor. Yani DNS'in çalışması için önce IP yönlendirmenin çalışması gerekiyor.

## 3. adım: R1'de DNS ayarları

```text
ip domain lookup
ip name-server 1.1.1.1
ip host R1 192.168.0.254
ip host PC1 192.168.0.1
ip host PC2 192.168.0.2
ip host PC3 192.168.0.3
```

| Komut | İşlev |
| --- | --- |
| `ip domain lookup` | IOS'un isimleri DNS ile çözmesini açar (varsayılan olarak açık) |
| `ip name-server 1.1.1.1` | R1'in sorgu göndereceği DNS sunucusu |
| `ip host <isim> <IP>` | Yerel, statik isim–adres kaydı |

`ip domain lookup` varsayılan olarak açık olduğu için running-config'de görünmüyor. Birçok yönetici bunu `no ip domain lookup` ile kapatıyor, çünkü yanlış yazılan bir komut IOS tarafından isim sanılıp çözülmeye çalışılıyor ve terminal bir süre bekliyor. Bu labda R1'in DNS kullanması gerektiği için açık bıraktım.

R1 bir ismi çözerken önce kendi host tablosuna bakıyor; isim orada yoksa DNS sunucusuna soruyor. `PC1`, `PC2`, `PC3` ve `R1` isimleri `1.1.1.1`'de kayıtlı değil, bu yüzden bu isimler yalnızca `ip host` kayıtlarıyla çözülebiliyor. `youtube.com` gibi bir isim ise DNS sunucusundan çözülüyor.

Görev `ping PC1` istiyordu; ben komut geçmişinde `ping PC2` ile test etmişim. İkisi de aynı host tablosu mekanizmasını sınıyor.

## DNS sunucusundaki kayıtlar

`1.1.1.1` sunucusunda iki A kaydı var:

| İsim | Tip | Adres | TTL |
| --- | --- | --- | --- |
| `youtube.com` | A | `172.217.6.78` | 86400 |
| `one.one.one.one` | A | `1.1.1.1` | 86400 |

TTL, client'ın yanıtı ne kadar süre önbellekte tutabileceğini saniye olarak belirtiyor; 86400 bir gün.

## 4. adım: Simulation mode'da `ping youtube.com`

PC1'den `ping youtube.com` çalıştırıldığında beklenen mesaj sırası:

| Sıra | Mesaj | Kaynak → Hedef | Açıklama |
| --- | --- | --- | --- |
| 1 | ARP Request | PC1 → broadcast | Gateway `192.168.0.254`'ün MAC'i ARP tablosunda yoksa |
| 2 | ARP Reply | R1 → PC1 | R1 G0/1 MAC adresi |
| 3 | DNS Query (UDP 53) | PC1 → `1.1.1.1` | "youtube.com'un A kaydı nedir?" |
| 4 | DNS Response | `1.1.1.1` → PC1 | `172.217.6.78` |
| 5 | ICMP Echo Request | PC1 → `172.217.6.78` | Ping isim çözüldükten sonra başlıyor |
| 6 | ICMP Echo Reply | `172.217.6.78` → PC1 | Dönüş |

Bu sırada dikkat ettiğim noktalar:

- PC1, DNS sunucusunun MAC adresini değil, gateway'in MAC adresini arıyor. DNS paketi başka bir subnet'e gidiyor.
- DNS mesajı UDP 53 üzerinden taşınıyor; sorgu ve yanıt tek bir paket çifti.
- ICMP trafiği DNS yanıtı gelmeden başlamıyor. İsim çözülemezse ping komutu hiç paket göndermeden hata veriyor.
- Aynı ismi kısa süre içinde ikinci kez pinglemek DNS sorgusu üretmeyebilir; PC yanıtı TTL süresince önbellekte tutuyor.

Simulation mode olay listesi dosyaya kaydedilmediğinden tabloyu protokol akışına göre beklenen sıra olarak yazdım.

## Kontroller

R1'de:

```text
show hosts
show ip route
ping PC1
ping youtube.com
```

PC'lerde:

```text
ipconfig /all
nslookup youtube.com
ping youtube.com
```

`show hosts`, `ip host` ile eklenen statik kayıtları ve DNS'ten öğrenilip önbelleğe alınan isimleri birlikte gösteriyor.

## Kalıcılık

INTERNET router'ının startup-config'i running-config ile aynı. R1'de default route, `ip name-server` ve dört `ip host` satırı yalnızca running-config'de duruyor. R1'de `copy running-config startup-config` gerekiyor. PC'lerin DNS ayarları cihaz konfigürasyonunun parçası olarak lab dosyasıyla birlikte kaydediliyor.

## Öğrendiklerim

- Uç cihazlarda ve IOS'ta DNS sunucusu tanımlamayı ayrı ayrı yaptım.
- IOS'un isim çözerken önce yerel host tablosuna, sonra DNS sunucusuna baktığını gördüm.
- `ip domain lookup`'ın varsayılan açık olmasının CLI'daki yan etkisini öğrendim.
- DNS sorgusunun da bir IP paketi olduğunu ve gateway/routing olmadan çalışmayacağını değerlendirdim.
- Simulation mode'da ARP, DNS ve ICMP mesajlarının sırasını takip ettim.
- DNS A kaydı ve TTL kavramlarını sunucu kayıtları üzerinden inceledim.

## Sonuç

R1'e default route ekleyip LAN'ı internete bağladım, PC'lere ve R1'e DNS sunucusu tanımladım ve R1'de iç cihazlar için yerel host kayıtları oluşturdum. Simulation mode'daki mesaj akışını DNS'in önce, ICMP'nin sonra geldiği sırayla inceledim. R1 konfigürasyonunun kaydedilmesi açık kalan adım.

## Kaynaklar

- [RFC 1034 — Domain Names: Concepts and Facilities](https://www.rfc-editor.org/rfc/rfc1034.html)
- [RFC 1035 — Domain Names: Implementation and Specification](https://www.rfc-editor.org/rfc/rfc1035.html)

[Önceki lab](day-37-ntp.md) · [Lab kataloğu](../../README.md) · [Sonraki lab: DHCP](day-39-dhcp.md)

# Day 47 — QoS ile Sınıflandırma, İşaretleme ve Kuyruklama

Bu labda R1'de MQC (Modular QoS CLI) yapısıyla üç trafik türünü sınıflandırdım: HTTPS, HTTP ve ICMP. Her sınıfa bir DSCP değeri verdim ve WAN arayüzünde (G0/0/0) çıkış yönünde minimum bant genişliği garantileri tanımladım. HTTPS'i öncelikli kuyruğa (LLQ) koydum. Simulation mode'da PC1'den `jeremysitlab.com`'a giden paketlerin DSCP işaretlerini inceledim.

| Alan | Açıklama |
| --- | --- |
| Lab dosyası | [Day 47 Lab - QoS.pkt](../../labs/Day%2047%20Lab%20-%20QoS.pkt) |
| Konu | class-map, policy-map, service-policy, DSCP, LLQ ve CBWFQ |
| Ortam | Cisco Packet Tracer 9.0.1 (QoS CCNA sınav konusu değil) |
| Cihazlar | İki Cisco ISR4331, iki 2960-24TT, bir PC ve bir server |
| Politika yeri | R1 G0/0/0, output |
| Sunucu | SRV1 — `10.0.0.100` (`jeremysitlab.com`, DNS/HTTP/HTTPS) |

## Topoloji

![Day 47 — PC1'den SRV1'e giden trafiğin R1 WAN çıkışında işaretlenmesi](../assets/day-47-topology.svg)

| Birinci uç | İkinci uç | Ağ |
| --- | --- | --- |
| PC1 F0 | SW1 F0/1 | `192.168.0.0/24` |
| SW1 G0/1 | R1 G0/0/1 | `192.168.0.0/24` (R1 `.1`) |
| R1 G0/0/0 | R2 G0/0/0 | `172.16.0.0/30` |
| R2 G0/0/1 | SW2 G0/1 | `10.0.0.0/24` (R2 `.1`) |
| SW2 F0/1 | SRV1 | `10.0.0.0/24` |

R1 ve R2'de karşılıklı default route'lar hazır geldi. PC1'in DNS sunucusu SRV1 (`10.0.0.100`).

## QoS'un üç adımı

| Adım | MQC parçası | Bu labda |
| --- | --- | --- |
| Sınıflandırma | `class-map` | Trafiği protokolüne göre ayırma (NBAR `match protocol`) |
| İşaretleme | `policy-map` içinde `set` | Her sınıfa DSCP değeri yazma |
| Kuyruklama | `policy-map` içinde `priority` / `bandwidth` | Tıkanıklıkta hangi sınıfın ne kadar bant alacağı |
| Uygulama | `service-policy output` | Politikayı arayüzün çıkış yönüne bağlama |

## 1. adım: Sınıflandırma

```text
class-map match-all HTTPS_MAP
 match protocol https
class-map match-all HTTP_MAP
 match protocol http
class-map match-all ICMP_MAP
 match protocol icmp
```

`match protocol`, NBAR ile protokolü tanıyor. `match-all` varsayılan; sınıfta tek koşul olduğu için `match-any` ile farkı yok. Hiçbir sınıfa uymayan trafik örtük `class-default`'a düşüyor.

## 2. adım: İşaretleme ve kuyruklama

```text
policy-map G0/0/0_OUT
 class HTTPS_MAP
  set ip dscp af31
  priority percent 10
 class HTTP_MAP
  set ip dscp af32
  bandwidth percent 10
 class ICMP_MAP
  set ip dscp cs2
  bandwidth percent 5
!
interface GigabitEthernet0/0/0
 service-policy output G0/0/0_OUT
```

| Sınıf | DSCP | Ondalık | Kuyruk |
| --- | --- | --- | --- |
| HTTPS | AF31 | 26 | LLQ, `priority percent 10` |
| HTTP | AF32 | 28 | CBWFQ, `bandwidth percent 10` |
| ICMP | CS2 | 16 | CBWFQ, `bandwidth percent 5` |
| Diğer | — | 0 | `class-default` |

AF değerleri iki rakamla okunuyor: ilk rakam sınıf (3), ikinci rakam düşürülme önceliği. AF31 ile AF32 aynı sınıfta, ama tıkanıklıkta AF32 işaretli paketlerin düşürülme olasılığı daha yüksek. CS (Class Selector) değerleri eski IP Precedence alanıyla uyumlu; CS2 = precedence 2.

### `priority` ve `bandwidth` farkı

- `priority percent 10`, sınıfı LLQ'ya alıyor: paketleri her zaman diğer kuyruklardan önce gönderiliyor. Tıkanıklık sırasında bu sınıf belirlenen oranla sınırlanıyor (policing), böylece diğer kuyrukları aç bırakmıyor.
- `bandwidth percent 10`, tıkanıklık olduğunda sınıfa en az bu oranı garanti ediyor. Paketler sırayla, ama ağırlıklı olarak gönderiliyor.

LLQ normalde ses ve video gibi gecikmeye duyarlı trafik (genellikle DSCP EF) için kullanılıyor. HTTPS'in öncelikli kuyruğa alınması görevin bir alıştırma tercihi.

### Komut geçmişinden düzeltme

Policy-map'i ilk yazarken HTTP ve ICMP sınıflarına da `priority percent` verdim. Görev yalnızca HTTPS için öncelikli kuyruk istiyordu. Policy-map'e geri dönüp iki sınıfta `no priority` ile LLQ'yu kaldırdım ve yerine `bandwidth percent` girdim. Bir sınıfta `priority` ve `bandwidth` birlikte kullanılamıyor; önce birini kaldırmak gerekiyor.

## 3. adım: Simulation mode'da DSCP

Politika yalnızca R1 G0/0/0'ın çıkış yönünde. Bu yüzden bir paketin işareti yolun hangi kısmında bakıldığına göre değişiyor:

| Test | PC1 → R1 (G0/0/1 girişi) | R1 → R2 (G0/0/0 çıkışı) | SRV1 → PC1 dönüşü |
| --- | --- | --- | --- |
| `ping jeremysitlab.com` | DSCP 0 | CS2 (16) | DSCP 0 |
| `http://jeremysitlab.com` | DSCP 0 | AF32 (28) | DSCP 0 |
| `https://jeremysitlab.com` | DSCP 0 | AF31 (26) | DSCP 0 |

Dönüş trafiği R1 G0/0/0'dan **girdiği** için output politikasına takılmıyor ve R2'de de politika yok. Ping öncesindeki DNS sorgusu hiçbir sınıfa uymuyor, `class-default`'ta işaretsiz gidiyor.

Simulation mode çıktısı dosyada saklanmadığından tabloyu politikanın uygulandığı yön ve sınıf eşleşmesine göre beklenen değerlerle yazdım. Gerçek bir tasarımda işaretleme genellikle trafiğin ağa girdiği ilk noktada (giriş yönünde) yapılıyor, kuyruklama ise tıkanıklığın olduğu WAN çıkışında.

## Kontroller

```text
show class-map
show policy-map
show policy-map interface GigabitEthernet0/0/0
show running-config | section policy-map
```

`show policy-map interface` her sınıf için eşleşen paket sayılarını gösteriyor. Komut geçmişinde `show run | section class-map` ve `section policy-map` ile yapıyı kontrol ettiğimi görüyorum.

## Kalıcılık

R1'deki class-map, policy-map ve `service-policy` satırları yalnızca running-config'de. R1'de `copy running-config startup-config` gerekiyor.

## Öğrendiklerim

- QoS'u sınıflandırma, işaretleme ve kuyruklama adımlarına ayırdım.
- MQC'de class-map, policy-map ve service-policy'nin birbirine nasıl bağlandığını uyguladım.
- AF ve CS DSCP değerlerinin anlamını ve ondalık karşılıklarını öğrendim.
- `priority` (LLQ) ile `bandwidth` (CBWFQ) arasındaki farkı gördüm.
- Bir sınıfta iki kuyruklama komutunun birlikte kullanılamadığını düzeltme yaparken fark ettim.
- Politika yönünün (output) dönüş trafiğinin işaretini nasıl etkilediğini değerlendirdim.

## Sonuç

R1'de HTTPS, HTTP ve ICMP için sınıflar oluşturdum, bunları AF31, AF32 ve CS2 ile işaretleyip WAN çıkışında LLQ ve CBWFQ garantileri tanımladım. HTTP ve ICMP'ye yanlışlıkla verilen öncelikli kuyruğu düzelttim. Simulation mode'da işaretlerin gözlenmesi ve R1 konfigürasyonunun kaydedilmesi açık kalan adımlar.

## Kaynaklar

- [RFC 2474 — Definition of the DS Field](https://www.rfc-editor.org/rfc/rfc2474.html)
- [RFC 2597 — Assured Forwarding PHB Group](https://www.rfc-editor.org/rfc/rfc2597.html)

[Önceki lab](day-46-voice-vlans.md) · [Lab kataloğu](../../README.md) · [Sonraki lab: Port Security](day-49-port-security.md)

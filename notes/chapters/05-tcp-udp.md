# TCP, UDP ve port numaraları {#transport}

IP paketi doğru cihaza ulaşır; ama o cihazda aynı anda tarayıcı, SSH istemcisi ve DNS çözümleyicisi çalışıyor olabilir. Transport katmanı verinin **hangi uygulamaya** ait olduğunu port numaralarıyla belirler ve isteğe göre güvenilir teslimat sağlar.

## Port numarası ne işe yarar?

::: soru
Port numaraları TCP ve UDP için ne anlama geliyor? Diğer IP protokollerinde de port var mı?
:::

Port, bir cihazdaki iletişim noktasını gösteren 16 bitlik bir sayıdır (0–65 535). Bir bağlantı beş değerle tanımlanır: **kaynak IP, hedef IP, protokol, kaynak port, hedef port**. Sunucu tarafı bilinen bir portta dinler; istemci tarafı işletim sisteminin seçtiği geçici (ephemeral) bir port kullanır.

```text
PC 192.168.1.10:51514  ──►  Sunucu 172.217.175.238:443   (istek)
PC 192.168.1.10:51514  ◄──  Sunucu 172.217.175.238:443   (yanıt: portlar yer değiştirir)
```

| Aralık | Ad | Örnek |
| --- | --- | --- |
| 0–1023 | Well-known | Sunucu servisleri |
| 1024–49 151 | Registered | Uygulamaların IANA'ya kaydettirdiği portlar |
| 49 152–65 535 | Dynamic / ephemeral | İstemcinin geçici kaynak portları |

| Port | Protokol | Servis |
| --- | --- | --- |
| 20, 21 | TCP | FTP veri ve kontrol |
| 22 | TCP | SSH |
| 23 | TCP | Telnet |
| 25 | TCP | SMTP |
| 53 | UDP ve TCP | DNS (sorgular UDP, büyük yanıtlar ve zone transfer TCP) |
| 67, 68 | UDP | DHCP sunucu ve istemci |
| 69 | UDP | TFTP |
| 80 | TCP | HTTP |
| 123 | UDP | NTP |
| 161, 162 | UDP | SNMP sorgu ve trap |
| 443 | TCP | HTTPS |
| 514 | UDP | Syslog |

Port numaraları **IP başlığında değil**, TCP/UDP başlığındadır. Bu yüzden port kavramı yalnızca port taşıyan transport protokollerinde vardır:

- **ICMP** port kullanmaz; mesajları Type/Code ile ayırır (Echo Request 8, Echo Reply 0, Time Exceeded 11). PAT, ICMP akışlarını ayırmak için port yerine Query ID'yi kullanır.
- **OSPF** port kullanmaz; doğrudan IP üzerinde, Protocol = 89 ile taşınır. EIGRP de doğrudan IP üzerindedir (Protocol 88).
- Port taşıyan diğer transport protokolleri: SCTP, DCCP. QUIC ise UDP üzerinde çalışır.

::: dikkat
IP başlığındaki **Protocol** alanı (TCP = 6) ile TCP başlığındaki **port** (HTTPS = 443) farklı sorulara cevap verir: biri "içerik hangi transport protokolü?", diğeri "hangi uygulama?"
:::

Switch'ler port numaralarına bakmaz; router da normal routing kararında bakmaz. Port numaraları **extended ACL**, **PAT**, **QoS sınıflandırma** ve güvenlik duvarları tarafından okunur.

## TCP ve UDP

| Özellik | TCP | UDP |
| --- | --- | --- |
| Bağlantı | Bağlantılı (three-way handshake) | Bağlantısız |
| Güvenilirlik | Sıra numarası, onay (ACK), yeniden gönderme | Yok; kayıp uygulamaya bırakılır |
| Sıralama | Var | Yok |
| Akış kontrolü | Window ile | Yok |
| Başlık | En az 20 byte | 8 byte |
| Tipik kullanım | HTTP(S), SSH, FTP | DNS, DHCP, TFTP, SNMP, ses/görüntü |

### Three-way handshake ve bağlantı kapatma

```text
İstemci ── SYN (seq=x) ──────────────► Sunucu
İstemci ◄─ SYN-ACK (seq=y, ack=x+1) ── Sunucu
İstemci ── ACK (ack=y+1) ────────────► Sunucu
```

Bağlantı normalde dört adımda kapanır: her taraf FIN gönderir, karşı taraf ACK ile onaylar. RST ise bağlantıyı aniden keser (örneğin kapalı bir porta bağlanıldığında).

TCP'nin **window** alanı, alıcının onay beklemeden kabul edebileceği veri miktarını söyler; ağ durumuna göre büyüyüp küçülerek akışı kontrol eder. Ses ve görüntü trafiği yeniden gönderilen geç bir paketin işe yaramayacağı için UDP kullanır; kaybı ve gecikmeyi QoS ile azaltmak gerekir.

::: lab
[Day 35 — Extended ACLs](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-35-extended-acls.md): port tabanlı filtreleme. [Day 45 — Dynamic NAT ve PAT](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-45-dynamic-nat.md): portlarla adres paylaşımı.
:::

## Kendini sına

1. Bir TCP oturumunu benzersiz yapan beş değer nedir?
2. ICMP'de port olmadığına göre PAT ping akışlarını nasıl ayırır?
3. DNS hangi transport protokolünü kullanır?
4. Bir switch, HTTP ile HTTPS trafiğini ayırt eder mi?

::: cevap
1\) Kaynak/hedef IP, protokol, kaynak/hedef port. 2) ICMP Query ID ile. 3) Sorgular için çoğunlukla UDP 53; büyük yanıtlar ve zone transfer için TCP 53. 4) Normal L2 iletimde hayır; port numaraları L4 bilgisidir.
:::

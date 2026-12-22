# Layer 2 güvenliği {#l2guvenlik}

Switch'ler varsayılan olarak her porta güvenir: herhangi bir MAC adresi öğrenilir, herhangi bir cihaz DHCP sunucusu gibi davranabilir, herhangi bir ARP yanıtı kabul edilir. Bu bölüm bu üç güveni sınırlayan özellikleri anlatıyor: port security, DHCP snooping ve Dynamic ARP Inspection.

## Saldırılar

| Saldırı | Nasıl | Karşı önlem |
| --- | --- | --- |
| MAC flooding | Sahte kaynak MAC'lerle switch tablosunu doldurmak; switch her şeyi flood etmeye başlar | Port security |
| DHCP starvation | Sahte MAC'lerle havuzdaki tüm adresleri almak | Port security, DHCP snooping rate limit |
| Rogue DHCP sunucusu | Sahte gateway/DNS dağıtıp trafiği üzerinden geçirmek | DHCP snooping |
| ARP spoofing | Gateway'in IP'sini kendi MAC'iyle duyurmak (man-in-the-middle) | DAI |
| VLAN hopping | DTP ile trunk kurmak veya çift etiket (double tagging) | Access portta `mode access`, native VLAN'ı kullanılmayan VLAN yapmak |

## Port security

Bir portta öğrenilebilecek MAC adreslerini sınırlar.

```text
interface FastEthernet0/1
 switchport mode access
 switchport port-security
 switchport port-security maximum 2
 switchport port-security violation restrict
 switchport port-security mac-address sticky
 switchport port-security aging time 60
```

| İhlal modu | Frame'i düşürür | Log/SNMP | Sayaç | Portu kapatır |
| --- | --- | --- | --- | --- |
| protect | Evet | Hayır | Hayır | Hayır |
| restrict | Evet | Evet | Evet | Hayır |
| shutdown (varsayılan) | Evet | Evet | Evet | Evet (err-disabled) |

- Varsayılan değerler: maximum 1, violation shutdown, aging yok. Varsayılanlar running-config'de görünmez.
- Port security yalnızca **access** veya statik **trunk** portta açılabilir; `dynamic` modda komut reddedilir.
- **Sticky**: öğrenilen adresler running-config'e yazılır; kaydedilirse kalıcı olur.
- **Aging**: `absolute` (varsayılan) adresi süre dolunca siler; `inactivity` yalnızca trafik yoksa siler.

::: soru
Sticky MAC adresleri dinamik mi, statik mi?
:::

İkisinin arasında: sticky adresler **dinamik olarak öğrenilir**, ama öğrenildikleri anda running-config'e `switchport port-security mac-address sticky 0001.0001.0001` gibi **statik bir satır** olarak yazılır. Konfigürasyon kaydedilirse yeniden başlatmadan sonra da geçerli kalır; kaydedilmezse yeniden öğrenilir.

Uplink'te maximum değeri arkadaki tüm cihazları kapsamalıdır. Day 49'da SW2'nin SW1'e bakan uplink'inde dört adres öğrenildi: üç PC ve SW1'in kendi VLAN 1 arayüzü.

err-disabled portu kurtarmak: `shutdown` + `no shutdown`, veya `errdisable recovery cause psecure-violation`.

```text
show port-security
show port-security interface FastEthernet0/1
show port-security address
```

## DHCP snooping

DHCP mesajlarını iki gruba ayırır ve portları **trusted** / **untrusted** olarak işaretler:

- Sunucu mesajları (OFFER, ACK, NAK) **untrusted** porttan gelirse düşürülür. Böylece sahte DHCP sunucusu çalışamaz.
- İstemci mesajları untrusted portlarda kabul edilir; switch kaynak MAC'in DHCP mesajındaki istemci MAC'iyle (chaddr) eşleştiğini kontrol eder.
- Verilen her adres **binding tablosuna** yazılır: MAC, IP, VLAN, port, lease süresi.

Trusted portlar **DHCP sunucusuna doğru** olan portlardır: sunucuya, router'a veya diğer switch'lere giden uplink'ler.

```text
ip dhcp snooping
ip dhcp snooping vlan 1
no ip dhcp snooping information option
interface GigabitEthernet0/2
 ip dhcp snooping trust
interface range FastEthernet0/1 - 24
 ip dhcp snooping limit rate 10
```

::: dikkat
İki şey sık atlanır. Birincisi global `ip dhcp snooping` komutu: yalnızca `ip dhcp snooping vlan 1` yetmez. İkincisi **option 82**: snooping açık switch, istemci mesajlarına varsayılan olarak option 82 ekler ve `giaddr`'ı 0 bırakır. Zincirdeki bir sonraki switch bu mesajı untrusted porttan alırsa düşürür; sunucu da reddedebilir. Option 82'yi ekleyen switch'te `no ip dhcp snooping information option` kullanılır. Day 50'de ikisi de eksikti; Day 51'de tamamladım.
:::

## Dynamic ARP Inspection

DAI, untrusted portlardan gelen ARP mesajlarındaki gönderen IP–MAC çiftini DHCP snooping binding tablosuyla karşılaştırır. Tabloda olmayan eşleme düşürülür ve port err-disabled olabilir (rate limit aşımında). Trusted portlardaki ARP'ler kontrol edilmez.

```text
ip arp inspection vlan 1
ip arp inspection validate src-mac dst-mac ip
interface range GigabitEthernet0/1 - 2
 ip arp inspection trust
```

| `validate` | Kontrol |
| --- | --- |
| `src-mac` | Ethernet kaynak MAC'i = ARP gönderen MAC |
| `dst-mac` | Ethernet hedef MAC'i = ARP yanıtındaki hedef MAC |
| `ip` | Geçersiz adresler (0.0.0.0, broadcast, multicast) |

Üç seçenek **tek satırda** verilir; ayrı satırlar birbirinin yerine geçer.

DAI trust seçimi DHCP snooping'den farklıdır: **router ve switch'lere bakan bütün portlar** trusted yapılır, çünkü router adresini DHCP ile almadığından binding tablosunda yoktur. Day 51'de SW1'in SW2'ye bakan portu DHCP snooping'de untrusted ama DAI'de trusted'dı; iki özellik farklı soruları cevaplıyor. Statik adresli hostlar için `arp access-list` ile istisna tanımlanır.

```text
show ip dhcp snooping binding
show ip arp inspection
show ip arp inspection statistics
```

::: lab
[Day 49 — Port Security](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-49-port-security.md), [Day 50 — DHCP Snooping](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-50-dhcp-snooping.md), [Day 51 — Dynamic ARP Inspection](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-51-dynamic-arp-inspection.md).
:::

## Kendini sına

1. Restrict ve shutdown modlarının farkı nedir?
2. Port security `dynamic auto` portta neden açılamaz?
3. DHCP snooping'de hangi portlar trusted yapılır?
4. DAI neden DHCP snooping'e ihtiyaç duyar?

::: cevap
1\) İkisi de frame'i düşürüp log/sayaç üretir; shutdown ayrıca portu err-disabled yapar. 2) Port trunk'a dönebileceği için; port security access veya statik trunk ister. 3) DHCP sunucusuna doğru olan uplink'ler. 4) Geçerli IP–MAC eşlemelerini binding tablosundan öğrenir.
:::

# Day 45 — Dynamic NAT ve PAT

Bu labda Day 44 topolojisinde static NAT yerine önce iki adreslik bir havuzla dynamic NAT kurdum. Üç PC'nin aynı anda dışarı çıkmaya çalışmasıyla havuzun nasıl tükendiğini gördüm. Sonra yapılandırmayı R1'in kendi public adresini kullanan PAT'a (NAT overload) çevirdim; böylece üç PC tek bir adresi port numaralarıyla paylaşarak internete çıkabildi.

| Alan | Açıklama |
| --- | --- |
| Lab dosyası | [Day 45 Lab - Dynamic NAT.pkt](../../labs/Day%2045%20Lab%20-%20Dynamic%20NAT.pkt) |
| Konu | Dynamic NAT, NAT havuzu, havuzun tükenmesi, PAT / overload |
| Ortam | Cisco Packet Tracer 9.0.1 |
| Cihazlar | İki Cisco 2911 (biri INTERNET rolünde), bir 2960-24TT, üç PC ve bir server |
| İç ağ | `172.16.0.0/24` |
| Havuz | `100.0.0.1`–`100.0.0.2` (`/24`) |
| PAT adresi | R1 G0/0 — `203.0.113.1` |

## Topoloji

![Day 45 — Dynamic NAT havuzundan PAT'a geçiş](../assets/day-45-topology.svg)

Kablolama ve adresleme Day 44 ile aynı. PC'ler `172.16.0.1–3/24`, gateway `172.16.0.254`, DNS `8.8.8.8`. INTERNET router'ında `google.com` adresi (`172.217.175.238`) loopback olarak tanımlı ve iç ağa dönüş için yalnızca `100.0.0.0/24 → 203.0.113.1` rotası var.

## 1. adım: Dynamic NAT

```text
interface GigabitEthernet0/1
 ip nat inside
interface GigabitEthernet0/0
 ip nat outside
!
access-list 1 permit 172.16.0.0 0.0.0.255
ip nat pool POOL1 100.0.0.1 100.0.0.2 netmask 255.255.255.0
ip nat inside source list 1 pool POOL1
```

| Parça | İşlev |
| --- | --- |
| `access-list 1` | Hangi inside local adreslerin çevrileceğini seçer |
| `ip nat pool` | Kullanılacak inside global adres aralığı |
| `ip nat inside source list 1 pool POOL1` | ACL'e uyan kaynakları havuzdan bir adresle eşler |

Buradaki ACL trafiği engellemek için değil, NAT'a uygun adresleri seçmek için kullanılıyor. ACL'e uymayan trafik çevrilmeden iletiliyor; çevrilmezse zaten dönüş yolu olmadığı için internette kayboluyor.

Static NAT'tan farkı, eşlemenin ilk paketle birlikte oluşması ve bir süre kullanılmayınca serbest kalması. Hangi PC'nin hangi public adresi alacağı önceden belli değil.

## 2. adım: Havuzun tükenmesi

PC1 ve PC2'den `ping google.com` çalıştırdığımda ikisinin de havuzdan birer adres alması bekleniyor (hangisinin hangi adresi alacağı ilk paketin sırasına bağlı):

| Inside local | Inside global |
| --- | --- |
| `172.16.0.1` | `100.0.0.1` |
| `172.16.0.2` | `100.0.0.2` |

Ardından PC3'ten ping attım. Görevin sorusunun cevabı: **PC3'ün ping'i başarısız oluyor.** Havuzdaki iki adres de PC1 ve PC2'ye ayrılmış durumda ve dynamic NAT bir inside global adresi aynı anda tek bir inside local adrese veriyor. R1, PC3'ün paketini çevirecek boş adres bulamayınca paketi düşürüyor; `show ip nat statistics` çıktısındaki "misses" sayacı artıyor.

PC1/PC2'nin eşlemeleri zaman aşımıyla düşene veya tablo temizlenene kadar PC3 dışarı çıkamıyor. Dynamic NAT, aynı anda dışarı çıkacak host sayısı kadar public adres gerektiriyor; bu da IPv4 adres kıtlığı karşısında ölçeklenmiyor.

## 3. adım: PAT'a geçiş

```text
ip nat inside source list 1 interface GigabitEthernet0/0 overload
R1# clear ip nat translation *
```

`overload`, aynı inside global adresin birçok inside local adres tarafından paylaşılmasına izin veriyor. R1 her akışı kaynak port numarasıyla ayırıyor; ICMP'de port yerine sorgu kimliği (query ID) kullanılıyor. `interface GigabitEthernet0/0`, ayrı bir havuz yerine bu arayüzün adresini (`203.0.113.1`) kullanıyor. Arayüz adresi DHCP ile değişse bile NAT ayarı güncel kalıyor.

### Bulgu: Kullanılmayan havuz konfigürasyonda kaldı

Görev önce çevirileri temizleyip mevcut NAT konfigürasyonunu kaldırmamı, sonra PAT'a geçmemi istiyordu. Komut geçmişinde PAT satırını eski satırı silmeden girdiğimi ve `clear` komutunu ondan sonra çalıştırdığımı görüyorum. IOS aynı ACL için tanımlı eşlemeyi yenisiyle değiştirdi; son konfigürasyonda `pool POOL1` satırı yok. Ancak havuzun kendisi hâlâ tanımlı:

```text
ip nat pool POOL1 100.0.0.1 100.0.0.2 netmask 255.255.255.0
```

Hiçbir eşleme kullanmadığı için çalışmayı etkilemiyor, ama görevin "mevcut NAT konfigürasyonunu kaldır" adımı tamamlanmamış. Temizlik için:

```text
no ip nat pool POOL1
```

Gerçek IOS'ta aktif çeviriler varken eşleme satırını değiştirmek "dynamic mapping in use" hatası verebiliyor. Önce `clear ip nat translation *`, sonra `no ip nat inside source list 1 pool POOL1`, en son yeni satır sırası bu yüzden daha güvenli.

## 4. adım: PAT ile ping

PAT sonrası üç PC'den de `ping google.com`'un çalışması bekleniyor. NAT tablosunda beklenen yapı:

| Pro | Inside global | Inside local | Outside global |
| --- | --- | --- | --- |
| icmp | `203.0.113.1:<id1>` | `172.16.0.1:<id1>` | `172.217.175.238:<id1>` |
| icmp | `203.0.113.1:<id2>` | `172.16.0.2:<id2>` | `172.217.175.238:<id2>` |
| icmp | `203.0.113.1:<id3>` | `172.16.0.3:<id3>` | `172.217.175.238:<id3>` |
| udp | `203.0.113.1:<port>` | `172.16.0.x:<port>` | `8.8.8.8:53` |

Üç PC'nin hepsi aynı inside global adresi kullanıyor; satırları birbirinden ayıran şey port/ID. İki host aynı kaynak portu seçerse R1 birinin portunu değiştirerek çakışmayı önlüyor.

`203.0.113.1`, INTERNET router'ına doğrudan bağlı bir ağda olduğu için dönüş trafiği için ek bir rota gerekmiyor. NAT tablosunun gerçek çıktısı dosyada saklanmadığından değerleri yapı olarak yazdım.

## Static NAT, dynamic NAT ve PAT

| Özellik | Static NAT | Dynamic NAT | PAT |
| --- | --- | --- | --- |
| Eşleme | Birebir, kalıcı | Birebir, geçici | Çoka bir, port ile |
| Public adres ihtiyacı | Host sayısı kadar | Aynı anda çıkan host sayısı kadar | Bir adres yeterli |
| Dışarıdan erişim | Var | Eşleme varken | Genellikle yok |
| Tipik kullanım | İç sunucuyu yayınlamak | Nadir | Ev/ofis internet erişimi |

## Kontroller

```text
show ip nat translations
show ip nat statistics
show running-config | include nat|access-list
```

## Kalıcılık

INTERNET router'ının startup-config'i running-config ile aynı. R1'de NAT satırları ve ACL 1 yalnızca running-config'de. `POOL1` temizliğinden sonra R1'de `copy running-config startup-config` gerekiyor.

## Öğrendiklerim

- Dynamic NAT için ACL, havuz ve eşleme satırının birlikte çalıştığını uyguladım.
- NAT ACL'inin trafiği engellemek için değil, çevrilecek adresleri seçmek için kullanıldığını gördüm.
- Havuz adresleri bittiğinde yeni host'ların dışarı çıkamadığını PC3 ile test ettim.
- PAT'ın tek adresi port numaralarıyla paylaştırdığını NAT tablosunda inceledim.
- `interface ... overload` ile arayüz adresini NAT adresi olarak kullandım.
- NAT yapılandırmasını değiştirirken eski parçaları (havuz) temizlemenin ayrı bir adım olduğunu fark ettim.

## Sonuç

İki adreslik havuzla dynamic NAT kurup üçüncü host'un havuz tükendiği için dışarı çıkamadığını gördüm. Ardından R1'in G0/0 adresini kullanan PAT'a geçtim; üç PC aynı public adresi paylaşarak internete erişiyor. Kullanılmayan `POOL1` havuzunun silinmesi ve R1 konfigürasyonunun kaydedilmesi açık kalan adımlar.

## Kaynaklar

- [Cisco — Configuring Network Address Translation](https://www.cisco.com/c/en/us/support/docs/ip/network-address-translation-nat/13772-12.html)
- [RFC 3022 — Traditional IP Network Address Translator](https://www.rfc-editor.org/rfc/rfc3022.html)

[Önceki lab](day-44-static-nat.md) · [Lab kataloğu](../../README.md) · [Sonraki lab: Voice VLANs](day-46-voice-vlans.md)

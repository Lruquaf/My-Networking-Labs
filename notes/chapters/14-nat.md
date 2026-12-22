# NAT {#nat}

Private adresler (RFC 1918) internette yönlendirilmez. NAT, iç ağdaki private adresleri dış dünyaya çıkarken public adreslere çevirerek hem adres kıtlığını hafifletir hem de iç adres planını dışarıya gizler.

## Terimler

| Terim | Anlamı | Day 44 örneği |
| --- | --- | --- |
| Inside local | İç host'un iç ağdaki adresi | `172.16.0.1` |
| Inside global | İç host'un dışarıda göründüğü adres | `100.0.0.1` |
| Outside local | Dış host'un iç ağdan göründüğü adres | `8.8.8.8` |
| Outside global | Dış host'un gerçek adresi | `8.8.8.8` |

"Inside/outside" adresin **kime** ait olduğunu, "local/global" adresin **nereden** bakıldığında görüldüğünü söyler. Router'da arayüzler `ip nat inside` ve `ip nat outside` olarak işaretlenir; çeviri, paket inside'dan outside'a (veya tersine) geçerken yapılır.

## Türler

| Tür | Eşleme | Public adres ihtiyacı | Dışarıdan bağlantı |
| --- | --- | --- | --- |
| Static NAT | Birebir, kalıcı | Host başına bir | Mümkün |
| Dynamic NAT | Birebir, havuzdan geçici | Aynı anda çıkan host sayısı kadar | Eşleme varken |
| PAT (overload) | Çoka bir, port ile | Bir adres yeter | Genellikle yok |

```text
interface GigabitEthernet0/1
 ip nat inside
interface GigabitEthernet0/0
 ip nat outside
!
! Static
ip nat inside source static 172.16.0.1 100.0.0.1
!
! Dynamic
access-list 1 permit 172.16.0.0 0.0.0.255
ip nat pool POOL1 100.0.0.1 100.0.0.2 netmask 255.255.255.0
ip nat inside source list 1 pool POOL1
!
! PAT, arayüz adresiyle
ip nat inside source list 1 interface GigabitEthernet0/0 overload
```

NAT'taki ACL trafiği **engellemez**, yalnızca hangi kaynakların çevrileceğini **seçer**.

PAT her akışı kaynak port numarasıyla (ICMP'de Query ID ile) ayırır. İki iç host aynı kaynak portu seçerse router birinin portunu değiştirir. Ev ve ofis internet erişiminin neredeyse tamamı PAT'tır.

## Çevrilmeyen paket ne olur?

::: soru
NAT ACL'ine uymayan, çevrilmeyen bir paket ne olur? Aynı private IP ile mi gider? Router private IP'yi yine de yönlendirir mi?
:::

Evet. NAT yapılmayan paket kaynak adresi değişmeden, normal routing kurallarına göre iletilir. Router "private adresi yönlendirmem" diye bir kural uygulamaz; elinde hedefe giden rota varsa paketi gönderir. Sorun **dönüşte** çıkar: internetteki sunucu `172.16.0.1`'e cevap vermeye çalışır, ama internet router'larında RFC 1918 ağları için rota yoktur (servis sağlayıcılar bu adresleri filtreler). Yanıt kaybolur.

Day 44'ün ilk adımı tam olarak buydu: NAT olmadan PC1'in ping'i INTERNET router'ına ulaşıyordu, ama router'ın `172.16.0.0/24` için dönüş rotası yoktu.

| Durum | Sonuç |
| --- | --- |
| ACL'e uyan, havuzda yer var | Çevrilir ve iletilir |
| ACL'e uymayan | Çevrilmeden iletilir; dönüş yolu genellikle yok |
| ACL'e uyan ama havuz dolu (dynamic NAT) | Router paketi **düşürür**; `show ip nat statistics` misses sayacı artar |

Son satır Day 45'teki durumdu: iki adreslik havuz PC1 ve PC2'ye verildiği için PC3'ün paketleri düşürüldü. Çözüm PAT'a geçmekti.

## NAT tablosu

```text
R1# show ip nat translations
Pro  Inside global      Inside local       Outside local      Outside global
icmp 203.0.113.1:1      172.16.0.1:1       8.8.8.8:1          8.8.8.8:1
udp  203.0.113.1:1025   172.16.0.2:1025    8.8.8.8:53         8.8.8.8:53
---  100.0.0.1          172.16.0.1         ---                ---
```

Protokolsüz satırlar static eşlemelerdir. `clear ip nat translation *` yalnızca dinamik girdileri siler; static eşlemeler konfigürasyondan geldiği için kalır.

::: dikkat
Dinamik NAT'tan PAT'a geçerken önce `clear ip nat translation *`, sonra eski `ip nat inside source list 1 pool POOL1` satırını silmek gerekir. Kullanılmayan havuz da (`no ip nat pool POOL1`) temizlenmelidir; Day 45'te havuz konfigürasyonda kalmıştı.
:::

```text
show ip nat translations
show ip nat statistics
debug ip nat
```

::: lab
[Day 44 — Static NAT](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-44-static-nat.md), [Day 45 — Dynamic NAT ve PAT](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-45-dynamic-nat.md).
:::

<figure><img src="../docs/assets/day-45-topology.svg" alt="Day 45 topolojisi"><figcaption>Day 45: iç ağ, NAT yapan R1 ve internet.</figcaption></figure>

## Kendini sına

1. Static NAT'ta dış dünyadan inside global adrese başlatılan bağlantı iç host'a ulaşır mı?
2. Üç host'un iki adreslik dynamic NAT havuzuyla aynı anda dışarı çıkmaya çalışması ne sonuç verir?
3. NAT ACL'i bir paketi `deny` ile eşleştirirse paket engellenir mi?
4. `clear ip nat translation *` sonrası static girdiler neden kalır?

::: cevap
1\) Evet; static NAT çift yönlüdür. 2) Üçüncü host'un paketleri düşürülür. 3) Hayır; yalnızca çevrilmez ve çevrilmeden iletilir. 4) Konfigürasyondan geldikleri için; dinamik akış girdileri değildirler.
:::

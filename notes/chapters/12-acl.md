# Access Control List'ler {#acl}

ACL, bir router arayüzünden geçen paketleri kurallara göre izin verilen ve engellenen olarak ayırır. Aynı yapı NAT, QoS ve VTY erişimi gibi yerlerde "hangi trafik?" sorusunu cevaplamak için de kullanılır.

## Temel kurallar

- ACL satırları (ACE) **yukarıdan aşağıya** okunur; ilk eşleşen satır uygulanır, sonrakilere bakılmaz.
- Listenin sonunda görünmeyen bir **implicit deny any** vardır. Hiçbir satırla eşleşmeyen paket engellenir.
- Bir arayüzde **yön başına, protokol başına bir ACL** uygulanabilir (inbound ve outbound).
- Router'ın **kendi ürettiği** trafik (örneğin router'dan atılan ping) outbound ACL'e takılmaz.

## Wildcard mask

Wildcard mask'te `0` "bu bit eşleşmeli", `1` "bu bit önemsiz" demektir. Subnet mask'in tersidir: `/24` için `0.0.0.255`, `/26` için `0.0.0.63`.

| Yazım | Anlamı |
| --- | --- |
| `192.168.1.0 0.0.0.255` | 192.168.1.0/24 |
| `host 192.168.1.10` | Tek adres (`0.0.0.0`) |
| `any` | Her adres (`0.0.0.0 255.255.255.255`) |

## Standart ve extended ACL

| | Standart | Extended |
| --- | --- | --- |
| Numara | 1–99, 1300–1999 | 100–199, 2000–2699 |
| Eşleşen alan | Yalnızca kaynak IP | Protokol, kaynak/hedef IP, kaynak/hedef port |
| Yerleştirme | **Hedefe yakın** | **Kaynağa yakın** |

Standart ACL yalnızca kaynağa baktığı için kaynağa yakın konulursa o kaynağın **her yere** erişimini keser; bu yüzden hedefe yakın yerleştirilir. Extended ACL trafiği tam tanımlayabildiği için kaynağa yakın konulur; gereksiz trafik ağda hiç ilerlemez.

```text
! Standart, isimli
ip access-list standard TO_SRV1
 10 permit 192.168.1.0 0.0.0.255
 20 deny any
interface GigabitEthernet0/1
 ip access-group TO_SRV1 out
!
! Extended, numaralı
access-list 100 permit tcp 192.168.1.0 0.0.0.255 host 10.0.0.100 eq 443
access-list 100 deny icmp 192.168.1.0 0.0.0.255 host 10.0.0.100 echo
access-list 100 permit ip any any
interface GigabitEthernet0/0
 ip access-group 100 in
```

İsimli ACL'lerde satırlar sıra numarasıyla eklenip silinebilir (`no 20`, `15 permit ...`). Numaralı ACL'ler de `ip access-list extended 100` moduyla aynı şekilde düzenlenebilir.

Port operatörleri: `eq`, `neq`, `gt`, `lt`, `range`. Port yalnızca `tcp` veya `udp` protokolüyle yazılabilir; `ip` tüm IP trafiğini, `icmp` ICMP'yi temsil eder.

## VTY erişimini kısıtlamak

```text
access-list 1 permit host 192.168.1.10
line vty 0 15
 access-class 1 in
```

VTY hatlarında `ip access-group` değil `access-class` kullanılır.

::: dikkat
Day 34'te R2 G0/1'e `TO_SRV_2` yerine `TO_SRV1` ACL'ini uygulamışım; `TO_SRV_2` tanımlı ama hiç kullanılmıyordu. ACL yazdıktan sonra `show ip interface G0/1` ile **hangi ACL'in hangi yönde** bağlı olduğunu mutlaka kontrol et. `show access-lists` çıktısındaki eşleşme sayaçları da kuralların gerçekten tetiklenip tetiklenmediğini gösterir.
:::

```text
show access-lists
show ip access-lists TO_SRV1
show ip interface GigabitEthernet0/1
```

::: lab
[Day 34 — Standard ACLs](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-34-standard-acls.md), [Day 35 — Extended ACLs](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-35-extended-acls.md), [Day 42 — SSH](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-42-ssh.md).
:::

## Kendini sına

1. `/27` ağı için wildcard mask nedir?
2. Yalnızca `permit` satırları olan bir ACL'de eşleşmeyen trafik ne olur?
3. Standart ACL neden hedefe yakın yerleştirilir?
4. `access-list 100 permit ip any eq 80 any` neden hatalıdır?

::: cevap
1\) `0.0.0.31`. 2) Implicit deny ile engellenir. 3) Yalnızca kaynağa baktığı için kaynağa yakın konulursa kaynağın tüm hedeflere erişimini engeller. 4) Port yalnızca `tcp`/`udp` ile yazılabilir.
:::

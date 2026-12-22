# Ekler {#ekler .unnumbered}

## A. Sorun giderme kontrol listesi {.unnumbered}

Bir bağlantı çalışmadığında katmanları aşağıdan yukarıya kontrol et:

| Katman | Soru | Komut |
| --- | --- | --- |
| L1 | Kablo doğru mu, port up/up mı, hız/duplex uyumlu mu? | `show ip interface brief`, `show interfaces` |
| L2 | Port doğru VLAN'da mı, trunk VLAN'ı taşıyor mu, STP bloklamış mı, port err-disabled mı? | `show vlan brief`, `show interfaces trunk`, `show spanning-tree`, `show interfaces status` |
| L2 güvenlik | Port security, DHCP snooping veya DAI engelliyor mu? | `show port-security`, `show ip dhcp snooping`, `show ip arp inspection` |
| L3 host | IP, mask ve gateway doğru mu? | `ipconfig /all` |
| L3 komşu | ARP/ND çözülüyor mu? | `show ip arp`, `show ipv6 neighbors` |
| L3 routing | Gidiş **ve dönüş** rotası var mı? Komşuluklar kurulu mu? | `show ip route`, `show ip ospf neighbor` |
| Politika | ACL veya NAT trafiği değiştiriyor/engelliyor mu? | `show access-lists`, `show ip nat translations` |
| L7 | DNS çözülüyor mu, servis çalışıyor mu? | `nslookup`, `show hosts` |
| Kalıcılık | Değişiklik kaydedildi mi? | `show startup-config`, `copy running-config startup-config` |

Lab raporlarımdaki en sık bulgu son satırdı: birçok labda doğru yapılandırma yalnızca running-config'de kalmıştı.

## B. Sık kullanılan komutlar {.unnumbered}

| Amaç | Komut |
| --- | --- |
| Arayüz özeti | `show ip interface brief` · `show ipv6 interface brief` |
| Konfigürasyon | `show running-config` · <code>show run &#124; section ospf</code> · <code>show run &#124; include nat</code> |
| Kaydetme | `copy running-config startup-config` · `write memory` |
| Routing table | `show ip route` · `show ip route ospf` · `show ipv6 route` |
| MAC ve ARP | `show mac address-table` · `show ip arp` |
| VLAN ve trunk | `show vlan brief` · `show interfaces trunk` · `show interfaces switchport` |
| STP | `show spanning-tree` · `show spanning-tree vlan 10` |
| EtherChannel | `show etherchannel summary` |
| OSPF | `show ip ospf neighbor` · `show ip ospf interface brief` · `show ip ospf database` |
| HSRP | `show standby brief` |
| ACL | `show access-lists` · `show ip interface G0/0` |
| NAT | `show ip nat translations` · `show ip nat statistics` |
| DHCP | `show ip dhcp binding` · `show ip dhcp snooping binding` |
| Komşu keşfi | `show cdp neighbors detail` · `show lldp neighbors` |
| NTP ve saat | `show ntp associations` · `show clock detail` |
| Log | `show logging` |
| SSH | `show ip ssh` · `show ssh` |
| QoS | `show policy-map interface G0/0/0` |
| Port security | `show port-security interface F0/1` |
| Dosyalar | `show flash:` · `show version` |

CLI kısayolları: `?` yardım, `Tab` tamamlama, `Ctrl+Shift+6` bir işlemi (ping, traceroute, DNS sorgusu) kesme, `do` ile config modunda `show` çalıştırma, `terminal length 0` sayfalamayı kapatma.

## C. Kaynaklar {.unnumbered}

- [Jeremy's IT Lab — CCNA 200-301](https://courses.jeremysitlab.com/p/ccna)
- [Cisco teknik dokümantasyonu](https://www.cisco.com/c/en/us/support/index.html)
- [RFC Editor](https://www.rfc-editor.org/): RFC 791 (IPv4), RFC 826 (ARP), RFC 1918 (private adresler), RFC 2131 (DHCP), RFC 2328 (OSPFv2), RFC 2474 (DSCP), RFC 2784 (GRE), RFC 3022 (NAT), RFC 4291 (IPv6 adresleme), RFC 4861 (Neighbor Discovery), RFC 5415 (CAPWAP), RFC 5737 (dokümantasyon adresleri), RFC 5952 (IPv6 yazımı)
- [NIST SP 800-145 — The NIST Definition of Cloud Computing](https://csrc.nist.gov/pubs/sp/800/145/final)
- [Lab raporlarım](https://github.com/Lruquaf/My-Networking-Labs#lab-kataloğu)

Bu notlar kişisel çalışma notlarıdır. Kursun özgün materyalleri ilgili sahiplerine aittir.

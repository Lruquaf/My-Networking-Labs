# Bu kitap nasıl okunur {#giris .unnumbered}

Bu notlar, Jeremy's IT Lab CCNA 200-301 kursunu izlerken sorduğum sorulardan ve Packet Tracer'da yaptığım 48 labdan derlendi. Amaç komutları ezberlemek değil, her protokolün **hangi problemi çözmek için var olduğunu** anlamak. Bu yüzden bölümler önce problemi, sonra çözümü, en son da Cisco komutlarını ve doğrulama adımlarını anlatıyor.

## Bölümlerin yapısı {.unnumbered}

Her bölüm aynı iskeleti izliyor:

- **Kavram:** Protokolün ne yaptığı ve neden gerektiği.
- **Mekanizma:** Paketin, frame'in veya mesajın adım adım ne yaşadığı.
- **Yapılandırma ve doğrulama:** Kursta kullanılan IOS komutları ve kontrol için `show` komutları.
- **Sık yapılan hatalar:** Kendi lablarımda düştüğüm veya kursta yanlış anladığım noktalar.
- **Kendini sına:** Bölümün sonunda kısa sorular ve cevapları.

Metnin içinde dört tür kutu var:

::: soru
Kurs sırasında takıldığım ve bu bölümün cevapladığı soru.
:::

::: not
Ezberlenecek değil, anlaşılıp akılda tutulacak temel fikir.
:::

::: dikkat
Lablarda veya sınav sorularında sık yapılan bir hata.
:::

::: lab
Konunun uygulandığı Packet Tracer labları ve teknik raporları.
:::

## Kitabın haritası {.unnumbered}

| Kısım | Bölümler | Ana soru |
| --- | --- | --- |
| Temeller | Fiziksel katman, katmanlama, Ethernet, IPv4, TCP/UDP | Bir bit, frame ve paket nasıl taşınır? |
| Switching | VLAN, trunk, SVI, STP, EtherChannel | Bir LAN içinde trafik nasıl ayrılır ve döngüsüz tutulur? |
| Routing | Statik routing, OSPF, EIGRP, HSRP | Ağlar arası yol nasıl seçilir ve yedeklenir? |
| IPv6 | Adres türleri, link-local, statik rotalar | IPv4'ten ne farklı ve neden? |
| Servisler ve güvenlik | ACL, NAT, NTP, DNS, DHCP, SNMP, Syslog, SSH, QoS, L2 güvenliği | Ağ nasıl yönetilir ve korunur? |
| WAN, cloud, wireless | VPN, MPLS, GRE, cloud, WLAN | Ağ binanın dışına nasıl genişler? |

## Okuma önerisi {.unnumbered}

İlk okumada bölüm sırasını izle; her bölüm bir öncekinin kavramlarına dayanıyor. Tekrar ederken bölüm sonlarındaki soruları cevaplamaya çalış, ardından ilgili labı Packet Tracer'da aç ve **önce tahmin et, sonra Simulation Mode ile gözlemle**. Bir sorunu çözerken katmanları aşağıdan yukarıya kontrol etmek (fiziksel bağlantı → VLAN/STP → IP ve gateway → routing → ACL/NAT → uygulama) çoğu hatayı birkaç dakikada buldurur.

::: not
Bir paketin yolculuğunu her hop'ta **kaynak/hedef MAC, kaynak/hedef IP ve TTL** olarak elle yazabiliyorsan, CCNA'daki routing ve switching sorularının büyük kısmını mantıkla çözebilirsin.
:::

## Bu notlar nasıl oluştu {.unnumbered}

Notların ilk sürümü, kurs boyunca bir yapay zekâ asistanıyla yürüttüğüm uzun bir soru-cevap sohbetinden derlenmişti (Part 1: Ethernet'ten OSPF'e). Bu sürümde:

- Sohbetin ikinci yarısındaki konular (IPv6, port numaraları, loopback, DNS, NAT, QoS, HSRP, VPN/MPLS, cloud, wireless) eklendi.
- İçerik sohbet sırasına göre değil, konu sırasına göre yeniden düzenlendi.
- Her konu, ilgili labın raporundaki gerçek bulgularla (yanlış ACL yönü, eksik DHCP snooping komutu, kaydedilmemiş konfigürasyonlar gibi) desteklendi.
- Kursun ekran görüntüleri yerine kendi tablolarım ve lab diyagramlarım kullanıldı.
- Kaynak dosyalar repodaki `notes/chapters` klasöründe Markdown olarak tutuluyor; PDF `python3 notes/build.py` ile yeniden üretilebiliyor.

Asistan açıklamalarındaki teknik iddiaları RFC'ler, Cisco dokümantasyonu ve kendi lab çıktılarımla karşılaştırdım; düzelttiğim basitleştirmeleri ilgili bölümlerde "Sık yapılan hata" kutularında belirttim.

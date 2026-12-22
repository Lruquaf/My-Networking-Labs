# Day 42 — Yeni Switch'in Yönetim Ayarları ve SSH

Bu labda ağa yeni eklenmiş, hiç yapılandırılmamış SW2'yi console üzerinden hazırladım. Hostname, enable secret, yerel kullanıcı, yönetim SVI'ı ve default gateway'i tanımladım. Console hattını yerel kullanıcıyla korudum. Ardından SW2'yi uzaktan yalnızca SSH ile yönetilebilir hale getirdim ve VTY erişimini sadece PC1'e açık bırakan bir ACL ekledim.

| Alan | Açıklama |
| --- | --- |
| Lab dosyası | [Day 42 Lab - SSH.pkt](../../labs/Day%2042%20Lab%20-%20SSH.pkt) |
| Konu | Switch yönetim SVI'ı, console güvenliği, RSA anahtarı, SSH, VTY `access-class` |
| Ortam | Cisco Packet Tracer 9.0.1 |
| Cihazlar | İki Cisco 2911, iki 2960-24TT, bir PC ve bir laptop |
| Yönetilen cihaz | SW2 — VLAN 1 SVI `192.168.2.253/24`, gateway R2 `192.168.2.254` |
| İzinli yönetim istasyonu | PC1 — `192.168.1.1` |

## Topoloji

![Day 42 — PC1'den SW2'ye SSH ve laptop ile console erişimi](../assets/day-42-topology.svg)

| Birinci uç | İkinci uç | Kablo | Ağ |
| --- | --- | --- | --- |
| PC1 F0 | SW1 F0/1 | Straight-through | `192.168.1.0/24` |
| SW1 G0/1 | R1 G0/1 | Straight-through | `192.168.1.0/24` |
| R1 G0/0 | R2 G0/0 | Crossover | `10.0.0.0/30` |
| R2 G0/1 | SW2 G0/1 | Straight-through | `192.168.2.0/24` |
| Laptop1 RS-232 | SW2 Console | Rollover | Out-of-band |

R1 ve R2'de karşılıklı default route'lar, SW1'de yönetim SVI'ı (`192.168.1.253`) ve default gateway hazır geldi.

## 1. adım: Temel ayarlar (console üzerinden)

```text
hostname SW2
enable secret <parola>
username jeremy secret <parola>
!
interface Vlan1
 ip address 192.168.2.253 255.255.255.0
 no shutdown
!
ip default-gateway 192.168.2.254
```

`enable secret` ve `username ... secret` parolaları type 5 (MD5) hash olarak saklıyor. `enable password` veya `username ... password` ile yazılan düz metin parolalardan farklı olarak running-config'e bakan biri parolayı doğrudan okuyamıyor. Bu raporda görevde verilen parolaları ve hash değerlerini yazmadım.

Switch Layer 2 cihaz olduğu için kendi ürettiği trafik (SSH yanıtları, ping) için routing table'a değil `ip default-gateway`'e bakıyor. Bu ayar olmadan SW2, kendi subnet'i dışındaki PC1'e yanıt veremez.

### Komut geçmişinden düzeltmeler

- `ip default-gateway` komutuna önce maske de ekledim (`... 192.168.2.254 255.255.255.0`). Komut maske almıyor; IOS fazla parametreyi yok sayıp adresi kaydetti, ben de komutu maskesiz tekrar girdim.
- VLAN 1 SVI'ına adres verdikten sonra arayüzü açmayı unuttum. R2'den `192.168.2.253`'e attığım ping'ler başarısız oldu. SVI'ı `no shutdown` ile açtıktan sonra ping'i tekrar denedim. Varsayılan olarak `interface Vlan1` kapalı geliyor.

## 2. adım: Console güvenliği

```text
line console 0
 login local
 exec-timeout 5 0
```

`login local`, console'a bağlanan kişiden yerel kullanıcı adı ve parola istiyor. `exec-timeout 5` yazdım; IOS bunu `5 0` (5 dakika, 0 saniye) olarak gösteriyor. Boşta kalan oturum 5 dakika sonra kapanıyor; açık bırakılmış bir console oturumunun başkası tarafından kullanılma riskini azaltıyor.

## 3. adım: SSH

```text
ip domain-name jeremysitlab.com
crypto key generate rsa        ! modulus: 2048
!
access-list 1 permit host 192.168.1.1
!
line vty 0 15
 login local
 exec-timeout 5 0
 transport input ssh
 access-class 1 in
```

| Ayar | Amacı |
| --- | --- |
| `ip domain-name` | RSA anahtarının adı hostname + domain'den oluşur; ikisi de gerekli |
| `crypto key generate rsa` (2048) | SSH için anahtar çiftini üretir |
| `login local` | VTY'de yerel kullanıcı doğrulaması |
| `transport input ssh` | Telnet'i kapatır, yalnızca SSH kabul eder |
| `access-class 1 in` | VTY'ye yalnızca ACL 1'deki kaynaktan bağlantıya izin verir |

İlk denemede `crypto key generate rsa`'yı domain adı tanımlamadan çalıştırdım; IOS anahtar üretmek için domain adı istediği için işlem tamamlanmadı. `ip domain-name` ekledikten sonra komutu tekrar çalıştırdım. Kaydedilmiş dosyada SW2'nin anahtarının 2048 bit olduğu görülüyor.

`line vty 0 15`, switch'in 16 VTY hattının hepsini kapsıyor. Yalnızca `0 4`'ü yapılandırmak, 5–15 hatlarını farklı ayarlarla açık bırakabilirdi.

### `access-class` ile `access-group` farkı

`access-class`, ACL'i bir arayüze değil VTY hatlarına uyguluyor. Switch'in ilettiği kullanıcı trafiğini etkilemiyor; yalnızca switch'in kendisine yapılan Telnet/SSH bağlantılarını filtreliyor. ACL 1'in sonundaki örtük `deny any` yüzünden PC1 dışındaki her kaynak reddediliyor.

Komut geçmişinde bu farkın pratik bir sonucu var: `access-class` eklenmeden önce R2'den `ssh -l jeremy 192.168.2.253` ile bağlandım. ACL'i ekledikten sonra R2'den tekrar denediğimde bağlantının kaynağı `192.168.2.254` oluyor ve ACL 1 bunu reddediyor. Bu, kısıtlamanın beklendiği gibi çalıştığını gösteren bir test.

### SSH sürümü

Konfigürasyonda `ip ssh version 2` yok. 768 bit ve üzeri anahtarla SSH sürüm 1.99 (hem v1 hem v2) çalışıyor. Görev bunu istemiyordu, ama SSHv1'in bilinen zayıflıkları nedeniyle `ip ssh version 2` eklemek iyi bir pratik.

## Beklenen erişim sonuçları

| Kaynak | Yöntem | Sonuç |
| --- | --- | --- |
| PC1 `192.168.1.1` | `ssh -l jeremy 192.168.2.253` | İzin |
| PC1 | `telnet 192.168.2.253` | Red (`transport input ssh`) |
| R2 `192.168.2.254` | SSH | Red (`access-class 1`) |
| Laptop1 | Console | Kullanıcı adı/parola ile izin |

## Kontroller

```text
show ip interface brief
show ip ssh
show ssh
show access-lists
show running-config | section line
```

## Kalıcılık

SW2'de **hiç startup-config yok**; bütün ayarlar yalnızca running-config'de. Switch yeniden başlarsa ilk günkü yapılandırılmamış haline döner. SW2'de `copy running-config startup-config` en önemli açık adım. R1'in running-config'inde ayrıca `ip domain-name jeremysitlab.com` var; bu satır görevle ilgili değil ve kaydedilmemiş.

## Öğrendiklerim

- Yeni bir switch'i console üzerinden sıfırdan yönetilebilir hale getirdim.
- `secret` ile `password` arasındaki saklama farkını uyguladım.
- Layer 2 switch'in kendi trafiği için `ip default-gateway` kullandığını gördüm.
- VLAN 1 SVI'ının varsayılan olarak kapalı geldiğini ping hatasıyla fark ettim.
- RSA anahtarı için hostname ve domain adının gerekli olduğunu öğrendim.
- `access-class` ile VTY erişimini tek bir yönetim istasyonuna sınırladım ve başka kaynaktan reddedilmeyi test ettim.

## Sonuç

SW2'ye temel kimlik, yönetim adresi ve gateway ayarlarını verdim. Console ve VTY hatlarını yerel kullanıcı ve 5 dakikalık zaman aşımıyla korudum, 2048 bit RSA ile SSH'ı açıp Telnet'i kapattım ve VTY'yi yalnızca PC1'e açtım. SW2'nin konfigürasyonunun kaydedilmesi ve PC1'den SSH bağlantısının doğrulanması açık kalan adımlar.

## Kaynaklar

- [Cisco — Configuring Secure Shell](https://www.cisco.com/c/en/us/td/docs/ios-xml/ios/sec_usr_ssh/configuration/15-s/sec-usr-ssh-15-s-book/sec-usr-ssh-sec-shell.html)
- [RFC 4253 — SSH Transport Layer Protocol](https://www.rfc-editor.org/rfc/rfc4253.html)

[Önceki lab](day-41-syslog.md) · [Lab kataloğu](../../README.md) · [Sonraki lab: FTP & TFTP](day-43-ftp-tftp.md)

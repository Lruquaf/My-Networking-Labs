# QoS {#qos}

Bir link tıkanmadığı sürece her paket sırasıyla gönderilir ve QoS'a gerek yoktur. Tıkanıklık anında ise bir sesli görüşme paketi ile bir dosya indirme paketi aynı kuyrukta beklerse ses bozulur. QoS, tıkanıklık sırasında **hangi trafiğin önce, ne kadar ve hangi kayıpla** gönderileceğini belirler.

## Trafiğin dört özelliği

| Özellik | Anlamı | Ses için öneri |
| --- | --- | --- |
| Bant genişliği | Linkin taşıyabildiği veri | Görüşme başına ~30–128 kbps |
| Gecikme (delay) | Uçtan uca süre | ≤ 150 ms tek yön |
| Jitter | Gecikmedeki değişkenlik | ≤ 30 ms |
| Kayıp (loss) | Düşen paket oranı | ≤ %1 |

Etkileşimli ses ve görüntü bu değerlere duyarlıdır; e-posta ve dosya aktarımı değildir.

## Adımlar

| Adım | Ne yapılır | Araçlar |
| --- | --- | --- |
| Sınıflandırma | Trafiği türüne göre ayırma | ACL, NBAR (`match protocol`), DSCP/CoS değeri |
| İşaretleme | Pakete öncelik değeri yazma | DSCP (L3), CoS/PCP (L2, 802.1Q) |
| Kuyruklama | Tıkanıklıkta gönderme sırası | CBWFQ, LLQ |
| Tıkanıklıktan kaçınma | Kuyruk dolmadan seçici düşürme | WRED |
| Policing / shaping | Hızı sınırlama | `police`, `shape` |

İşaretleme genellikle trafiğin ağa girdiği ilk güvenilir noktada yapılır (**trust boundary**). IP telefonu kendi trafiğini işaretler ve switch bu işarete güvenir; PC'den gelen işaretlere güvenilmez ve yeniden yazılır.

## DSCP

DSCP, IPv4 başlığındaki ToS byte'ının (IPv6'da Traffic Class) ilk 6 bitidir.

| Değer | Ad | Kullanım |
| --- | --- | --- |
| 0 | Default / BE | Best effort |
| 46 | EF | Ses (öncelikli kuyruk) |
| 10, 12, 14 | AF11, AF12, AF13 | Sınıf 1 |
| 18, 20, 22 | AF21, AF22, AF23 | Sınıf 2 |
| 26, 28, 30 | AF31, AF32, AF33 | Sınıf 3 |
| 34, 36, 38 | AF41, AF42, AF43 | Sınıf 4 (genellikle görüntü) |
| 8, 16, 24 … 56 | CS1–CS7 | Eski IP Precedence ile uyumlu |

AF değerlerinde ilk rakam sınıfı, ikinci rakam **düşürülme önceliğini** gösterir: tıkanıklıkta AF33, AF31'den önce düşürülür. Ondalık değer = 8 × sınıf + 2 × düşürülme önceliği (AF31 = 26). CS değeri = 8 × sınıf (CS2 = 16).

## Kuyruklama: CBWFQ ve LLQ

- **CBWFQ**, her sınıfa tıkanıklık anında **en az** belirli bir bant genişliği garanti eder (`bandwidth percent`).
- **LLQ**, bir sınıfı her zaman diğerlerinden önce gönderilen **öncelikli kuyruğa** koyar (`priority percent`). Öncelikli kuyruk diğerlerini aç bırakmasın diye tıkanıklıkta belirlenen oranla sınırlanır.

```text
class-map match-all HTTPS_MAP
 match protocol https
policy-map G0/0/0_OUT
 class HTTPS_MAP
  set ip dscp af31
  priority percent 10
 class class-default
  fair-queue
interface GigabitEthernet0/0/0
 service-policy output G0/0/0_OUT
```

Bir sınıfta `priority` ve `bandwidth` birlikte olamaz. Day 47'de HTTP ve ICMP sınıflarına yanlışlıkla `priority` vermiştim; `no priority` ile kaldırıp `bandwidth percent` yazdım.

## Policing ve shaping

::: soru
QoS'tan sonraki policing ve shaping kısmını hiç anlamadım. Burst, remarking, inbound/outbound ne demek?
:::

Bir şirket servis sağlayıcıdan 1 Gbps fiziksel bir link alıp yalnızca 100 Mbps hizmet için ödeme yaptığını düşün. İki tarafın da bu sınırı uygulaması gerekir:

| | Policing | Shaping |
| --- | --- | --- |
| Fazla trafik | Düşürür veya yeniden işaretler | Tamponda bekletir, sonra gönderir |
| Etkisi | Ani kayıp; TCP yavaşlar | Ek gecikme, daha düzgün akış |
| Yön | Genellikle **inbound** (servis sağlayıcı müşteriden gelen trafiği sınırlar) | Yalnızca **outbound** (müşteri kendi çıkışını sözleşmeye uydurur) |

- **Burst:** Kısa süreli olarak ortalama hızın üzerine çıkmaya izin verilen veri miktarı. Trafik doğası gereği patlamalıdır; küçük aşımlar hemen cezalandırılmaz.
- **Remarking:** Policer'ın sınırı aşan paketi düşürmek yerine daha düşük öncelikli bir DSCP ile işaretleyip geçirmesi. Ağda daha sonra tıkanıklık olursa önce bu paketler düşer.

Shaping'in outbound olması mantıklıdır: henüz gönderilmemiş paketler bekletilebilir, ama gelmiş paketler ancak kabul edilir veya düşürülür.

::: lab
[Day 46 — Voice VLANs](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-46-voice-vlans.md): ses trafiğinin CoS etiketi. [Day 47 — QoS](https://github.com/Lruquaf/My-Networking-Labs/blob/main/docs/labs/day-47-qos.md): sınıflandırma, DSCP ve LLQ/CBWFQ.
:::

## Kendini sına

1. AF41 ve AF43'ten hangisi tıkanıklıkta önce düşürülür?
2. EF'nin ondalık değeri nedir ve hangi trafik için kullanılır?
3. Shaping neden inbound uygulanamaz?
4. LLQ'daki trafik neden sınırlanır?

::: cevap
1\) AF43 (düşürülme önceliği yüksek). 2) 46; ses. 3) Gelmiş paketi bekletmenin anlamı yoktur, yalnızca kabul veya düşürme yapılabilir. 4) Diğer kuyrukları aç bırakmaması için.
:::

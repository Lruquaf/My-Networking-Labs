# Cloud computing {#cloud}

::: soru
Cloud konusundaki SaaS, PaaS ve IaaS kısmını örneklerle baştan açıklar mısın?
:::

Geleneksel (**on-premises**) modelde bir şirket sunucuları satın alır, kendi veri merkezine kurar, elektriği, soğutmayı, işletim sistemini ve yazılımı kendisi yönetir. **Cloud computing**'de ise bu kaynaklar bir sağlayıcıdan ihtiyaç kadar, internet veya özel bağlantı üzerinden kiralanır.

NIST tanımına göre cloud'un beş özelliği vardır: istek üzerine self-servis, geniş ağ erişimi, kaynak havuzu (birçok müşteri aynı donanımı paylaşır), hızlı esneklik (ölçeklenme) ve ölçülen hizmet (kullandığın kadar öde).

## Servis modelleri

Üç model, sorumluluğun **nerede el değiştirdiğiyle** ayrılır:

| Katman | On-prem | IaaS | PaaS | SaaS |
| --- | --- | --- | --- | --- |
| Uygulama | Müşteri | Müşteri | Müşteri | Sağlayıcı |
| Veri | Müşteri | Müşteri | Müşteri | Müşteri (içerik) |
| Runtime, middleware | Müşteri | Müşteri | Sağlayıcı | Sağlayıcı |
| İşletim sistemi | Müşteri | Müşteri | Sağlayıcı | Sağlayıcı |
| Sanallaştırma | Müşteri | Sağlayıcı | Sağlayıcı | Sağlayıcı |
| Sunucu, depolama, ağ | Müşteri | Sağlayıcı | Sağlayıcı | Sağlayıcı |

- **SaaS (Software as a Service):** Hazır uygulamayı kullanırsın. Gmail, Microsoft 365, Webex. Sen yalnızca kullanıcıları ve verini yönetirsin.
- **PaaS (Platform as a Service):** Kodunu yüklersin, platform çalıştırır. Google App Engine, Heroku, AWS Elastic Beanstalk. Sunucuyu, işletim sistemini ve ölçeklemeyi düşünmezsin.
- **IaaS (Infrastructure as a Service):** Sanal sunucu, disk ve ağ kiralarsın. AWS EC2, Azure VM. İşletim sisteminden yukarısı senindir.

Tek örnekle: bir web sitesi yayınlamak istiyorsun. IaaS'ta bir sanal makine kiralayıp üzerine Linux, web sunucusu ve kodunu kurarsın. PaaS'ta yalnızca kodunu yüklersin. SaaS'ta hazır bir site oluşturucu (örneğin bir blog hizmeti) kullanırsın.

## Dağıtım modelleri

| Model | Kimin için |
| --- | --- |
| Public cloud | Herkese açık sağlayıcı (AWS, Azure, Google Cloud) |
| Private cloud | Tek bir kurum için; kurumun kendi veri merkezinde veya sağlayıcıda |
| Community cloud | Ortak gereksinimli kurumlar (örneğin kamu kuruluşları) |
| Hybrid cloud | İki veya daha fazla modelin birlikte kullanımı |

## Sanallaştırma

Cloud'un teknik temeli sanallaştırmadır. **Hypervisor**, tek bir fiziksel sunucuda birden çok sanal makineyi (VM) çalıştırır. Type 1 (bare-metal: VMware ESXi, Hyper-V) doğrudan donanım üzerinde çalışır; Type 2 (hosted: VirtualBox) bir işletim sistemi üzerinde. VM'ler sunucunun içindeki **sanal switch** (vSwitch) ile birbirine ve fiziksel ağa bağlanır; vSwitch de VLAN ve trunk kullanır. **Container**'lar (Docker) işletim sistemi çekirdeğini paylaşan daha hafif bir alternatiftir.

## Cloud'un ağla ilişkisi

Cloud'a taşınan uygulamaya erişim, ağ tasarımını doğrudan etkiler:

| Bağlantı | Artı | Eksi |
| --- | --- | --- |
| İnternet | Ucuz, kolay | Güvenlik ve performans garantisi yok |
| İnternet üzerinden VPN | Şifreli | Performans garantisi yok |
| Özel WAN / MPLS | SLA'lı performans | Pahalı |
| Intercloud exchange | Birden çok cloud'a tek bağlantı | Ek hizmet maliyeti |

Şubelerin trafiği merkezden geçirilerek mi (backhaul), yoksa doğrudan internetten mi cloud'a gideceği de bir tasarım kararıdır.

## Kendini sına

1. Bir şirket kendi kodunu yükleyip sunucu yönetmeden çalıştırıyorsa hangi modeli kullanıyor?
2. IaaS'ta işletim sistemi güncellemelerinden kim sorumludur?
3. Hybrid cloud nedir?

::: cevap
1\) PaaS. 2) Müşteri. 3) Örneğin private ve public cloud'un birlikte kullanıldığı model.
:::

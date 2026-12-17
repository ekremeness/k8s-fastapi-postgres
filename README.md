# Kubernetes FastAPI + PostgreSQL Stack (HA, Self-Healing & Autoscaling)

Üretim (production) standartlarında **Kubernetes** mimarisi: Yüksek erişilebilirlik (`replicas: 3`), otomatik iyileştirme (`Self-Healing`), sağlık kontrolleri (`Readiness` & `Liveness Probes`), şifre yönetimi (`Secret`), kalıcı veri (`PVC`), ağ izolasyonu (`ClusterIP` vs `LoadBalancer`) ve otomatik ölçekleme (`HPA`).

## Mimari

```
[Kullanici / Tarayici]
          |
          v  (http://localhost:8082)
 [ fastapi-service (LoadBalancer) ]   <-- Trafigi 3 Pod'a esit dagitir
          |
   +------+------+
   |      |      |
[Pod 1][Pod 2][Pod 3]   <-- FastAPI (Multi-stage, Non-root, CPU/RAM limits, HPA 2-6)
          |
          v  (Sadece ic ag: ClusterIP, Port 5432)
 [ postgres-service (ClusterIP) ]
          |
    [ PostgreSQL ]  <-- Secret (kimlik) + PVC (1Gi kalici disk)
```

> **Özellik:** `/visits` adresini her yenilediğinde `served_by_pod` alanının farklı Pod adlarına döndüğünü görerek Kubernetes **Load Balancing** mekanizmasını canlı gözlemleyebilirsin!

## Kubernetes Dosyaları

| Dosya | Ne İşe Yarar? |
| :--- | :--- |
| `k8s/01-namespace.yaml` | Tüm kaynakları `devops-app` ad alanında izole eder |
| `k8s/02-secret.yaml` | Veritabanı kimlik bilgilerini `Secret` olarak saklar *(Üretimde External Secrets / Vault kullanılır)* |
| `k8s/03-postgres-pvc.yaml` | PostgreSQL verileri Pod silinse bile kaybolmasın diye `1Gi` kalıcı disk ayırır |
| `k8s/04-postgres.yaml` | PostgreSQL Deployment + `pg_isready` sağlık kontrolleri + sadece iç ağa açık `ClusterIP` Service |
| `k8s/05-api.yaml` | 3 kopyalı FastAPI Deployment + `/health` probes + kaynak limitleri + `LoadBalancer` Service |
| `k8s/06-hpa.yaml` | CPU kullanımı %70'i geçtiğinde Pod sayısını otomatik olarak 2'den 6'ya çıkaran `HPA` |

## Çalıştırma (Docker Desktop Kubernetes)

```bash
# 1. Uygulamanin Docker imajini olustur
docker build -t k8s-fastapi-app:v1 ./app

# 2. Tum Kubernetes manifestlerini sirayla uygula
kubectl apply -f k8s/

# 3. Kaynaklarin hazir oldugunu dogrula
kubectl get all -n devops-app
```

## Canlı Test & DevOps Deneyleri

Tarayıcıdan veya terminalden test et:
- `http://localhost:8082/health` → Sağlık durumu ve yanıt veren Pod adı
- `http://localhost:8082/visits` → Sayfayı yeniledikçe sayaç artar ve `served_by_pod` değişir (Load Balancing!)

*(Not: `LoadBalancer` doğrudan açılmazsa `kubectl port-forward -n devops-app service/fastapi-service 8082:8082` komutunu kullan.)*

### Self-Healing (Kendini İyileştirme) Testi
```bash
# Bir API Pod'unu bilerek sil ve saniyeler icinde yenisinin dogdugunu gor
kubectl delete pod -n devops-app <POD_ADI>
kubectl get pods -n devops-app
```

### Temizleme
```bash
kubectl delete -f k8s/
```

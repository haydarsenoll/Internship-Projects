# Bluesense AI – Policy Engine API

Smart Beauty uygulaması için Policy & Regulation Engine. Flask + Swagger + Postman ile çalışır.

## Kurulum

```bash
pip install -r requirements.txt
```

## Çalıştırma

```bash
# AI sorgu özelliği için (isteğe bağlı)
export ANTHROPIC_API_KEY=your_key_here

python app.py
```

## Erişim

| URL | Açıklama |
|-----|----------|
| http://localhost:5000/docs/ | Swagger UI |
| http://localhost:5000/health | Sağlık kontrolü |

## Endpoint'ler

### Policies
| Method | URL | Açıklama |
|--------|-----|----------|
| GET | /api/policies | Tüm politikalar |
| GET | /api/policies/{id} | Politika detayı |

**Policy ID'ler:**
- `privacy_policy`
- `biometric_consent`
- `cookie_policy`
- `dpa`
- `return_refund`

### AI Query
| Method | URL | Açıklama |
|--------|-----|----------|
| POST | /api/policies/query | Politika hakkında soru sor |

### Consent
| Method | URL | Açıklama |
|--------|-----|----------|
| POST | /api/consent | Rıza kaydet |
| GET | /api/consent/{user_id} | Rıza durumu sorgula |
| DELETE | /api/consent/{user_id}/{policy_id} | Rızayı geri çek |

### DPA
| Method | URL | Açıklama |
|--------|-----|----------|
| POST | /api/dpa/generate | Vendor bilgileriyle DPA oluştur |

### Compliance
| Method | URL | Açıklama |
|--------|-----|----------|
| POST | /api/compliance/check | Senaryo uyumluluk kontrolü |

**Senaryolar:**
- `new_user_signup`
- `skin_analysis`
- `vendor_onboarding`
- `eu_user_purchase`
- `data_deletion_request`

## Postman

`Bluesense_Policy_Engine.postman_collection.json` dosyasını Postman'a import edin.
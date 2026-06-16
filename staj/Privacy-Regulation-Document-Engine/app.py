from dotenv import load_dotenv
load_dotenv()
from flask import Flask, request, jsonify
from flasgger import Swagger, swag_from
from flask_cors import CORS
from datetime import datetime
import os
import json
from PoliciesData import POLICIES

app = Flask(__name__)
CORS(app)

# ─── Swagger Config ────────────────────────────────────────────────────────────
swagger_config = {
    "headers": [],
    "specs": [
        {
            "endpoint": "apispec",
            "route": "/apispec.json",
            "rule_filter": lambda rule: True,
            "model_filter": lambda tag: True,
        }
    ],
    "static_url_path": "/flasgger_static",
    "swagger_ui": True,
    "specs_route": "/docs/",
}

swagger_template = {
    "swagger": "2.0",
    "info": {
        "title": "Bluesense AI – Policy Engine API",
        "description": """
## Smart Beauty Policy & Regulation Engine

Bu API, Bluesense AI Inc.'in gizlilik politikaları, çerez politikası, biyometrik veri rızası, 
veri işleme anlaşması ve iade/iade politikasını yönetmek ve sorgulamak için kullanılır.

### Mevcut Politikalar:
- `privacy_policy` – Gizlilik Politikası
- `biometric_consent` – Biyometrik ve Sağlık Verisi Rıza Formu
- `cookie_policy` – Çerez Politikası
- `dpa` – Veri İşleme Anlaşması
- `return_refund` – İade ve Para İadesi Politikası
        """,
        "version": "1.0.0",
        "contact": {"email": "privacy@bluesense.ai"},
    },
    "basePath": "/",
    "schemes": ["http"],
    "tags": [
        {"name": "Policies", "description": "Politika listeleme ve detay"},
        {"name": "Query", "description": "Politika metin arama soru-cevap"},
        {"name": "Consent", "description": "Kullanıcı rıza yönetimi"},
        {"name": "DPA", "description": "Veri İşleme Anlaşması yönetimi"},
        {"name": "Compliance", "description": "Uyumluluk kontrolleri"},
    ],
}

swagger = Swagger(app, config=swagger_config, template=swagger_template)

# ─── In-memory consent store (production'da DB kullanın) ──────────────────────
consent_store = {}


# ══════════════════════════════════════════════════════════════════════════════
# POLICIES ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/api/policies", methods=["GET"])
def list_policies():
    """
    Tüm politikaları listele
    ---
    tags:
      - Policies
    summary: Tüm politikaların listesini döner
    responses:
      200:
        description: Politika listesi başarıyla döndürüldü
        schema:
          type: object
          properties:
            success:
              type: boolean
              example: true
            count:
              type: integer
              example: 5
            policies:
              type: array
              items:
                type: object
                properties:
                  id:
                    type: string
                    example: privacy_policy
                  title:
                    type: string
                    example: Privacy Policy
                  effective_date:
                    type: string
                    example: "2025-06-30"
                  summary:
                    type: string
    """
    policies_summary = []
    for policy_id, policy in POLICIES.items():
        policies_summary.append({
            "id": policy["id"],
            "title": policy["title"],
            "effective_date": policy["effective_date"],
            "version": policy["version"],
            "summary": policy["summary"],
            "contact": policy["contact"]
        })
    return jsonify({
        "success": True,
        "count": len(policies_summary),
        "policies": policies_summary
    })


@app.route("/api/policies/<policy_id>", methods=["GET"])
def get_policy(policy_id):
    """
    Belirli bir politikanın detaylarını döner
    ---
    tags:
      - Policies
    summary: Politika detayı
    parameters:
      - name: policy_id
        in: path
        type: string
        required: true
        description: "Politika ID (privacy_policy | biometric_consent | cookie_policy | dpa | return_refund)"
        enum: [privacy_policy, biometric_consent, cookie_policy, dpa, return_refund]
      - name: full_text
        in: query
        type: boolean
        required: false
        description: Tam politika metnini dahil et (true/false)
        default: false
    responses:
      200:
        description: Politika detayları
      404:
        description: Politika bulunamadı
    """
    policy = POLICIES.get(policy_id)
    if not policy:
        return jsonify({
            "success": False,
            "error": f"Politika bulunamadı: {policy_id}",
            "available_policies": list(POLICIES.keys())
        }), 404

    include_full_text = request.args.get("full_text", "false").lower() == "true"
    result = {k: v for k, v in policy.items() if k != "full_text" or include_full_text}

    return jsonify({"success": True, "policy": result})


# ══════════════════════════════════════════════════════════════════════════════
# QUERY ENDPOINT (Metin Tabanlı Arama)
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/api/policies/query", methods=["POST"])
def query_policy():
    """
    Politika metinlerinde anahtar kelime araması
    ---
    tags:
      - Query
    summary: Politika belgelerinde metin bazlı arama yap
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - question
          properties:
            question:
              type: string
              example: "Biyometrik verilerimi ne kadar süre saklıyorsunuz?"
            policy_id:
              type: string
              description: "Belirli bir politikaya odaklan (isteğe bağlı)"
              example: "biometric_consent"
            language:
              type: string
              description: "Yanıt dili (şu an için bilgi amaçlı)"
              example: "tr"
              default: "tr"
    responses:
      200:
        description: Politika metinlerinden bulunan eşleşmeler
      400:
        description: Geçersiz istek
    """
    data = request.get_json()
    if not data or not data.get("question"):
        return jsonify({"success": False, "error": "question alanı zorunludur"}), 400

    question = data.get("question").lower()
    policy_id = data.get("policy_id")

    # Hangi politikaları dahil edelim
    if policy_id:
        if policy_id not in POLICIES:
            return jsonify({
                "success": False,
                "error": f"Politika bulunamadı: {policy_id}",
                "available_policies": list(POLICIES.keys())
            }), 404
        relevant_policies = {policy_id: POLICIES[policy_id]}
    else:
        relevant_policies = POLICIES

    # Sorudaki anlamlı kelimeleri çıkar (3 harften uzun)
    stop_words = {"için", "nasıl", "nedir", "neden", "kadar", "olan", "beni", "benim", "sizin", "sizi", "bize", "bile"}
    words = [w for w in question.split() if len(w) > 3 and w not in stop_words]

    results = []
    for pid, policy in relevant_policies.items():
        full_text = policy.get("full_text", "")
        key_points = policy.get("key_points", [])
        summary = policy.get("summary", "")

        # full_text satırlarını tara
        matched_lines = []
        for line in full_text.split("\n"):
            line = line.strip()
            if not line:
                continue
            if any(word in line.lower() for word in words):
                matched_lines.append(line)

        # key_points içinde ara
        matched_points = [
            point for point in key_points
            if any(word in point.lower() for word in words)
        ]

        # summary içinde ara
        matched_summary = summary if any(word in summary.lower() for word in words) else None

        if matched_lines or matched_points or matched_summary:
            results.append({
                "policy_id": pid,
                "policy_title": policy["title"],
                "effective_date": policy["effective_date"],
                "matched_sections": matched_lines if matched_lines else [],
                "matched_key_points": matched_points if matched_points else [],
                "matched_summary": matched_summary,
                "contact": policy.get("contact", "")
            })

    # Hiçbir eşleşme yoksa tüm politikaların özetlerini döndür
    if not results:
        return jsonify({
            "question": data.get("question"),
            "answer": "Bu konuda politika belgelerimizde doğrudan bir bilgi bulunamadı. Daha fazla bilgi için privacy@bluesense.ai adresine ulaşabilirsiniz.",
            "source": None
        })

    # En iyi eşleşmeyi al
    best = results[0]
    all_matched = best["matched_sections"] + best["matched_key_points"]
    answer = " ".join(all_matched) if all_matched else best.get("matched_summary", "")

    return jsonify({
        "question": data.get("question"),
        "answer": answer,
        "source": best["policy_title"]
    })


# ══════════════════════════════════════════════════════════════════════════════
# CONSENT ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/api/consent", methods=["POST"])
def record_consent():
    """
    Kullanıcı rızasını kaydet
    ---
    tags:
      - Consent
    summary: Kullanıcının politika onayını kaydet
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - user_id
            - policy_id
            - consented
          properties:
            user_id:
              type: string
              example: "user_12345"
            policy_id:
              type: string
              example: "biometric_consent"
              enum: [privacy_policy, biometric_consent, cookie_policy, dpa, return_refund]
            consented:
              type: boolean
              example: true
            ip_address:
              type: string
              example: "192.168.1.1"
            user_agent:
              type: string
              example: "Mozilla/5.0..."
    responses:
      200:
        description: Rıza başarıyla kaydedildi
      400:
        description: Geçersiz istek
    """
    data = request.get_json()
    required = ["user_id", "policy_id", "consented"]
    for field in required:
        if field not in data:
            return jsonify({"success": False, "error": f"{field} alanı zorunludur"}), 400

    user_id = data["user_id"]
    policy_id = data["policy_id"]

    if policy_id not in POLICIES:
        return jsonify({
            "success": False,
            "error": f"Geçersiz policy_id: {policy_id}",
            "available_policies": list(POLICIES.keys())
        }), 400

    if user_id not in consent_store:
        consent_store[user_id] = {}

    consent_store[user_id][policy_id] = {
        "consented": data["consented"],
        "timestamp": datetime.utcnow().isoformat(),
        "policy_version": POLICIES[policy_id]["version"],
        "ip_address": data.get("ip_address", request.remote_addr),
        "user_agent": data.get("user_agent", request.headers.get("User-Agent", ""))
    }

    return jsonify({
        "success": True,
        "message": f"Rıza kaydedildi: {policy_id} – {'Onaylandı' if data['consented'] else 'Reddedildi'}",
        "consent_id": f"{user_id}_{policy_id}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
        "timestamp": datetime.utcnow().isoformat()
    })


@app.route("/api/consent/<user_id>", methods=["GET"])
def get_consent(user_id):
    """
    Kullanıcının rıza durumunu sorgula
    ---
    tags:
      - Consent
    summary: Kullanıcının tüm rıza kayıtlarını getir
    parameters:
      - name: user_id
        in: path
        type: string
        required: true
        description: Kullanıcı ID
        example: user_12345
    responses:
      200:
        description: Kullanıcı rıza kayıtları
      404:
        description: Kullanıcı bulunamadı
    """
    user_consents = consent_store.get(user_id)
    if not user_consents:
        return jsonify({
            "success": False,
            "error": f"Kullanıcı bulunamadı veya henüz rıza kaydı yok: {user_id}"
        }), 404

    all_policies = list(POLICIES.keys())
    consented_policies = list(user_consents.keys())
    missing_consents = [p for p in all_policies if p not in consented_policies]

    return jsonify({
        "success": True,
        "user_id": user_id,
        "consents": user_consents,
        "summary": {
            "total_policies": len(all_policies),
            "consented": len([v for v in user_consents.values() if v["consented"]]),
            "rejected": len([v for v in user_consents.values() if not v["consented"]]),
            "pending": missing_consents
        }
    })


@app.route("/api/consent/<user_id>/<policy_id>", methods=["DELETE"])
def withdraw_consent(user_id, policy_id):
    """
    Kullanıcı rızasını geri çek
    ---
    tags:
      - Consent
    summary: Belirli bir politika için rızayı geri çek
    parameters:
      - name: user_id
        in: path
        type: string
        required: true
        example: user_12345
      - name: policy_id
        in: path
        type: string
        required: true
        example: biometric_consent
    responses:
      200:
        description: Rıza başarıyla geri çekildi
      404:
        description: Rıza kaydı bulunamadı
    """
    if user_id not in consent_store or policy_id not in consent_store.get(user_id, {}):
        return jsonify({"success": False, "error": "Rıza kaydı bulunamadı"}), 404

    consent_store[user_id][policy_id]["consented"] = False
    consent_store[user_id][policy_id]["withdrawn_at"] = datetime.utcnow().isoformat()

    return jsonify({
        "success": True,
        "message": f"{policy_id} için rıza geri çekildi.",
        "timestamp": datetime.utcnow().isoformat(),
        "note": "Daha fazla bilgi için: privacy@bluesense.ai"
    })


# ══════════════════════════════════════════════════════════════════════════════
# DPA ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/api/dpa/generate", methods=["POST"])
def generate_dpa():
    """
    Vendor bilgileriyle DPA oluştur
    ---
    tags:
      - DPA
    summary: Vendor bilgilerini girerek doldurulmuş DPA döner
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - vendor_name
            - vendor_address
          properties:
            vendor_name:
              type: string
              example: "Tech Solutions Ltd."
            vendor_address:
              type: string
              example: "123 Tech Street, Toronto, ON M5V 2T6, Canada"
            signatory_name:
              type: string
              example: "John Smith"
            signatory_title:
              type: string
              example: "CEO"
            agreement_date:
              type: string
              example: "2025-06-30"
    responses:
      200:
        description: Doldurulmuş DPA
      400:
        description: Geçersiz istek
    """
    data = request.get_json()
    if not data.get("vendor_name") or not data.get("vendor_address"):
        return jsonify({
            "success": False,
            "error": "vendor_name ve vendor_address zorunludur"
        }), 400

    dpa = POLICIES["dpa"].copy()
    dpa["processor"] = {
        "name": data["vendor_name"],
        "address": data["vendor_address"]
    }
    dpa["signatures"] = {
        "controller": {
            "company": "Bluesense AI Inc.",
            "signatory_name": "Buse Demir",
            "title": "CEO",
            "date": data.get("agreement_date", datetime.utcnow().strftime("%Y-%m-%d"))
        },
        "processor": {
            "company": data["vendor_name"],
            "signatory_name": data.get("signatory_name", "[İMZA GEREKLİ]"),
            "title": data.get("signatory_title", "[ÜNVAN GEREKLİ]"),
            "date": data.get("agreement_date", "[TARİH GEREKLİ]")
        }
    }
    dpa["generated_at"] = datetime.utcnow().isoformat()
    dpa["status"] = "draft" if not data.get("signatory_name") else "ready_for_signature"

    return jsonify({"success": True, "dpa": dpa})


# ══════════════════════════════════════════════════════════════════════════════
# COMPLIANCE CHECK
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/api/compliance/check", methods=["POST"])
def compliance_check():
    """
    Uyumluluk kontrolü yap
    ---
    tags:
      - Compliance
    summary: Belirli bir senaryo için hangi politikaların geçerli olduğunu kontrol et
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - scenario
          properties:
            scenario:
              type: string
              enum: [new_user_signup, skin_analysis, vendor_onboarding, eu_user_purchase, data_deletion_request]
              example: "skin_analysis"
            user_region:
              type: string
              example: "EU"
    responses:
      200:
        description: Uyumluluk kontrol sonuçları
    """
    data = request.get_json()
    scenario = data.get("scenario")
    user_region = data.get("user_region", "CA")

    scenarios = {
        "new_user_signup": {
            "required_consents": ["privacy_policy", "cookie_policy"],
            "optional_consents": ["biometric_consent"],
            "actions": [
                "Privacy Policy onayı al",
                "Cookie banner göster",
                "Pazarlama onayı sor (isteğe bağlı)"
            ],
            "regulations": ["PIPEDA", "PIPA"]
        },
        "skin_analysis": {
            "required_consents": ["privacy_policy", "biometric_consent"],
            "optional_consents": [],
            "actions": [
                "Biyometrik rıza formunu göster",
                "Veri işleme amacını açıkla",
                "30 günlük saklama politikasını belirt"
            ],
            "regulations": ["PIPEDA", "PIPA", "GDPR Article 9"]
        },
        "vendor_onboarding": {
            "required_consents": [],
            "optional_consents": [],
            "actions": [
                "DPA imzalat",
                "Alt işlemci listesini al",
                "Güvenlik sertifikalarını doğrula",
                "48 saatlik ihlal bildirimi yükümlülüğünü teyit et"
            ],
            "regulations": ["PIPEDA", "GDPR", "PIPA"]
        },
        "eu_user_purchase": {
            "required_consents": ["privacy_policy", "return_refund"],
            "optional_consents": ["cookie_policy"],
            "actions": [
                "AB cayma hakkını (14 gün) bildir",
                "GDPR kapsamında veri hakları bilgisi ver",
                "İade politikasını göster"
            ],
            "regulations": ["GDPR", "EU Consumer Rights Directive"]
        },
        "data_deletion_request": {
            "required_consents": [],
            "optional_consents": [],
            "actions": [
                "Kimlik doğrulaması yap",
                "Tüm sistemlerde veriyi sil",
                "Biyometrik veriyi 30 gün içinde sil",
                "Silme teyidi gönder",
                "DPA kapsamındaki vendor'lara bildir"
            ],
            "regulations": ["PIPEDA", "PIPA", "GDPR Article 17"]
        }
    }

    if scenario not in scenarios:
        return jsonify({
            "success": False,
            "error": f"Geçersiz senaryo: {scenario}",
            "available_scenarios": list(scenarios.keys())
        }), 400

    result = scenarios[scenario]

    if user_region in ["EU", "EEA"]:
        result["additional_eu_requirements"] = [
            "GDPR tam uyumluluğu gerekli",
            "Veri transferi için SCCs gerekebilir",
            "DPO ataması değerlendirin"
        ]
        if "GDPR" not in result["regulations"]:
            result["regulations"].append("GDPR")

    return jsonify({
        "success": True,
        "scenario": scenario,
        "user_region": user_region,
        "compliance_requirements": result,
        "timestamp": datetime.utcnow().isoformat()
    })


# ══════════════════════════════════════════════════════════════════════════════
# HEALTH CHECK
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/health", methods=["GET"])
def health():
    """
    API sağlık kontrolü
    ---
    tags:
      - Policies
    summary: API çalışıyor mu kontrol et
    responses:
      200:
        description: API çalışıyor
    """
    return jsonify({
        "status": "healthy",
        "service": "Bluesense Policy Engine API",
        "version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat(),
        "policies_loaded": len(POLICIES),
        "query_mode": "text_search"
    })


if __name__ == "__main__":
    print("\n Bluesense Policy Engine API başlatılıyor...")
    print(" Swagger UI: http://localhost:5000/docs/")
    print(" Health Check: http://localhost:5000/health")
    print(" Sorgu modu: Metin tabanlı arama (AI kullanılmıyor)\n")
    app.run(debug=True, host="0.0.0.0", port=5000)
"""
Test distribue Multi-PC (Docker) :
- 3 Microservices sur PC 1 : user_service (:8001), doctor_service (:8002), patient_service (:8003)
- 2 Microservices sur PC 2 : appointment_service (:8004), prescription_service (:8006)
- Passerelle API Gateway Nginx sur PC 1 (:8000)
"""

import json
import sys
import urllib.error
import urllib.request

GATEWAY_URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"


def request(path, method="GET", data=None, token=None):
    url = f"{GATEWAY_URL}{path}"
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = json.dumps(data).encode("utf-8") if data is not None else None
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            raw = resp.read()
            ctype = resp.headers.get("Content-Type", "")
            if "application/pdf" in ctype:
                return resp.status, raw
            text = raw.decode("utf-8")
            return resp.status, json.loads(text) if text else {}
    except urllib.error.HTTPError as e:
        text = e.read().decode("utf-8", errors="ignore")
        try:
            return e.code, json.loads(text)
        except Exception:
            return e.code, text
    except Exception as e:
        return 0, str(e)


def check(label, ok, detail=""):
    tag = "[OK]" if ok else "[ERREUR]"
    print(f"  {tag} {label}" + (f" -> {detail}" if detail else ""))
    return ok


def main():
    print("=" * 68)
    print(f"TEST DISTRIBUE MULTI-PC MEDOC (Gateway: {GATEWAY_URL})")
    print("=" * 68)

    all_ok = True

    print("\n[0] API Gateway Nginx (PC 1 :8000)")
    code, res = request("/health")
    if not check("Gateway /health", code == 200 and isinstance(res, dict), res):
        sys.exit(1)

    print("\n[1/5 - PC 1] user_service (:8001) - Inscription & JWT")
    user_payload = {
        "username": "dr_distrib_test",
        "email": "distrib@medoc.dz",
        "password": "Password123!",
        "confirm_password": "Password123!",
        "role": "doctor",
        "civility": "Dr.",
        "first_name": "Nabil",
        "last_name": "Larbi",
        "phone": "0550112233",
        "wilaya": "16 - Alger",
    }
    code_reg, res_reg = request("/api/v1/auth/register/", "POST", user_payload)
    all_ok &= check("Register", code_reg in (201, 400), f"HTTP {code_reg}")

    code_log, auth = request(
        "/api/v1/auth/login/",
        "POST",
        {"username": "dr_distrib_test", "password": "Password123!"},
    )
    token = auth.get("access") if isinstance(auth, dict) else None
    user_id = auth.get("user", {}).get("id") if isinstance(auth, dict) else None
    if not check("Login JWT", code_log == 200 and bool(token), f"user_id={user_id}"):
        sys.exit(1)

    print("\n[2/5 - PC 1] doctor_service (:8002) - Profil & Annuaire")
    code, res = request(
        "/api/v1/doctors/profile/",
        "PUT",
        {"specialty": "Cardiologie", "cabinet_name": "Cabinet El Biar", "wilaya": "16 - Alger", "city": "El Biar"},
        token=token,
    )
    all_ok &= check("PUT /api/v1/doctors/profile/", code == 200, f"HTTP {code}")
    code, res = request("/api/v1/doctors/")
    all_ok &= check("GET /api/v1/doctors/", code == 200, f"HTTP {code}")

    print("\n[3/5 - PC 1] patient_service (:8003) - Profil Patient & Calcul Auto IMC")
    code, res = request(
        "/api/v1/patients/profile/",
        "PUT",
        {"first_name": "Moundir", "last_name": "Boucheriha", "weight": 65, "height": 182},
        token=token,
    )
    bmi = res.get("bmi") if isinstance(res, dict) else None
    all_ok &= check("PUT /api/v1/patients/profile/", code == 200 and bmi == 19.6, f"HTTP {code}, IMC={bmi}")

    print("\n[4/5 - PC 2] appointment_service (:8004) - Creation & Lecture RDV (avec JWT de PC 1)")
    code, appt = request(
        "/api/v1/appointments/",
        "POST",
        {
            "patient_id": user_id,
            "doctor_id": user_id,
            "patient_name": "Karim Test",
            "doctor_name": "Dr. Nabil Larbi",
            "doctor_specialty": "Cardiologie",
            "date": "2026-12-20",
            "time": "10:30",
            "type": "presentiel",
            "reason": "Test multi-PC Docker",
        },
        token=token,
    )
    all_ok &= check("POST /api/v1/appointments/", code == 201, f"HTTP {code} -> {appt}")
    code, appts = request("/api/v1/appointments/", token=token)
    all_ok &= check("GET /api/v1/appointments/", code == 200 and isinstance(appts, list), f"HTTP {code}, count={len(appts) if isinstance(appts, list) else res}")

    print("\n[5/5 - PC 2] prescription_service (:8006) - Ordonnance + PDF ReportLab (avec JWT de PC 1)")
    code, presc = request(
        "/api/v1/prescriptions/",
        "POST",
        {
            "doctor_id": user_id,
            "doctor_name": "Dr. Nabil Larbi",
            "doctor_specialty": "Cardiologie",
            "patient_id": user_id,
            "patient_name": "Karim Test",
            "patient_age": 32,
            "diagnosis": "Controle tensionnel",
            "items": [
                {"medication": "Paracetamol 1g", "dosage": "1 cp matin et soir", "duration": "5 jours"}
            ],
        },
        token=token,
    )
    pid = presc.get("id") if isinstance(presc, dict) else None
    all_ok &= check("POST /api/v1/prescriptions/", code == 201 and bool(pid), f"HTTP {code}, id={pid}")

    if pid:
        code_pdf, pdf_bytes = request(f"/api/v1/prescriptions/{pid}/pdf/", token=token)
        is_pdf = isinstance(pdf_bytes, bytes) and pdf_bytes.startswith(b"%PDF")
        all_ok &= check(f"GET /api/v1/prescriptions/{pid}/pdf/", code_pdf == 200 and is_pdf, f"HTTP {code_pdf}, size={len(pdf_bytes) if isinstance(pdf_bytes, bytes) else 0} bytes")

    print("\n" + "=" * 68)
    if all_ok:
        print("SUCCES COMPLET : 3 services (PC 1) + 2 services (PC 2) fonctionnent ensemble !")
    else:
        print("CERTAINS TESTS ONT ECHOUE - verifier les services ou l'IP/Pare-feu de PC 2.")
        sys.exit(1)


if __name__ == "__main__":
    main()

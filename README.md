<div align="center">

<img src="./logo.png" alt="MEDOC Logo" width="140" />

# MEDOC — Connected Healthcare Portal & Microservices Platform

**A full-stack digital health ecosystem connecting patients, verified doctors, and KYC administrators — powered by a Django Microservices backend, Nginx API Gateway, Docker, and Firebase.**

[![Live Portal](https://img.shields.io/badge/Live%20Portal-drzone--ad80f.web.app-10b981?style=for-the-badge&logo=firebase&logoColor=white)](https://drzone-ad80f.web.app)
[![Backend](https://img.shields.io/badge/Backend-Django%205%20%2B%20DRF-092e20?style=for-the-badge&logo=django&logoColor=white)](#architecture--microservices)
[![Containers](https://img.shields.io/badge/Docker-Multi--Service%20%26%202--PC-2496ed?style=for-the-badge&logo=docker&logoColor=white)](#quick-start)
[![Firebase](https://img.shields.io/badge/Database-Cloud%20Firestore-ffca28?style=for-the-badge&logo=firebase&logoColor=black)](#firebase--firestore-security)

</div>

---

## 👥 Project Team & Supervision

| Role | Name |
|---|---|
| **Encadreur (Supervisor)** | **Yahiatene Youcef** |
| **Team Leader** | **Boucheriha Moundir (Leader)** |
| **Team Member** | **Bouchama El batoul** |
| **Team Member** | **Bellal Imane** |

---

## 🌐 Platform Spaces & Live Routes

Hosted on **Firebase Hosting** ([`https://drzone-ad80f.web.app`](https://drzone-ad80f.web.app)) with `cleanUrls` and PWA support (`manifest.json`, `sw.js`):

| Space | Entry File | Route | Core Capabilities |
|---|---|---|---|
| **Public Portal** | [`index.html`](index.html) | `/` | Smart search by specialty, location across Algeria, and video teleconsultation mode; light/dark mode; services & booking guide |
| **Patient Space** | [`patient.html`](patient.html) | `/patient` | Verified doctors directory, instant appointment booking modal, appointment tracking, encrypted doctor chat, prescriptions/lab files, and Digital Health & Blood Card |
| **Doctor Space** | [`medecin.html`](medecin.html) / [`doctor.html`](doctor.html) | `/medecin` · `/doctor` | Practitioner login & KYC onboarding (license number, ID card & selfie upload), live clinic status controls, daily agenda, patient inbox, medical records, and printable prescriptions |
| **MEDOC Admin KYC** | [`admin.html`](admin.html) | `/admin` | Role-protected Admin KYC Console with real-time metrics, status filters, and side-by-side ID Card & Selfie verification (`Approve & Validate` / `Reject`) |

---

## 🏗️ Architecture & Microservices

The backend in [`backend/`](backend/) decouples MEDOC into **6 independent Django microservices** backed by **PostgreSQL 16** and **Redis 7**, unified behind a **load-balanced Nginx API Gateway** (`least_conn` + passive failover across **2 replicas per service**, and `ip_hash` for WebSocket chat):

```mermaid
flowchart LR
    Client["Web / PWA Portal<br/>(HTML5 · JS · Firebase SDK)"] --> Gateway["Nginx API Gateway & Load Balancer<br/>:8000 -> :80 (least_conn + failover)"]
    Client -. Auth & Realtime Sync .-> Firebase["Firebase Auth &<br/>Cloud Firestore"]

    Gateway --> S1["user_service x2 (:8001)<br/>medoc_users_db"]
    Gateway --> S2["doctor_service x2 (:8002)<br/>medoc_doctors_db"]
    Gateway --> S3["patient_service x2 (:8003)<br/>medoc_patients_db"]
    Gateway --> S4["appointment_service x2 (:8004)<br/>medoc_appointments_db"]
    Gateway --> S5["chat_service x2 (:8005)<br/>medoc_chats_db"]
    Gateway --> S6["prescription_service x2 (:8006)<br/>medoc_prescriptions_db"]

    S1 & S2 & S3 & S4 & S5 & S6 --> PG[("PostgreSQL 16<br/>:5432")]
    S5 --> Redis[("Redis 7<br/>:6379")]
```

| Service | Host Port | Replicas & LB Strategy | Database | Responsibility |
|---|---|---|---|---|
| **`gateway`** (Nginx) | `8000` | Primary Edge Proxy | — | Single API entry point, `least_conn` load balancing, failover retry, CORS, WebSockets |
| **`user_service`** | `8001` | 2x (`least_conn`) | `medoc_users_db` | Authentication, JWT tokens, account registration, role separation (`patient`, `doctor`, `admin`) |
| **`doctor_service`** | `8002` | 2x (`least_conn`) | `medoc_doctors_db` | Verified practitioner directory, specialties, clinic availability, profiles & fees |
| **`patient_service`** | `8003` | 2x (`least_conn`) | `medoc_patients_db` | Shared patient medical profiles, vitals, blood card, allergies & emergency contacts |
| **`appointment_service`** | `8004` | 2x (`least_conn`) | `medoc_appointments_db` | Appointment scheduling, waiting room & consultation status transitions |
| **`chat_service`** | `8005` | 2x (`ip_hash`) | `medoc_chats_db` | Real-time doctor–patient messaging with Django Channels & Redis |
| **`prescription_service`** | `8006` | 2x (`least_conn`) | `medoc_prescriptions_db` | Digital medical prescriptions, certificates, and document records |

---

## 🚀 Quick Start

### 1. Run Full Microservices Stack (Single Machine)

Requires **Docker Desktop**:

```bash
cd backend
docker compose up --build -d
```

This builds and starts PostgreSQL (`5432`), Redis (`6379`), all 6 Django services (`8001`–`8006`), and the Nginx API Gateway at **`http://localhost:8000`**.

### 2. Distributed Multi-PC Deployment (PC1 + PC2)

The repository supports splitting services across two machines on the same network:

- **PC 1** (`backend/docker-compose.pc1.yml`): runs `postgres`, `user_service` (`:8001`), `doctor_service` (`:8002`), `patient_service` (`:8003`), and the Nginx `gateway` (`:8000`).
- **PC 2** (`backend/docker-compose.pc2.yml`): runs remote services `appointment_service` (`:8004`) and `prescription_service` (`:8006`).
- Verification suite:

```bash
python backend/test_api.py
python backend/test_distributed.py
python backend/test_load_balancer.py
```

### 3. Run Frontend & Test Firestore Security Rules

```bash
# Serve the web portal locally
python -m http.server 8080

# Run Cloud Firestore rules unit tests (requires Firebase CLI & Emulator)
npm install
npm run test:firestore
```

---

## 🔐 Firebase & Firestore Security

- **Authentication & Hosting:** Configured via [`.firebaserc`](.firebaserc) and [`firebase.json`](firebase.json) (`site: drzone-ad80f`).
- **Cloud Firestore Rules:** Defined in [`firestore.rules`](firestore.rules) with automated tests in [`firestore.rules.test.mjs`](firestore.rules.test.mjs).
- **Doctor Verification Flow:** Newly registered practitioner accounts start with `verificationStatus: "pending"` and uploaded KYC documents. Administrators validate or reject applications from `/admin` (authenticated via Firebase custom claim `admin: true` configured using [`set-admin.cjs`](set-admin.cjs)).

---

## 📁 Repository Structure

```text
cabinet-medical-portal/
├── index.html                  # Public landing portal & smart doctor search
├── patient.html / patient-app.js # Patient space (directory, booking, chat, health card)
├── medecin.html / doctor.html  # Doctor workspace (KYC upload, agenda, records, profile)
├── admin.html                  # MEDOC Admin KYC verification console
├── app.js · data.js · styles.css
├── firebase-config.js          # Firebase client initialization
├── firestore.rules             # Cloud Firestore security rules
├── firestore.rules.test.mjs    # Automated Firestore rules tests
├── firebase.json · .firebaserc # Firebase Hosting & Firestore configuration
├── public/                     # Deployed Firebase Hosting static build
├── backend/
│   ├── docker-compose.yml      # Full single-host 6-microservice stack
│   ├── docker-compose.pc1.yml  # Distributed deployment — Node 1 (Core + Gateway)
│   ├── docker-compose.pc2.yml  # Distributed deployment — Node 2 (Appointments + Prescriptions)
│   ├── init-databases.sh       # Multi-DB PostgreSQL initialization
│   ├── gateway/                # Nginx gateway config & distributed template
│   └── services/               # 6 independent Django microservices (8001–8006)
└── docs / reports
    ├── RAPPORT_DJANGO_MICROSERVICES.md
    ├── MEDOC_Rapport_General_Django_Microservices.pdf
    └── MEDOC_Architecture_Microservices_Django_Firebase.pdf
```

---

<div align="center">

**MEDOC Healthcare Portal** · Encadré par **Yahiatene Youcef** · Dirigé par **Boucheriha Moundir (Leader)**

</div>

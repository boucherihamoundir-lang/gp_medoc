# Rapport Technique Complet — Architecture Django & Microservices du Projet MEDOC

**Projet :** MEDOC — Portail Médical & Santé Connectée (Algérie, 58 Wilayas)  
**Architecture :** 6 Microservices Django 5 découplés + API Gateway Nginx + Redis + PostgreSQL / SQLite3 + Cloud Firestore  
**Dépôt :** `gp_medoc` • **Hébergement Cloud :** `https://drzone-ad80f.web.app`

---

## 1. Résumé Exécutif

Le backend du projet **MEDOC** adopte une **architecture orientée microservices** construite autour de **Django 5** et **Django REST Framework (DRF)**. Chaque domaine métier du cabinet médical (authentification, annuaire des médecins, dossiers patients, rendez-vous, messagerie temps réel, ordonnances PDF) est isolé dans un service Django autonome doté de sa propre base de données (*Database-per-Service*).

Un **point d'entrée unique** assuré par **Nginx API Gateway** (`:8000`) centralise le routage HTTP, la gestion CORS et l'upgrade WebSocket, tandis que le service `user_service` (`:8001`) héberge également les **Templates Django** du portail frontend (Vue.js 3 / Tailwind CSS / PWA) connecté en temps réel à Firebase Cloud Firestore.

---

## 2. Diagramme d'Architecture Globale

```mermaid
flowchart TB
    Client["Client Web & PWA (Vue 3 • Tailwind • Firebase SDK)<br/>/index.html • /patient • /medecin • /admin"]
    GW["API Gateway Nginx (:8000 / Docker :80)<br/>CORS • Reverse Proxy • WebSocket Upgrade • Static HTML"]

    subgraph Microservices["6 Microservices Django 5 (Auth JWT Stateless Partagée)"]
        MS1["1. user_service (:8001)<br/>accounts + Templates Django"]
        MS2["2. doctor_service (:8002)<br/>doctors"]
        MS3["3. patient_service (:8003)<br/>patients"]
        MS4["4. appointment_service (:8004)<br/>appointments"]
        MS5["5. chat_service (:8005)<br/>messaging (ASGI Daphne + Channels)"]
        MS6["6. prescription_service (:8006)<br/>documents (ReportLab PDF)"]
    end

    subgraph Data["Couche de Persistance & Broker"]
        PG["PostgreSQL 16 (Docker : 6 bases isolées)<br/>ou SQLite3 local (auto-fallback)"]
        RD["Redis 7 (:6379)<br/>Channel Layer WebSockets"]
        FB["Firebase Cloud Firestore & Auth<br/>Temps réel frontend (drzone-ad80f)"]
    end

    Client -->|HTTP / WS| GW
    Client <-->|onSnapshot / Auth| FB
    GW -->|/api/v1/auth/| MS1
    GW -->|/api/v1/doctors/| MS2
    GW -->|/api/v1/patients/| MS3
    GW -->|/api/v1/appointments/| MS4
    GW -->|/api/v1/chats/ & /ws/| MS5
    GW -->|/api/v1/prescriptions/| MS6

    MS1 -.->|PATCH sync verify| MS2
    MS1 --> PG
    MS2 --> PG
    MS3 --> PG
    MS4 --> PG
    MS5 --> PG
    MS5 <--> RD
    MS6 --> PG
```

---

## 3. Choix Techniques Transversaux Django

### 3.1 Authentification JWT Stateless Partagée Inter-Services
- **`user_service` (`:8001`)** gère l'authentification via `rest_framework_simplejwt` et `CustomTokenObtainPairSerializer` (`backend/services/user_service/accounts/serializers.py`).
- Lors de la connexion (`POST /api/v1/auth/login/`), le jeton JWT émis embarque directement les claims métier : `username`, `email`, `role`, `first_name`, `last_name` et `verification_status`, en plus de l'objet `user` complet dans la réponse JSON (valide `1 jour` pour l'access token, `7 jours` pour le refresh token avec rotation).
- **Les 5 autres microservices (`:8002` à `:8006`)** partagent la même clé de signature (`JWT_SIGNING_KEY = 'medoc-jwt-shared-secret-key-2026'`) et utilisent `JWTStatelessUserAuthentication`. Ils vérifient la signature cryptographique du token sans requête réseau ni accès à la base `medoc_users_db`.

```mermaid
sequenceDiagram
    participant C as Client / Frontend
    participant GW as Nginx Gateway (:8000)
    participant US as user_service (:8001)
    participant DS as doctor_service / autres (:8002..8006)

    C->>GW: POST /api/v1/auth/login/ (username, password)
    GW->>US: Proxy HTTP
    US-->>C: Access JWT (claims: id, role, verification_status) + Refresh JWT
    C->>GW: GET/PUT /api/v1/doctors/profile/ (Authorization: Bearer <JWT>)
    GW->>DS: Proxy HTTP avec header Authorization
    DS->>DS: Vérification locale via JWTStatelessUserAuthentication
    DS-->>C: Réponse JSON (200 OK)
```

### 3.2 Détection Automatique Environnement Docker vs Local (`IS_DOCKER`)
Dans les `settings.py` des 6 services :
- **Mode Docker / PostgreSQL** (`/.dockerenv` présent, `IS_DOCKER=true` ou `USE_POSTGRES=true`) : connexion à `postgres:5432` vers la base dédiée du service. Les 6 bases sont créées automatiquement au premier démarrage par `backend/init-databases.sh` (`medoc_users_db`, `medoc_doctors_db`, `medoc_patients_db`, `medoc_appointments_db`, `medoc_chats_db`, `medoc_prescriptions_db`).
- **Mode Local PC** (développement Windows sans Docker) : bascule automatique sur un fichier `db.sqlite3` propre à chaque microservice.

### 3.3 Templates Django & Cohabitation Vue 3 (`user_service`)
Dans `backend/services/user_service/user_service/settings.py` et `urls.py` :
- `TEMPLATES['DIRS']` pointe vers `templates/` (contenant `index.html`, `patient.html`, `medecin.html`, `doctor.html`, `admin.html`) encapsulés dans `{% verbatim %}...{% endverbatim %}` afin de préserver les expressions `{{ ... }}` de Vue.js 3.
- Les routes `/`, `/patient`, `/medecin`, `/doctor`, `/admin` (avec ou sans `.html`) sont servies via `TemplateView`, et le back-office Django natif est déplacé sur `/django-admin/`.
- Les ressources statiques (`app.js`, `patient-app.js`, `data.js`, `firebase-config.js`, `sw.js`, `styles.css`, `manifest.json`, icônes) sont servies à la racine via `django.views.static.serve` pour rester 100 % compatibles avec le déploiement Firebase Hosting (`public/`).

---

## 4. Spécification Détaillée des 6 Microservices

### 4.1 Microservice 1 — `user_service` (Port `:8001`, app `accounts`)
**Rôle :** Gestion des utilisateurs, inscription/connexion JWT, modération des comptes, service des templates frontend.

#### Modèle ORM (`accounts/models.py`)
| Modèle | Champs clés | Contraintes & Comportement |
|---|---|---|
| `User` *(hérite de `AbstractUser`)* | `role` (`doctor`, `patient`, `admin`), `civility` (`Dr.`, `Pr.`, `M.`, `Mme`), `phone`, `wilaya`, `avatar` (TextField Base64/URL), `verification_status` (`pending`, `verified`, `rejected`), `created_at`, `updated_at` | `AUTH_USER_MODEL = 'accounts.User'`. Indexation sur `role` et `verification_status`. Un médecin inscrit démarre en `pending`, un patient en `verified`. |

#### Endpoints (`accounts/urls.py` & `user_service/urls.py`)
| Méthode | Route | Permission | Description |
|---|---|---|---|
| `GET` | `/` *(+ `/patient`, `/medecin`, `/doctor`, `/admin`)* | Public | Rendu des interfaces HTML via `TemplateView`. |
| `GET` | `/api/v1/auth/` | `AllowAny` | Index JSON des endpoints du microservice (`AuthRootView`). |
| `POST` | `/api/v1/auth/register/` | `AllowAny` | Inscription avec validation `password == confirm_password` (`min_length=6`). |
| `POST` | `/api/v1/auth/login/` | `AllowAny` | Retourne `access`, `refresh` et l'objet `user` enrichi. |
| `POST` | `/api/v1/auth/token/refresh/` | `AllowAny` | Rafraîchissement du token JWT (`ROTATE_REFRESH_TOKENS = True`). |
| `GET` / `PUT` / `PATCH` | `/api/v1/auth/profile/` | `IsAuthenticated` | Lecture / modification du profil de l'utilisateur courant. |
| `GET` | `/api/v1/auth/users/` | `AllowAny` *(filtré)* | Filtre `?role=` et `?verification_status=`. Masque les médecins non vérifiés aux appelants non-admin. |
| `PATCH` | `/api/v1/auth/users/<pk>/verify/` | `Admin` (`is_admin_user`) | Passe le statut à `pending` / `verified` / `rejected` et synchronise `doctor_service` via `USER_SERVICE` -> `DOCTOR_SERVICE_URL`. |
| `GET` | `/api/v1/auth/verify/` | `IsAuthenticated` | Vérifie la validité du JWT et renvoie `user_id`, `username`, `role`, `verification_status`. |

---

### 4.2 Microservice 2 — `doctor_service` (Port `:8002`, app `doctors`)
**Rôle :** Annuaire médical algérien (58 Wilayas), gestion du cabinet, grille tarifaire, horaires hebdomadaires et modération des praticiens.

#### Modèles ORM (`doctors/models.py`)
| Modèle | Champs clés | Relations & Règles |
|---|---|---|
| `DoctorProfile` | `user_id` (unique, indexé), `civility`, `first_name`, `last_name`, `specialty`, `rpps`, `cabinet_name`, `address`, `wilaya`, `city`, `phone_office`, `phone_emergency`, `email`, `avatar`, `bio`, `teleconsultation_enabled`, `access_pmr`, `convention_sector`, `slot_duration` (20 min par défaut), `rating`, `review_count`, `verification_status`, `verified_at` | Propriété calculée `full_name`. Seuls les profils `verified` sont exposés aux patients. |
| `Tarif` | `doctor` (FK `DoctorProfile`), `title`, `price` (Decimal), `reimbursement` | Relation `related_name='tarifs'`, suppression en cascade. |
| `WeeklySchedule` | `doctor` (FK `DoctorProfile`), `day`, `start_time`, `end_time`, `is_active` | Relation `related_name='schedules'`, horaires d'ouverture du cabinet. |

#### Endpoints (`doctors/urls.py`)
| Méthode | Route | Permission | Description |
|---|---|---|---|
| `GET` | `/api/v1/doctors/` | `AllowAny` | Annuaire des médecins `verified` triés par `-rating`. Filtres : `?specialty=`, `?wilaya=`, `?teleconsultation=true`, `?q=`. |
| `GET` | `/api/v1/doctors/<pk>/` | `AllowAny` | Fiche détaillée d'un médecin vérifié avec `tarifs` et `schedules` imbriqués. |
| `GET` / `PUT` | `/api/v1/doctors/profile/` | `IsAuthenticated` | Consultation (avec `get_or_create` initialisant le nom depuis le payload JWT) et mise à jour partielle du profil praticien. |
| `GET` | `/api/v1/doctors/admin/` | `Admin` (`is_admin_request`) | Liste complète de tous les médecins (filtrable par `?status=`). |
| `PATCH` | `/api/v1/doctors/<pk>/verify/` & `/by-user/<user_id>/verify/` | `Admin` (`is_admin_request`) | Approbation ou rejet avec mise à jour de `verified_at` et synchronisation optionnelle vers `USER_SERVICE_URL`. |

---

### 4.3 Microservice 3 — `patient_service` (Port `:8003`, app `patients`)
**Rôle :** Dossier Médical Partagé (DMP), constantes biométriques, calcul automatique de l'IMC, contacts d'urgence et coffre-fort de documents médicaux.

#### Modèles ORM (`patients/models.py`)
| Modèle | Champs clés | Règles métier |
|---|---|---|
| `PatientProfile` | `user_id` (unique), identité (`civility`, `first_name`, `last_name`, `gender`, `birth_date`, `blood_group`, `identity_card_number`, `wilaya`, `city`, `phone`, `email`), biométrie (`weight`, `height`, `bmi`, `blood_pressure`, `heart_rate`, `blood_sugar`), urgence (`emergency_name`, `emergency_relation`, `emergency_phone`), JSON (`allergies`, `chronic_conditions`, `current_treatments`) | Surcharge de `save()` : calcule et arrondit automatiquement `bmi = round(weight / ((height/100) ** 2), 1)` si poids et taille sont valides. |
| `MedicalDocument` | `patient` (FK `PatientProfile`), `title`, `doc_type` (`analyse`, `imagerie`, `ordonnance`, `compte_rendu`, `autre`), `doctor_name`, `file_data` (Base64/URL), `file_size`, `created_at` | Relation `related_name='documents'`, classement antéchronologique. |

#### Endpoints (`patients/urls.py`)
| Méthode | Route | Permission | Description |
|---|---|---|---|
| `GET` / `PUT` | `/api/v1/patients/profile/` | `IsAuthenticated` | Consultation (`get_or_create`) et mise à jour de son dossier médical par le patient. |
| `GET` | `/api/v1/patients/` & `/api/v1/patients/list/` | `IsAuthenticated` | Liste des profils patients triés par `-created_at`. |
| `GET` | `/api/v1/patients/user/<user_id>/` | `IsAuthenticated` | Consultation du dossier médical d'un patient par son `user_id`. |
| `GET` / `POST` | `/api/v1/patients/documents/` | `IsAuthenticated` | Liste et dépôt des documents médicaux du patient connecté. |

---

### 4.4 Microservice 4 — `appointment_service` (Port `:8004`, app `appointments`)
**Rôle :** Agenda médical, réservation de créneaux (présentiel, téléconsultation, urgence, domicile) et suivi en salle d'attente.

#### Modèle ORM (`appointments/models.py`)
| Modèle | Champs clés | Contraintes & États |
|---|---|---|
| `Appointment` | `patient_id`, `doctor_id`, `patient_name`, `patient_phone`, `doctor_name`, `doctor_specialty`, `date`, `time`, `duration` (défaut 20), `type` (`presentiel`, `teleconsultation`, `urgence`, `domicile`), `reason`, `status` (`confirmed`, `waiting`, `in_progress`, `completed`, `cancelled`), `notes`, `amount` (défaut 2500.00 DZD) | Ordonnancement natif `['date', 'time']`. Indexation sur `patient_id`, `doctor_id`, `date` et `status`. |

#### Endpoints (`appointments/urls.py`)
| Méthode | Route | Permission | Description |
|---|---|---|---|
| `GET` | `/api/v1/appointments/` | `IsAuthenticated` | Retourne uniquement les RDV où `doctor_id == user.id` ou `patient_id == user.id`. Filtres : `?date=`, `?status=`, `?doctor_id=`, `?patient_id=`. |
| `POST` | `/api/v1/appointments/` | `IsAuthenticated` | Création d'un rendez-vous médical. |
| `GET` / `PUT` / `PATCH` / `DELETE` | `/api/v1/appointments/<pk>/` | `IsAuthenticated` | Consultation, modification ou annulation/suppression d'un rendez-vous. |
| `PATCH` | `/api/v1/appointments/<pk>/status/` | `IsAuthenticated` | Transition rapide de statut avec validation contre `Appointment.STATUS_CHOICES`. |

---

### 4.5 Microservice 5 — `chat_service` (Port `:8005`, app `messaging`)
**Rôle :** Messagerie instantanée asynchrone (ASGI) patient-praticien via WebSockets et historique REST persistant.

#### Architecture ASGI & Temps Réel (`asgi.py`, `routing.py`, `consumers.py`)
- Propulsé par **Daphne** + **Django Channels** + **Channel Layer Redis (`redis:6379`)**.
- `ProtocolTypeRouter` sépare le trafic `http` classique et `websocket` (`ws/chat/<room_name>/`).
- `MedicalChatConsumer` gère `connect`, `disconnect`, `receive` et `chat_message` : chaque message reçu est persisté de façon asynchrone via `@database_sync_to_async` puis diffusé à tout le groupe `medical_<room_name>`.

#### Modèles & Endpoints (`messaging/models.py`, `urls.py`)
| Modèle | Champs clés | Rôle |
|---|---|---|
| `ChatRoom` | `room_name` (unique), `patient_id`, `doctor_id`, `patient_name`, `doctor_name`, `last_message`, `last_time`, `unread_for_doctor`, `unread_for_patient` | Canal de conversation ordonné par `-updated_at`. |
| `ChatMessage` | `room` (FK), `sender_id`, `receiver_id`, `sender_role`, `sender_name`, `text`, `attachment` (JSON), `is_read`, `created_at` | Message horodaté avec pièce jointe optionnelle (`{title, size, icon, url, type}`). |

| Protocole | Route | Permission | Description |
|---|---|---|---|
| `GET` / `POST` | `/api/v1/chats/` | `IsAuthenticated` | Liste des salons de l'utilisateur connecté (`prefetch_related('messages')`) ou création. |
| `GET` / `POST` | `/api/v1/chats/<room_name>/messages/` | `IsAuthenticated` | Historique chronologique des messages d'un salon ou envoi via REST (met à jour `last_message`). |
| `WS` | `/ws/chat/<room_name>/` | Session / ASGI | Flux WebSocket temps réel bidirectionnel. |

---

### 4.6 Microservice 6 — `prescription_service` (Port `:8006`, app `documents`)
**Rôle :** Émission d'ordonnances médicales, certificats médicaux officiels et génération de documents PDF A4 côté serveur.

#### Modèles ORM (`documents/models.py`)
| Modèle | Champs clés | Relations |
|---|---|---|
| `Prescription` | `doctor_id`, `doctor_name`, `doctor_specialty`, `cabinet_name`, `patient_id`, `patient_name`, `patient_age`, `diagnosis`, `notes`, `created_at` | En-tête d'ordonnance trié par `-created_at`. |
| `PrescriptionItem` | `prescription` (FK, `related_name='items'`), `medication`, `dosage`, `duration`, `notes` | Ligne médicamenteuse créée en imbriqué via `PrescriptionSerializer.create()`. |
| `MedicalCertificate` | `doctor_id`, `doctor_name`, `patient_id`, `patient_name`, `cert_type` (`aptitude`, `arret_travail`, `bonne_sante`), `description`, `duration_days`, `created_at` | Certificat médical officiel. |

#### Moteur PDF (`documents/pdf_generator.py`) & Endpoints (`documents/urls.py`)
- Utilise **ReportLab Platypus** (`SimpleDocTemplate` format `A4`) pour générer un PDF structuré en mémoire (`io.BytesIO`, sans écriture disque) comprenant : en-tête du praticien et du cabinet, identité du patient et âge, date, section `℞ ORDONNANCE MÉDICALE`, liste numérotée des médicaments/posologies/durées/recommandations et bloc signature/cachet.
- **Endpoints :**
  - `GET / POST /api/v1/prescriptions/` (`IsAuthenticated`) : Liste filtrée sur `doctor_id` ou `patient_id` / création avec `items` imbriqués.
  - `GET /api/v1/prescriptions/<pk>/` (`IsAuthenticated`) : Détail JSON d'une ordonnance.
  - `GET /api/v1/prescriptions/<pk>/pdf/` (`IsAuthenticated`) : Téléchargement direct (`Content-Type: application/pdf`, `Content-Disposition: attachment`).
  - `GET / POST /api/v1/prescriptions/certificates/` (`IsAuthenticated`) : Liste et création de certificats médicaux.

---

## 5. API Gateway Nginx & Orchestration Docker Compose

### 5.1 Routage Nginx (`backend/gateway/nginx.conf`)
- Écoute sur le port `80` (exposé sur `:8000` par Docker Compose), `client_max_body_size 50M`.
- Injecte les en-têtes CORS universels (`Access-Control-Allow-Origin: *`, `GET, POST, PUT, PATCH, DELETE, OPTIONS`).
- Expose `GET /health` retournant `{"status":"healthy","service":"MEDOC API Gateway"}`.
- Sert les pages HTML statiques montées depuis `../public` sur `/`, `/medecin`, `/doctor`, `/patient`, `/admin`.
- Proxifie chaque route `/api/v1/...` et `/ws/` vers le microservice amont correspondant.

### 5.2 Stack Docker (`backend/docker-compose.yml`)
Compose orchestre **9 conteneurs** sur le réseau bridge `medoc_network` :
1. `postgres` (`postgres:16-alpine`, volume `postgres_data`, script `init-databases.sh`)
2. `redis` (`redis:7-alpine`)
3. `user_service` (`:8001`)
4. `doctor_service` (`:8002`)
5. `patient_service` (`:8003`)
6. `appointment_service` (`:8004`)
7. `chat_service` (`:8005`, dépendant de `postgres` et `redis`)
8. `prescription_service` (`:8006`)
9. `gateway` (`:8000 -> :80`, dépendant des 6 services)

---

## 6. Vérification Automatisée & Lancement

Le script [backend/test_api.py](file:///c:/Users/MoundirBch/.gemini/antigravity/scratch/cabinet-medical-portal/backend/test_api.py) valide le flux complet à travers la Gateway (`http://localhost:8000`) :
1. Contrôle de santé Nginx (`/health`).
2. Inscription et connexion JWT (`user_service`).
3. Mise à jour profil praticien (`doctor_service`).
4. Gestion du dossier patient (`patient_service`).
5. Création et suivi de rendez-vous (`appointment_service`).
6. Création de salon et échange de messages (`chat_service`).
7. Émission d'ordonnance et téléchargement PDF (`prescription_service`).

### Commandes principales
```powershell
# Démarrer toute la stack avec Docker
cd backend ; docker compose up --build -d

# OU lancer un microservice en local (SQLite auto-fallback)
backend\services\user_service\venv\Scripts\python.exe backend\services\user_service\manage.py runserver 8001

# Exécuter les tests bout-en-bout
python backend/test_api.py
```

---

> **Version PDF imprimable :** Un rapport PDF mis en page (11 pages A4) est également disponible dans le projet : [MEDOC_Rapport_General_Django_Microservices.pdf](file:///c:/Users/MoundirBch/.gemini/antigravity/scratch/cabinet-medical-portal/MEDOC_Rapport_General_Django_Microservices.pdf) (généré par [generate_rapport_general_pdf.py](file:///c:/Users/MoundirBch/.gemini/antigravity/scratch/cabinet-medical-portal/generate_rapport_general_pdf.py)).

"""
Générateur du Rapport Général Technique Officiel (PDF) :
Architecture Django, Templates Frontend & Détail des 6 Microservices — Projet MEDOC
"""

import os
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
    KeepTogether,
    HRFlowable,
)
from reportlab.pdfgen import canvas

PDF_FILENAME = "MEDOC_Rapport_General_Django_Microservices.pdf"

PRIMARY = colors.HexColor("#0284c7")
PRIMARY_DARK = colors.HexColor("#0f172a")
ACCENT_EMERALD = colors.HexColor("#059669")
SLATE_700 = colors.HexColor("#334155")
SLATE_500 = colors.HexColor("#64748b")
SLATE_200 = colors.HexColor("#e2e8f0")
SLATE_100 = colors.HexColor("#f1f5f9")
SLATE_50 = colors.HexColor("#f8fafc")


class ReportCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_header_footer(num_pages)
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)

    def draw_header_footer(self, page_count):
        self.saveState()
        # Sur la page de garde (page 1), uniquement pied de page discret
        if self._pageNumber > 1:
            self.setFont("Helvetica-Bold", 8.5)
            self.setFillColor(PRIMARY)
            self.drawString(45, 812, "MEDOC PORTAL • RAPPORT GÉNÉRAL TECHNIQUE")
            self.setFont("Helvetica", 8.5)
            self.setFillColor(SLATE_500)
            self.drawRightString(550, 812, "Architecture Django & Détail des 6 Microservices")
            self.setStrokeColor(SLATE_200)
            self.setLineWidth(0.6)
            self.line(45, 804, 550, 804)

        self.setStrokeColor(SLATE_200)
        self.setLineWidth(0.6)
        self.line(45, 42, 550, 42)
        self.setFont("Helvetica", 8.5)
        self.setFillColor(SLATE_500)
        self.drawString(45, 29, "Projet MEDOC — Portail Médical & Santé Connectée (Algérie) • Architecture Django 5 & DRF")
        self.drawRightString(550, 29, f"Page {self._pageNumber} / {page_count}")
        self.restoreState()


def make_styles():
    base = getSampleStyleSheet()
    return {
        "badge": ParagraphStyle(
            "Badge",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9.5,
            leading=13,
            textColor=ACCENT_EMERALD,
        ),
        "cover_title": ParagraphStyle(
            "CoverTitle",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=26,
            leading=32,
            textColor=PRIMARY_DARK,
        ),
        "cover_sub": ParagraphStyle(
            "CoverSub",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=13,
            leading=18,
            textColor=PRIMARY,
        ),
        "h1": ParagraphStyle(
            "H1",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=15,
            leading=20,
            textColor=PRIMARY_DARK,
            spaceBefore=12,
            spaceAfter=6,
        ),
        "h2": ParagraphStyle(
            "H2",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=11.5,
            leading=15,
            textColor=PRIMARY,
            spaceBefore=9,
            spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "Body",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.5,
            leading=14,
            textColor=SLATE_700,
            spaceAfter=4,
        ),
        "bullet": ParagraphStyle(
            "Bullet",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.3,
            leading=13.5,
            leftIndent=14,
            textColor=SLATE_700,
            spaceAfter=3,
        ),
        "th": ParagraphStyle(
            "TH",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.8,
            leading=12,
            textColor=colors.white,
        ),
        "td": ParagraphStyle(
            "TD",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=12,
            textColor=SLATE_700,
        ),
        "code": ParagraphStyle(
            "Code",
            parent=base["Normal"],
            fontName="Courier",
            fontSize=8.2,
            leading=11.2,
            textColor=PRIMARY_DARK,
        ),
    }


def styled_table(rows, col_widths, header_bg=PRIMARY):
    t = Table(rows, colWidths=col_widths, repeatRows=1)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), header_bg),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#cbd5e1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SLATE_50]),
            ]
        )
    )
    return t


def code_box(text, st):
    formatted = (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\n", "<br/>")
        .replace(" ", "&nbsp;")
    )
    t = Table([[Paragraph(formatted, st["code"])]], colWidths=[505])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), SLATE_100),
                ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#cbd5e1")),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
            ]
        )
    )
    return t


def section_banner(num, title, subtitle, st):
    banner_data = [
        [
            Paragraph(f"<font color='#38bdf8'><b>SECTION {num}</b></font><br/><b><font size='13' color='white'>{title}</font></b><br/><font size='8.5' color='#cbd5e1'>{subtitle}</font>", st["body"])
        ]
    ]
    t = Table(banner_data, colWidths=[505])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PRIMARY_DARK),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
            ]
        )
    )
    return t


def build_service_block(st, number, name, port, app_name, db_name, owner_desc, models_rows, endpoints_rows, highlights):
    elems = []
    elems.append(
        KeepTogether(
            [
                Paragraph(f"3.{number} — {name} (Port :{port})", st["h1"]),
                Paragraph(
                    f"<b>Application Django :</b> <code>{app_name}</code> &nbsp;|&nbsp; "
                    f"<b>Base PostgreSQL :</b> <code>{db_name}</code> (Fallback auto : <code>db.sqlite3</code>) &nbsp;|&nbsp; "
                    f"<b>Rôle :</b> {owner_desc}",
                    st["body"],
                ),
            ]
        )
    )

    elems.append(Paragraph("Modèles de données (ORM Django) :", st["h2"]))
    m_table_rows = [
        [
            Paragraph("Modèle", st["th"]),
            Paragraph("Champs principaux", st["th"]),
            Paragraph("Particularités & Règles métier", st["th"]),
        ]
    ]
    for m_name, m_fields, m_rules in models_rows:
        m_table_rows.append(
            [
                Paragraph(f"<b>{m_name}</b>", st["td"]),
                Paragraph(m_fields, st["td"]),
                Paragraph(m_rules, st["td"]),
            ]
        )
    elems.append(styled_table(m_table_rows, [105, 205, 195], header_bg=colors.HexColor("#0369a1")))
    elems.append(Spacer(1, 6))

    elems.append(Paragraph("Points d'entrée API (REST / WebSocket) :", st["h2"]))
    e_table_rows = [
        [
            Paragraph("Méthode", st["th"]),
            Paragraph("Endpoint complet", st["th"]),
            Paragraph("Accès", st["th"]),
            Paragraph("Description fonctionnelle", st["th"]),
        ]
    ]
    for meth, ep, perm, desc in endpoints_rows:
        ep_escaped = ep.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        desc_escaped = desc.replace("->", "→")
        e_table_rows.append(
            [
                Paragraph(f"<b>{meth}</b>", st["td"]),
                Paragraph(f"<code>{ep_escaped}</code>", st["td"]),
                Paragraph(perm, st["td"]),
                Paragraph(desc_escaped, st["td"]),
            ]
        )
    elems.append(styled_table(e_table_rows, [62, 168, 65, 210], header_bg=PRIMARY))
    elems.append(Spacer(1, 5))

    elems.append(Paragraph("Logique métier clé implémentée :", st["h2"]))
    for h in highlights:
        elems.append(Paragraph(f"• {h}", st["bullet"]))
    elems.append(Spacer(1, 10))
    return elems


def generate_pdf(filepath):
    doc = SimpleDocTemplate(
        filepath,
        pagesize=A4,
        leftMargin=45,
        rightMargin=45,
        topMargin=54,
        bottomMargin=52,
    )
    st = make_styles()
    story = []

    # ==================== PAGE 1 : PAGE DE GARDE & SYNTHÈSE ====================
    story.append(Spacer(1, 18))
    story.append(Paragraph("PORTAIL NATIONAL DE SANTÉ CONNECTÉE • ALGÉRIE (58 WILAYAS)", st["badge"]))
    story.append(Spacer(1, 8))
    story.append(
        Paragraph(
            "RAPPORT GÉNÉRAL TECHNIQUE<br/>Architecture Django & Microservices en Détail",
            st["cover_title"],
        )
    )
    story.append(Spacer(1, 8))
    story.append(
        Paragraph(
            "Spécification complète du Backend Django 5, Django REST Framework, Templates Frontend, "
            "Authentification JWT inter-services, WebSockets (Channels), Génération PDF & Architecture Hybride Firebase.",
            st["cover_sub"],
        )
    )
    story.append(Spacer(1, 12))
    story.append(HRFlowable(width="100%", thickness=2, color=PRIMARY, spaceAfter=14))

    meta_rows = [
        [Paragraph("<b>Paramètre du Projet</b>", st["th"]), Paragraph("<b>Détail Technique</b>", st["th"])],
        [Paragraph("<b>Nom de la plateforme</b>", st["td"]), Paragraph("MEDOC — Cabinet Médical & Portail Patient National", st["td"])],
        [Paragraph("<b>Framework Backend</b>", st["td"]), Paragraph("Django 5.0+ • Django REST Framework (DRF) • SimpleJWT • Django Channels / Daphne", st["td"])],
        [Paragraph("<b>Architecture</b>", st["td"]), Paragraph("6 Microservices indépendants + API Gateway Nginx (:8000) + Templates Django & PWA", st["td"])],
        [Paragraph("<b>Bases de données</b>", st["td"]), Paragraph("Hybride : PostgreSQL 16 (Docker, 6 bases isolées) / SQLite3 (auto-fallback local) + Cloud Firestore", st["td"])],
        [Paragraph("<b>Dépôt Git & Hosting</b>", st["td"]), Paragraph("GitHub (gp_medoc) • Hébergement Cloud Live : https://drzone-ad80f.web.app", st["td"])],
        [Paragraph("<b>Date d'édition</b>", st["td"]), Paragraph(datetime.now().strftime("%d/%m/%Y"), st["td"])],
    ]
    story.append(styled_table(meta_rows, [155, 350], header_bg=PRIMARY_DARK))
    story.append(Spacer(1, 16))

    story.append(Paragraph("Sommaire Exécutif du Rapport", st["h1"]))
    toc_items = [
        "<b>Section 1 — Vue d'ensemble & Architecture Globale :</b> Vision hybride Django + Firebase, passerelle API Gateway Nginx et répartition modulaire.",
        "<b>Section 2 — Mécanismes Transversaux Django :</b> Authentification JWT Stateless partagée, bascule intelligente PostgreSQL/SQLite et intégration des Templates Django.",
        "<b>Section 3 — Détail Complet des 6 Microservices :</b> Analyse approfondie de chaque service (ports 8001 à 8006), modèles ORM, routes REST/WebSocket et règles métier.",
        "<b>Section 4 — Sécurité, Approbation Praticiens & Flux Métier :</b> Workflow de validation administrateur, synchronisation inter-services et protection des données.",
        "<b>Section 5 — Infrastructure, Déploiement & Organisation d'Équipe :</b> Orchestration Docker Compose, exécution locale sans Docker, tests automatisés et Firebase Hosting.",
    ]
    for item in toc_items:
        story.append(Paragraph(f"• {item}", st["bullet"]))

    story.append(Spacer(1, 14))
    summary_box = [
        [
            Paragraph(
                "<b>Objectif central de l'architecture MEDOC :</b> Combiner la puissance métier et la rigueur "
                "sécuritaire de <b>Django en microservices découplés</b> (gestion des rôles, validation des médecins, "
                "calculs biométriques automatiques, agenda médical, messagerie ASGI et génération d'ordonnances PDF "
                "officielles) avec la réactivité temps réel et la haute disponibilité de <b>Firebase Cloud Firestore</b> "
                "et des <b>Templates Django / PWA</b> sans aucune perte de données.",
                st["body"],
            )
        ]
    ]
    t_sum = Table(summary_box, colWidths=[505])
    t_sum.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f0f9ff")),
                ("BOX", (0, 0), (-1, -1), 1, PRIMARY),
                ("TOPPADDING", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
                ("LEFTPADDING", (0, 0), (-1, -1), 11),
                ("RIGHTPADDING", (0, 0), (-1, -1), 11),
            ]
        )
    )
    story.append(t_sum)
    story.append(PageBreak())

    # ==================== SECTION 1 : ARCHITECTURE GLOBALE ====================
    story.append(
        section_banner(
            "1",
            "Vue d'Ensemble & Architecture Globale",
            "Découpage fonctionnel, passerelle API Gateway et cartographie des 6 services",
            st,
        )
    )
    story.append(Spacer(1, 8))
    story.append(
        Paragraph(
            "La plateforme MEDOC repose sur une architecture orientée microservices où chaque domaine fonctionnel "
            "du cabinet médical possède son propre projet Django indépendant, son propre schéma de données isolé "
            "(pattern <i>Database-per-Service</i>) et son propre port d'exécution.",
            st["body"],
        )
    )

    arch_rows = [
        [
            Paragraph("#", st["th"]),
            Paragraph("Service", st["th"]),
            Paragraph("Port", st["th"]),
            Paragraph("Préfixe Passerelle", st["th"]),
            Paragraph("Stack Technique", st["th"]),
            Paragraph("Responsabilité Principale", st["th"]),
        ],
        [
            Paragraph("GW", st["td"]),
            Paragraph("<b>API Gateway</b>", st["td"]),
            Paragraph(":8000", st["td"]),
            Paragraph("<code>/</code> &amp; <code>/api/v1/*</code>", st["td"]),
            Paragraph("Nginx Alpine", st["td"]),
            Paragraph("Point d'entrée unique, Reverse Proxy HTTP + WebSocket, CORS", st["td"]),
        ],
        [
            Paragraph("MS1", st["td"]),
            Paragraph("<b>user_service</b>", st["td"]),
            Paragraph(":8001", st["td"]),
            Paragraph("<code>/api/v1/auth/</code>", st["td"]),
            Paragraph("Django 5 + SimpleJWT + Templates", st["td"]),
            Paragraph("Comptes, JWT, vérification Admin, rendu Templates HTML", st["td"]),
        ],
        [
            Paragraph("MS2", st["td"]),
            Paragraph("<b>doctor_service</b>", st["td"]),
            Paragraph(":8002", st["td"]),
            Paragraph("<code>/api/v1/doctors/</code>", st["td"]),
            Paragraph("Django 5 + DRF", st["td"]),
            Paragraph("Annuaire 58 Wilayas, spécialités, tarifs, horaires, approbation", st["td"]),
        ],
        [
            Paragraph("MS3", st["td"]),
            Paragraph("<b>patient_service</b>", st["td"]),
            Paragraph(":8003", st["td"]),
            Paragraph("<code>/api/v1/patients/</code>", st["td"]),
            Paragraph("Django 5 + DRF", st["td"]),
            Paragraph("Dossier médical partagé, constantes, calcul auto IMC, bilans", st["td"]),
        ],
        [
            Paragraph("MS4", st["td"]),
            Paragraph("<b>appointment_service</b>", st["td"]),
            Paragraph(":8004", st["td"]),
            Paragraph("<code>/api/v1/appointments/</code>", st["td"]),
            Paragraph("Django 5 + DRF", st["td"]),
            Paragraph("Prise de RDV (cabinet, visio, domicile, urgence), salle d'attente", st["td"]),
        ],
        [
            Paragraph("MS5", st["td"]),
            Paragraph("<b>chat_service</b>", st["td"]),
            Paragraph(":8005", st["td"]),
            Paragraph("<code>/api/v1/chats/</code> &amp; <code>/ws/</code>", st["td"]),
            Paragraph("Django + Channels + Daphne + Redis", st["td"]),
            Paragraph("Messagerie médicale temps réel Patient-Médecin &amp; pièces jointes", st["td"]),
        ],
        [
            Paragraph("MS6", st["td"]),
            Paragraph("<b>prescription_service</b>", st["td"]),
            Paragraph(":8006", st["td"]),
            Paragraph("<code>/api/v1/prescriptions/</code>", st["td"]),
            Paragraph("Django 5 + DRF + ReportLab", st["td"]),
            Paragraph("Ordonnances numériques, génération PDF A4 certifiée &amp; certificats", st["td"]),
        ],
    ]
    story.append(styled_table(arch_rows, [32, 106, 36, 98, 98, 135]))
    story.append(Spacer(1, 12))

    # ==================== SECTION 2 : MÉCANISMES TRANSVERSAUX ====================
    story.append(
        section_banner(
            "2",
            "Ingénierie Transversale Django (Auth, DB & Templates)",
            "Solutions techniques communes aux 6 microservices et rendu Frontend sans perte",
            st,
        )
    )
    story.append(Spacer(1, 8))

    story.append(Paragraph("2.1 Authentification JWT Stateless Partagée entre Microservices", st["h2"]))
    story.append(
        Paragraph(
            "Pour éviter que les microservices 2 à 6 n'aient besoin d'interroger la base de données de "
            "<code>user_service</code> à chaque requête HTTP, le système utilise une clé secrète de signature "
            "commune (<code>JWT_SIGNING_KEY = 'medoc-jwt-shared-secret-key-2026'</code>) combinée à la classe "
            "<code>JWTStatelessUserAuthentication</code> de <i>SimpleJWT</i> :",
            st["body"],
        )
    )
    story.append(
        Paragraph(
            "• <b>user_service (:8001)</b> authentifie l'utilisateur et émet un token JWT contenant les claims métier "
            "(<code>user_id</code>, <code>username</code>, <code>role</code>, <code>full_name</code>, <code>verification_status</code>).",
            st["bullet"],
        )
    )
    story.append(
        Paragraph(
            "• <b>Les services :8002 à :8006</b> valident cryptographiquement la signature du Bearer Token en mémoire "
            "(sans requête SQL externe) et reconstruisent instantanément <code>request.user.id</code> et son rôle.",
            st["bullet"],
        )
    )

    story.append(Paragraph("2.2 Détection Automatique Docker (PostgreSQL) vs Local (SQLite3)", st["h2"]))
    story.append(
        Paragraph(
            "Chaque fichier <code>settings.py</code> des 6 services embarque une détection d'environnement intelligente "
            "(<code>IS_DOCKER = os.path.exists('/.dockerenv')</code>). En production/Docker, les services se connectent au "
            "serveur PostgreSQL 16 (6 bases dédiées créées par <code>init-databases.sh</code>). Sur les PC Windows de "
            "l'équipe sans Docker, Django bascule automatiquement sur un fichier <code>db.sqlite3</code> local prêt à l'emploi.",
            st["body"],
        )
    )

    story.append(Paragraph("2.3 Intégration du Frontend dans les Templates Django & Compatibilité Firebase", st["h2"]))
    story.append(
        Paragraph(
            "L'intégralité du portail Web/PWA (<code>index.html</code>, <code>patient.html</code>, <code>medecin.html</code>, "
            "<code>doctor.html</code>, <code>admin.html</code>) est intégrée dans <code>backend/services/user_service/templates/</code> "
            "et ses assets (<code>app.js</code>, <code>patient-app.js</code>, <code>firebase-config.js</code>, <code>styles.css</code>, "
            "<code>sw.js</code>) dans <code>static/</code> :",
            st["body"],
        )
    )
    story.append(
        Paragraph(
            "• <b>Préservation Vue.js 3 :</b> Les templates sont encapsulés avec la balise Django <code>{% verbatim %}</code> "
            "afin que le moteur de templates Django n'altère aucune interpolation <code>{{ variable }}</code> de Vue 3.",
            st["bullet"],
        )
    )
    story.append(
        Paragraph(
            "• <b>Zéro perte de données :</b> Servies par Django (<code>TemplateView</code> sur <code>:8001</code>) ou par "
            "Firebase Hosting (<code>drzone-ad80f.web.app</code>), les pages chargent le même <code>firebase-config.js</code> "
            "et conservent 100 % des données Cloud Firestore en temps réel.",
            st["bullet"],
        )
    )

    story.append(PageBreak())

    # ==================== SECTION 3 : DÉTAIL DES 6 MICROSERVICES ====================
    story.append(
        section_banner(
            "3",
            "Spécification Détaillée des 6 Microservices Django",
            "Modèles ORM, routes API, permissions et règles de gestion de chaque service",
            st,
        )
    )
    story.append(Spacer(1, 8))

    # MS 1 : USER SERVICE
    story.extend(
        build_service_block(
            st,
            number=1,
            name="User & Authentication Service",
            port=8001,
            app_name="accounts",
            db_name="medoc_users_db",
            owner_desc="Gestion centralisée des identités, JWT, approbation des comptes et service des Templates HTML.",
            models_rows=[
                (
                    "User (AbstractUser)",
                    "username, email, password, first_name, last_name, role (doctor / patient / admin), "
                    "civility (Dr., Pr., M., Mme), phone, wilaya, avatar, verification_status (pending / verified / rejected)",
                    "Modèle utilisateur personnalisé (AUTH_USER_MODEL = 'accounts.User'). Indexé sur role et verification_status.",
                )
            ],
            endpoints_rows=[
                ("GET", "/", "Public", " Sert la page d'accueil index.html via Django TemplateView (ainsi que /patient, /medecin, /admin)."),
                ("GET", "/api/v1/auth/", "Public", "Index JSON interactif documentant tous les endpoints du service."),
                ("POST", "/api/v1/auth/register/", "Public", "Inscription d'un patient ou médecin (statut initial 'pending' pour les médecins)."),
                ("POST", "/api/v1/auth/login/", "Public", "Authentification et génération des tokens JWT (access 24h + refresh 7j + profil)."),
                ("POST", "/api/v1/auth/token/refresh/", "Public", "Renouvellement du token d'accès JWT via le refresh token."),
                ("GET/PUT", "/api/v1/auth/profile/", "JWT Auth", "Consultation et mise à jour du profil de l'utilisateur connecté."),
                ("GET", "/api/v1/auth/users/", "Public/Admin", "Liste filtrable par ?role=. Masque automatiquement les médecins non vérifiés au public."),
                ("PATCH", "/api/v1/auth/users/<pk>/verify/", "Admin JWT", "Validation ou refus d'un médecin par l'admin avec synchronisation vers doctor_service."),
                ("GET", "/api/v1/auth/verify/", "JWT Auth", "Vérifie la validité d'un token et retourne user_id, role et verification_status."),
            ],
            highlights=[
                "Séparation propre entre le portail d'administration métier MEDOC (<code>/admin</code>) et le back-office Django (<code>/django-admin/</code>).",
                "Filtrage de sécurité dans <code>UserListView</code> : un patient ou visiteur anonyme ne voit jamais les médecins <code>pending</code> ou <code>rejected</code>.",
                "Propagation automatique du statut d'approbation vers <code>doctor_service</code> via requête PATCH interne signée.",
            ],
        )
    )

    # MS 2 : DOCTOR SERVICE
    story.extend(
        build_service_block(
            st,
            number=2,
            name="Doctor & Directory Service",
            port=8002,
            app_name="doctors",
            db_name="medoc_doctors_db",
            owner_desc="Annuaire national des praticiens (58 Wilayas), spécialités, grilles tarifaires et créneaux.",
            models_rows=[
                (
                    "DoctorProfile",
                    "user_id (unique), civility, first_name, last_name, specialty, rpps, cabinet_name, address, wilaya, "
                    "city, phone_office, phone_emergency, teleconsultation_enabled, access_pmr, convention_sector, "
                    "slot_duration, rating, review_count, verification_status, verified_at",
                    "Profil métier complet du praticien. Seuls les profils verification_status='verified' apparaissent dans l'annuaire patient.",
                ),
                (
                    "Tarif",
                    "doctor (FK DoctorProfile), title, price (Decimal DZD), reimbursement",
                    "Grille des actes médicaux et taux de prise en charge (ex: Consultation spécialisée, Échographie).",
                ),
                (
                    "WeeklySchedule",
                    "doctor (FK DoctorProfile), day, start_time, end_time, is_active",
                    "Horaires d'ouverture hebdomadaires du cabinet par jour (Dimanche à Samedi).",
                ),
            ],
            endpoints_rows=[
                ("GET", "/api/v1/doctors/", "Public", "Recherche multicritère (?specialty=, ?wilaya=, ?teleconsultation=true, ?q=) des médecins vérifiés."),
                ("GET", "/api/v1/doctors/<pk>/", "Public", "Fiche publique détaillée d'un médecin vérifié (avec ses tarifs et horaires imbriqués)."),
                ("GET/PUT", "/api/v1/doctors/profile/", "JWT Médecin", "Récupération (auto-création si absent) et édition du profil cabinet par le praticien."),
                ("GET", "/api/v1/doctors/admin/", "Admin JWT", "Liste complète de tous les médecins (?status=pending|verified|rejected) pour modération."),
                ("PATCH", "/api/v1/doctors/<pk>/verify/", "Admin JWT", "Approbation ou rejet d'un praticien avec horodatage automatique verified_at."),
                ("PATCH", "/api/v1/doctors/by-user/<uid>/verify/", "Admin JWT", "Endpoint de synchronisation par user_id appelé lors de la validation côté user_service."),
            ],
            highlights=[
                "Moteur de recherche multi-champs combinant <code>Q(first_name) | Q(last_name) | Q(specialty) | Q(cabinet_name) | Q(city)</code>.",
                "Vérification du rôle administrateur à double niveau : lecture directe des claims du JWT stateless (<code>payload.role == 'admin'</code>) ou attributs staff.",
            ],
        )
    )

    story.append(PageBreak())

    # MS 3 : PATIENT SERVICE
    story.extend(
        build_service_block(
            st,
            number=3,
            name="Patient & Electronic Health Record Service",
            port=8003,
            app_name="patients",
            db_name="medoc_patients_db",
            owner_desc="Dossier Médical Partagé (DMP), biométrie, calcul automatique d'IMC, urgences et documents.",
            models_rows=[
                (
                    "PatientProfile",
                    "user_id (unique), civility, first_name, last_name, gender, birth_date, blood_group (ABO/Rhésus), "
                    "identity_card_number, wilaya, weight (kg), height (cm), bmi, blood_pressure, heart_rate, blood_sugar, "
                    "emergency_name/relation/phone, allergies (JSON), chronic_conditions (JSON), current_treatments (JSON)",
                    "Méthode save() surchargée : calcule et arrondit automatiquement l'IMC (bmi = weight / (height/100)²) à chaque sauvegarde.",
                ),
                (
                    "MedicalDocument",
                    "patient (FK), title, doc_type (analyse, imagerie, ordonnance, compte_rendu, autre), doctor_name, file_data, file_size",
                    "Coffre-fort numérique patient stockant bilans biologiques, radios/IRM et comptes-rendus hospitaliers.",
                ),
            ],
            endpoints_rows=[
                ("GET/PUT", "/api/v1/patients/profile/", "JWT Patient", "Consultation et mise à jour par le patient de son carnet de santé et ses constantes."),
                ("GET", "/api/v1/patients/ et /list/", "JWT Auth", "Liste des dossiers patients accessible aux praticiens authentifiés."),
                ("GET", "/api/v1/patients/user/<user_id>/", "JWT Médecin", "Accès direct au dossier médical complet d'un patient par son identifiant utilisateur."),
                ("GET/POST", "/api/v1/patients/documents/", "JWT Patient", "Liste et téléversement de nouveaux bilans ou documents médicaux dans le dossier patient."),
            ],
            highlights=[
                "Automatisation biométrique intégrée au modèle : dès que le poids et la taille sont renseignés, l'Indice de Masse Corporelle (IMC) est recalculé côté serveur.",
                "Champs structurés <code>JSONField</code> permettant de gérer dynamiquement les listes d'allergies médicamenteuses, maladies chroniques et traitements en cours.",
            ],
        )
    )

    # MS 4 : APPOINTMENT SERVICE
    story.extend(
        build_service_block(
            st,
            number=4,
            name="Appointment & Medical Agenda Service",
            port=8004,
            app_name="appointments",
            db_name="medoc_appointments_db",
            owner_desc="Planification des consultations, gestion des statuts temps réel et salle d'attente virtuelle.",
            models_rows=[
                (
                    "Appointment",
                    "patient_id, doctor_id, patient_name, patient_phone, doctor_name, doctor_specialty, date, time, "
                    "duration (min), type (presentiel, teleconsultation, urgence, domicile), reason, "
                    "status (confirmed, waiting, in_progress, completed, cancelled), notes, amount (DZD)",
                    "Tri chronologique natif sur ['date', 'time']. Double indexation sur doctor_id, patient_id, date et status.",
                )
            ],
            endpoints_rows=[
                ("GET", "/api/v1/appointments/", "JWT Auth", "Retourne les RDV impliquant l'utilisateur connecté (médecin ou patient), filtrables par ?date= et ?status=."),
                ("POST", "/api/v1/appointments/", "JWT Auth", "Réservation d'un nouveau créneau de consultation (présentiel, visio, urgence ou visite à domicile)."),
                ("GET/PUT/DEL", "/api/v1/appointments/<pk>/", "JWT Auth", "Consultation détaillée, reprogrammation, ajout de notes cliniques ou annulation d'un RDV."),
                ("PATCH", "/api/v1/appointments/<pk>/status/", "JWT Auth", "Transition rapide d'état (Confirmé -> En Salle d'Attente -> En Consultation -> Terminé)."),
            ],
            highlights=[
                "Isolation automatique des données : <code>Appointment.objects.filter(Q(doctor_id=uid) | Q(patient_id=uid))</code> garantit que chacun ne voit que ses propres rendez-vous.",
                "Support natif des 4 modes d'exercice algériens : Cabinet présentiel, Téléconsultation vidéo, Urgence et Visite à domicile.",
            ],
        )
    )

    story.append(PageBreak())

    # MS 5 : CHAT SERVICE
    story.extend(
        build_service_block(
            st,
            number=5,
            name="Real-Time Medical Chat Service (ASGI / WebSockets)",
            port=8005,
            app_name="messaging",
            db_name="medoc_chats_db",
            owner_desc="Messagerie instantanée sécurisée Patient-Praticien, salons dédiés et partage de pièces jointes.",
            models_rows=[
                (
                    "ChatRoom",
                    "room_name (unique), patient_id, doctor_id, patient_name, doctor_name, last_message, last_time, "
                    "unread_for_doctor, unread_for_patient",
                    "Représente un canal privé unique entre un patient et un médecin, trié par activité récente (-updated_at).",
                ),
                (
                    "ChatMessage",
                    "room (FK ChatRoom), sender_id, receiver_id, sender_role, sender_name, text, attachment (JSON), is_read",
                    "Historique persistant des échanges texte et fichiers médicaux joints ({title, size, url, type}).",
                ),
            ],
            endpoints_rows=[
                ("GET/POST", "/api/v1/chats/", "JWT Auth", "Liste des salons de discussion actifs du médecin ou du patient, ou ouverture d'un nouveau salon."),
                ("GET/POST", "/api/v1/chats/<room>/messages/", "JWT Auth", "Récupération de l'historique paginé des messages d'un salon ou envoi via REST."),
                ("WS (ASGI)", "ws://.../ws/chat/<room_name>/", "WebSocket", "Consumer asynchrone MedicalChatConsumer : diffusion instantanée via Redis Channel Layer."),
            ],
            highlights=[
                "Serveur ASGI <b>Daphne</b> couplé à <b>Django Channels</b> et <b>Redis (:6379)</b> permettant le push bidirectionnel en moins de 50 ms.",
                "Persistance asynchrone via <code>@database_sync_to_async</code> : chaque message WebSocket met à jour simultanément <code>ChatMessage</code> et l'aperçu <code>ChatRoom.last_message</code>.",
            ],
        )
    )

    # MS 6 : PRESCRIPTION SERVICE
    story.extend(
        build_service_block(
            st,
            number=6,
            name="Prescription, Certificates & PDF Engine Service",
            port=8006,
            app_name="documents",
            db_name="medoc_prescriptions_db",
            owner_desc="Émission d'ordonnances médicales structurées, certificats officiels et génération PDF A4.",
            models_rows=[
                (
                    "Prescription",
                    "doctor_id, doctor_name, doctor_specialty, cabinet_name, patient_id, patient_name, patient_age, diagnosis, notes",
                    "En-tête d'ordonnance médicale relié aux lignes de prescription via relation 1-N (items).",
                ),
                (
                    "PrescriptionItem",
                    "prescription (FK), medication, dosage, duration, notes",
                    "Ligne médicamenteuse détaillée : spécialité pharmaceutique, posologie quotidienne, durée et conseils.",
                ),
                (
                    "MedicalCertificate",
                    "doctor_id, doctor_name, patient_id, patient_name, cert_type (aptitude, arret_travail, bonne_sante), description, duration_days",
                    "Certificats médicaux réglementaires (aptitude sportive, arrêt de travail, non-contagion).",
                ),
            ],
            endpoints_rows=[
                ("GET/POST", "/api/v1/prescriptions/", "JWT Auth", "Création d'une ordonnance complète (avec ses items imbriqués) et historique médecin/patient."),
                ("GET", "/api/v1/prescriptions/<pk>/", "JWT Auth", "Détail JSON complet d'une ordonnance et de sa liste de médicaments."),
                ("GET", "/api/v1/prescriptions/<pk>/pdf/", "JWT Auth", "Génère à la volée en mémoire (BytesIO) et télécharge l'ordonnance officielle au format PDF A4."),
                ("GET/POST", "/api/v1/prescriptions/certificates/", "JWT Auth", "Émission et consultation des certificats médicaux officiels."),
            ],
            highlights=[
                "Moteur <code>pdf_generator.py</code> basé sur <b>ReportLab Platypus</b> : génère un PDF vectoriel propre avec en-tête du praticien, identité patient, symbole médical <b>Rx</b>, posologies numérotées et bloc cachet/signature.",
                "Aucun stockage fichier temporaire requis sur disque : le flux PDF est produit en RAM (<code>io.BytesIO</code>) et servi directement avec <code>Content-Disposition: attachment</code>.",
            ],
        )
    )

    story.append(PageBreak())

    # ==================== SECTION 4 & 5 : WORKFLOWS, INFRASTRUCTURE & DEPLOIEMENT ====================
    story.append(
        section_banner(
            "4",
            "Workflows Métier, Infrastructure Docker & Déploiement",
            "Validation Administrateur, API Gateway Nginx, Commandes d'exécution et Tests",
            st,
        )
    )
    story.append(Spacer(1, 8))

    story.append(Paragraph("4.1 Workflow de Modération et d'Approbation des Médecins", st["h2"]))
    story.append(
        Paragraph(
            "Afin de garantir la fiabilité médicale du portail national, aucun compte médecin nouvellement inscrit "
            "n'est visible publiquement par défaut :",
            st["body"],
        )
    )
    story.append(
        Paragraph(
            "1. <b>Inscription :</b> Le praticien crée son compte (statut initial <code>verification_status = 'pending'</code> dans Django et Firestore).",
            st["bullet"],
        )
    )
    story.append(
        Paragraph(
            "2. <b>Vérification Admin :</b> Depuis le portail <code>/admin</code>, l'administrateur contrôle le numéro d'ordre / RPPS et valide (<code>verified</code>) ou refuse (<code>rejected</code>) le dossier.",
            st["bullet"],
        )
    )
    story.append(
        Paragraph(
            "3. <b>Publication immédiate :</b> Dès le passage à <code>verified</code>, le praticien apparaît dans l'annuaire public <code>/api/v1/doctors/</code> et peut recevoir des rendez-vous patients.",
            st["bullet"],
        )
    )

    story.append(Paragraph("4.2 Routage de l'API Gateway Nginx (Port :8000)", st["h2"]))
    story.append(
        Paragraph(
            "Le conteneur <code>medoc_gateway</code> (<code>backend/gateway/nginx.conf</code>) centralise tout le trafic entrant, "
            "applique les en-têtes CORS universels, expose un endpoint de santé <code>/health</code>, sert les ressources statiques "
            "et redirige chaque préfixe vers l'upstream Django correspondant (incluant l'upgrade HTTP 1.1 <code>Upgrade: websocket</code> "
            "pour <code>/ws/chat/</code> vers <code>chat_service:8005</code>).",
            st["body"],
        )
    )

    story.append(Paragraph("4.3 Répartition Équipe & Commandes d'Exécution Rapide", st["h2"]))
    team_rows = [
        [Paragraph("Membre / Rôle", st["th"]), Paragraph("Périmètre Technique", st["th"]), Paragraph("Ports", st["th"])],
        [Paragraph("<b>Personne 1 (Lead)</b>", st["td"]), Paragraph("User Service, Templates Django, API Gateway Nginx, Docker & Firebase Hosting", st["td"]), Paragraph(":8000, :8001", st["td"])],
        [Paragraph("<b>Personne 2</b>", st["td"]), Paragraph("Doctor Service (Annuaire 58 Wilayas, tarifs, créneaux, modération)", st["td"]), Paragraph(":8002", st["td"])],
        [Paragraph("<b>Personne 3</b>", st["td"]), Paragraph("Patient Service (Dossier médical, constantes vitales, calcul auto IMC, documents)", st["td"]), Paragraph(":8003", st["td"])],
        [Paragraph("<b>Personne 4</b>", st["td"]), Paragraph("Appointment Service (Agenda médical, prise de RDV, salle d'attente)", st["td"]), Paragraph(":8004", st["td"])],
        [Paragraph("<b>Personne 5</b>", st["td"]), Paragraph("Chat Service (WebSockets Channels) & Prescription Service (Ordonnances PDF)", st["td"]), Paragraph(":8005, :8006", st["td"])],
    ]
    story.append(styled_table(team_rows, [115, 310, 80], header_bg=PRIMARY_DARK))
    story.append(Spacer(1, 8))

    story.append(Paragraph("Commandes de lancement et de validation :", st["h2"]))
    cmds = (
        "# Option A — Stack complète via Docker Compose (PostgreSQL + Redis + 6 Services + Gateway)\n"
        "cd backend && docker compose up --build -d\n\n"
        "# Option B — Lancement local rapide sur Windows (SQLite auto-fallback + Templates Django)\n"
        "backend\\services\\user_service\\venv\\Scripts\\python.exe backend\\services\\user_service\\manage.py runserver 8001\n"
        "backend\\services\\user_service\\venv\\Scripts\\python.exe backend\\services\\doctor_service\\manage.py runserver 8002\n"
        "backend\\services\\user_service\\venv\\Scripts\\python.exe backend\\services\\patient_service\\manage.py runserver 8003\n"
        "backend\\services\\user_service\\venv\\Scripts\\python.exe backend\\services\\appointment_service\\manage.py runserver 8004\n"
        "backend\\services\\user_service\\venv\\Scripts\\python.exe backend\\services\\prescription_service\\manage.py runserver 8006\n\n"
        "# Validation automatisée bout-en-bout des 6 microservices + téléchargement PDF\n"
        "python backend/test_api.py\n\n"
        "# Déploiement Cloud sur Firebase Hosting (https://drzone-ad80f.web.app)\n"
        "firebase deploy --only hosting"
    )
    story.append(code_box(cmds, st))
    story.append(Spacer(1, 10))

    story.append(
        Paragraph(
            "<b>Conclusion :</b> L'architecture mise en place sur le projet MEDOC offre une séparation claire des responsabilités, "
            "une résilience élevée grâce au mode hybride (Docker PostgreSQL / Local SQLite / Cloud Firestore), et une expérience "
            "utilisateur fluide aussi bien via les Templates Django que sur le déploiement cloud Firebase.",
            st["body"],
        )
    )

    doc.build(story, canvasmaker=ReportCanvas)
    print(f"PDF généré avec succès : {filepath}")


if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.abspath(__file__))
    output_pdf = os.path.join(base_dir, PDF_FILENAME)
    generate_pdf(output_pdf)

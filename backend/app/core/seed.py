import logging
import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.models import (
    Admin,
    Beach,
    CityNotice,
    Event,
    FerryTariff,
    MonitoredRoute,
    NewsHighlight,
    Place,
)

logger = logging.getLogger(__name__)
settings = get_settings()

INITIAL_BEACHES = [
    {
        "name": "Mar Grosso",
        "description": "Principal praia urbana de Laguna, com calçadão movimentado, hotéis, restaurantes e ampla faixa de areia. Excelente para caminhadas, banho e prática de esportes na orla e próximo aos Molhes da Barra.",
        "sea_profile": "Ondas médias, fundo arenoso suave e mar aberto com boa balneabilidade.",
        "sheltered_winds": "Abrigada de vento Nordeste (próximo aos Molhes da Barra)",
        "best_swell_direction": "Leste / Sudeste",
        "has_lifeguard": True,
        "has_kiosks": True,
        "display_order": 1,
    },
    {
        "name": "Praia do Gi",
        "description": "Extensa praia de mar aberto famosa pela formação rochosa mística da Pedra do Frade. Muito procurada para surf, pesca de arremesso e passeios tranquilos à beira-mar.",
        "sea_profile": "Ondas fortes e cavadas, correnteza moderada, fundo arenoso.",
        "sheltered_winds": "Abrigada de vento Sul em trechos protegidos pelas pontas",
        "best_swell_direction": "Leste / Nordeste",
        "has_lifeguard": True,
        "has_kiosks": True,
        "display_order": 2,
    },
    {
        "name": "Prainha do Farol de Santa Marta",
        "description": "Charmosa enseada aos pés do icônico Farol de Santa Marta. Mar calmo e protegido, muito procurada por famílias e banhistas na tradicional vila de pescadores.",
        "sea_profile": "Águas calmas a moderadas, enseada abrigada e límpida.",
        "sheltered_winds": "Abrigada de vento Sul e Sudoeste",
        "best_swell_direction": "Leste",
        "has_lifeguard": True,
        "has_kiosks": True,
        "display_order": 3,
    },
    {
        "name": "Praia do Cardoso",
        "description": "Reconhecida mundialmente no cenário do surf pelas ondas gigantes (Big Waves) no inverno e pela tradicional pesca artesanal da tainha. Natureza imponente ao sul do Farol.",
        "sea_profile": "Ondas tubulares e pesadas de grande porte, mar aberto e fundo de areia com pedras.",
        "sheltered_winds": "Abrigada de vento Nordeste",
        "best_swell_direction": "Sul / Sudeste",
        "has_lifeguard": True,
        "has_kiosks": False,
        "display_order": 4,
    },
    {
        "name": "Praia de Itapirubá (Sul)",
        "description": "Praia que divide os municípios de Laguna e Imbituba, com mar calmo e cristalino em sua enseada sul. Ideal para famílias, caminhadas ecológicas e descanso.",
        "sea_profile": "Mar calmo na baía protegida, areia compacta e águas límpidas.",
        "sheltered_winds": "Abrigada de vento Nordeste na porção sul",
        "best_swell_direction": "Leste / Sudeste",
        "has_lifeguard": True,
        "has_kiosks": True,
        "display_order": 5,
    },
]

# NOTA: Valores ilustrativos para conferência e edição posterior via /admin
INITIAL_FERRY_TARIFFS = [
    {
        "category": "Automóvel / Caminhonete",
        "description": "Veículo de passeio até 5 passageiros ou utilitário leve",
        "price": Decimal("23.00"),
        "return_included": False,
        "is_active": True,
        "display_order": 1,
    },
    {
        "category": "Motocicleta / Ciclomotor",
        "description": "Motos, motonetas e triciclos motorizados",
        "price": Decimal("6.00"),
        "return_included": False,
        "is_active": True,
        "display_order": 2,
    },
    {
        "category": "Bicicleta / Pedestre",
        "description": "Ciclistas e pedestres em travessia individual",
        "price": Decimal("0.00"),
        "return_included": False,
        "is_active": True,
        "display_order": 3,
    },
    {
        "category": "Caminhão Pequeno / Micro-ônibus",
        "description": "Veículos comerciais de 2 eixos ou vans de passageiros",
        "price": Decimal("42.00"),
        "return_included": False,
        "is_active": True,
        "display_order": 4,
    },
    {
        "category": "Caminhão Médio / Ônibus",
        "description": "Caminhão toco, ônibus rodoviário e veículos pesados",
        "price": Decimal("65.00"),
        "return_included": False,
        "is_active": True,
        "display_order": 5,
    },
]

INITIAL_PLACES = [
    {
        "name": "Molhes da Barra de Laguna",
        "category": "ponto_turistico",
        "description": "Um dos cartões-postais mais emblemáticos de Santa Catarina, famoso pela pesca cooperativa entre pescadores artesanais e os botos-pescadores, além de caminhadas ao pôr do sol.",
        "neighborhood": "Mar Grosso",
        "address": "Av. Senador Galotti, s/n - Mar Grosso, Laguna - SC",
        "likes_count": 42,
        "status": "approved",
        "submitter_name": "Equipe Radar Laguna",
    },
    {
        "name": "Centro Histórico de Laguna",
        "category": "cultura",
        "description": "Conjunto arquitetônico tombado pelo IPHAN com casarios coloniais preservados, Igreja Matriz Santo Antônio dos Anjos, Mercado Público e Museu Casa de Anita.",
        "neighborhood": "Centro Histórico",
        "address": "Praça Vidal Ramos - Centro, Laguna - SC",
        "likes_count": 35,
        "status": "approved",
        "submitter_name": "Equipe Radar Laguna",
    },
    {
        "name": "Mirante da Glória",
        "category": "ponto_turistico",
        "description": "Ponto panorâmico no alto do Morro da Glória com vista de 360 graus das lagoas Santo Antônio e Imaruí, da Ponte Anita Garibaldi, do Centro Histórico e do mar.",
        "neighborhood": "Morro da Glória",
        "address": "Morro da Glória - Centro, Laguna - SC",
        "likes_count": 28,
        "status": "approved",
        "submitter_name": "Equipe Radar Laguna",
    },
]


def seed_initial_data(db: Session) -> None:
    """Popula dados iniciais essenciais para o Radar Laguna se as tabelas estiverem vazias."""
    try:
        now_utc = datetime.now(timezone.utc)

        # 1. Admin inicial (Owner)
        owner_admin = db.query(Admin).first()
        if owner_admin is None:
            admin_email = os.getenv("INITIAL_ADMIN_EMAIL")
            admin_password = os.getenv("INITIAL_ADMIN_PASSWORD")

            if not admin_email or not admin_password:
                # Fallback seguro para ambiente de desenvolvimento local
                admin_email = "admin@radarlaguna.local"
                admin_password = "Admin123!"
                logger.warning(
                    "[SEED] Criando admin inicial 'owner' com credenciais padrão de desenvolvimento: "
                    "email='%s', senha='%s'. Altere em produção!",
                    admin_email,
                    admin_password,
                )

            owner_admin = Admin(
                name="Administrador Radar Laguna",
                email=admin_email.strip().lower(),
                password_hash=hash_password(admin_password),
                role="owner",
                is_active=True,
            )
            db.add(owner_admin)
            db.commit()
            db.refresh(owner_admin)
            logger.info("Admin inicial 'owner' criado com sucesso.")

        # 2. Praias de Laguna
        if db.query(Beach).first() is None:
            logger.info("Populando praias iniciais de Laguna...")
            for beach_data in INITIAL_BEACHES:
                db.add(Beach(**beach_data))
            db.commit()

        # 3. Tarifas ilustrativas da Balsa
        if db.query(FerryTariff).first() is None:
            logger.info("Populando tarifas iniciais da Balsa (valores ilustrativos)...")
            for tariff_data in INITIAL_FERRY_TARIFFS:
                db.add(FerryTariff(**tariff_data))
            db.commit()

        # 4. Eventos futuros aprovados
        if db.query(Event).first() is None:
            logger.info("Populando eventos iniciais de Laguna...")
            initial_events = [
                Event(
                    title="Feira Cultural e Gastronômica do Mercado Público",
                    description="Encontro com gastronomia típica açoriana, artesanato local e música ao vivo às margens da Lagoa Santo Antônio.",
                    category="gastronomia",
                    location_name="Mercado Público de Laguna",
                    address="Av. Getúlio Vargas - Centro Histórico, Laguna - SC",
                    start_date=now_utc + timedelta(days=3, hours=2),
                    end_date=now_utc + timedelta(days=3, hours=7),
                    ticket_info="Entrada gratuita",
                    status="approved",
                    submitter_name="Equipe Radar Laguna",
                    reviewed_by_id=owner_admin.id,
                ),
                Event(
                    title="Encontro de Surf e Limpeza de Orla nos Molhes",
                    description="Manhã de esporte, mutirão ambiental e apresentações culturais abertas à comunidade na praia do Mar Grosso.",
                    category="esporte",
                    location_name="Molhes da Barra - Mar Grosso",
                    address="Av. Senador Galotti - Mar Grosso, Laguna - SC",
                    start_date=now_utc + timedelta(days=6, hours=1),
                    end_date=now_utc + timedelta(days=6, hours=5),
                    ticket_info="Gratuito",
                    status="approved",
                    submitter_name="Equipe Radar Laguna",
                    reviewed_by_id=owner_admin.id,
                ),
            ]
            db.add_all(initial_events)
            db.commit()

        # 5. Lugares aprovados do Guia Local
        if db.query(Place).first() is None:
            logger.info("Populando lugares iniciais do Guia Local...")
            for place_data in INITIAL_PLACES:
                db.add(Place(**place_data, reviewed_by_id=owner_admin.id))
            db.commit()

        # 6. Avisos e plantões ativos
        if db.query(CityNotice).first() is None:
            logger.info("Populando avisos e plantões iniciais...")
            initial_notices = [
                CityNotice(
                    title="Plantão Farmácia Central 24h",
                    message="Atendimento farmacêutico de plantão durante toda a semana na região do Centro Histórico, Rua Gustavo Richard, 142.",
                    priority="normal",
                    category="pharmacy",
                    valid_until=now_utc + timedelta(days=7),
                    is_active=True,
                    created_by_id=owner_admin.id,
                ),
                CityNotice(
                    title="Trânsito e Embarque na Balsa da Barra",
                    message="Horários de maior movimento previstos entre 17h e 19h no acesso sentido Centro -> Magalhães. Acompanhe os relatos em tempo real.",
                    priority="high",
                    category="traffic",
                    valid_until=now_utc + timedelta(days=14),
                    is_active=True,
                    created_by_id=owner_admin.id,
                ),
            ]
            db.add_all(initial_notices)
            db.commit()

        # 7. Destaques de Notícias (Agora Laguna)
        if db.query(NewsHighlight).first() is None:
            logger.info("Populando manchetes de exemplo do Agora Laguna...")
            initial_news = [
                NewsHighlight(
                    title="Pesca com os botos nos Molhes da Barra segue atraindo visitantes e pesquisadores",
                    summary="Tradição secular reconhecida como patrimônio cultural movimenta o turismo sustentável e a economia pesqueira de Laguna.",
                    source_name="Agora Laguna",
                    source_url="https://www.agoralaguna.com.br",
                    published_at=now_utc - timedelta(hours=3),
                    is_active=True,
                ),
                NewsHighlight(
                    title="Centro Histórico recebe nova agenda de roteiros culturais e visitação guiada",
                    summary="Moradores e turistas podem conferir os horários estendidos do Mercado Público, Casa de Anita e praças da região central.",
                    source_name="Agora Laguna",
                    source_url="https://www.agoralaguna.com.br",
                    published_at=now_utc - timedelta(hours=8),
                    is_active=True,
                ),
            ]
            db.add_all(initial_news)
            db.commit()

        # 8. Trechos Monitorados (Balsa e Trânsito Urbano)
        if db.query(MonitoredRoute).first() is None:
            logger.info("Populando trechos monitorados iniciais...")
            initial_routes = [
                MonitoredRoute(
                    name="Centro → Barra",
                    subtitle="Balsa Laguna ↔ Magalhães",
                    category="balsa",
                    display_order=1,
                    is_active=True,
                    created_by_id=owner_admin.id,
                ),
                MonitoredRoute(
                    name="Barra → Centro",
                    subtitle="Balsa Magalhães ↔ Centro",
                    category="balsa",
                    display_order=2,
                    is_active=True,
                    created_by_id=owner_admin.id,
                ),
                MonitoredRoute(
                    name="Cabeçudas → Centro",
                    subtitle="Acesso Morro / Centro",
                    category="transito",
                    display_order=3,
                    is_active=True,
                    created_by_id=owner_admin.id,
                ),
            ]
            db.add_all(initial_routes)
            db.commit()

    except Exception as exc:
        db.rollback()
        logger.error(f"Erro ao popular dados iniciais do seed: {exc}")
        raise

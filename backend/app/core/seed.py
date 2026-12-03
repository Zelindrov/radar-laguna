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

LEGACY_BEACH_RENAMES = {
    "Mar Grosso": "Praia do Mar Grosso",
    "Prainha do Farol de Santa Marta": "Prainha do Farol (Cabo de Santa Marta)",
    "Praia de Itapirubá (Sul)": "Praia de Itapirubá (Lado Sul / Laguna)",
}

INITIAL_BEACHES = [
    {
        "name": "Praia do Mar Grosso",
        "description": "Principal praia urbana de Laguna, com calçadão, infraestrutura completa e faixa de areia extensa. Mais protegida no canto dos Molhes em dias de vento Sul ou Sudoeste.",
        "sea_profile": "Ondas médias, fundo arenoso suave e boa balneabilidade.",
        "sheltered_winds": "Sul / Sudoeste (canto dos Molhes)",
        "best_swell_direction": "Leste / Sudeste",
        "has_lifeguard": True,
        "has_kiosks": True,
        "display_order": 1,
    },
    {
        "name": "Praia do Iró",
        "description": "Enseada urbana entre o Mar Grosso e o Gi, emoldurada por costões rochosos que oferecem bom abrigo em diferentes direções de vento.",
        "sea_profile": "Mar moderado protegido por costões rochosos.",
        "sheltered_winds": "Norte / Nordeste / Sul",
        "best_swell_direction": "Leste",
        "has_lifeguard": True,
        "has_kiosks": True,
        "display_order": 2,
    },
    {
        "name": "Praia do Gi",
        "description": "Faixa litorânea extensa conhecida pela formação da Pedra do Frade, muito procurada para surf e caminhadas. O canto sul próximo ao morro protege de ventos de Sul e Sudoeste.",
        "sea_profile": "Ondas fortes e cavadas em mar aberto, com canto sul mais abrigado.",
        "sheltered_winds": "Sul / Sudoeste (canto sul junto ao morro)",
        "best_swell_direction": "Leste / Nordeste",
        "has_lifeguard": True,
        "has_kiosks": True,
        "display_order": 3,
    },
    {
        "name": "Praia do Sol",
        "description": "Praia ampla na região norte de Laguna com mar aberto e ondas fortes; exposta aos ventos de Nordeste e Leste, com leve abrigo ao sul próximo aos morros.",
        "sea_profile": "Mar aberto com ondas fortes e correntes variáveis.",
        "sheltered_winds": "Sul (leve abrigo próximo aos morros)",
        "best_swell_direction": "Leste / Sudeste",
        "has_lifeguard": True,
        "has_kiosks": True,
        "display_order": 4,
    },
    {
        "name": "Praia de Itapirubá (Lado Sul / Laguna)",
        "description": "Enseada serena na divisa norte do município, com canto sul abrigado pelo morro contra ventos de Sul e Sudoeste, ideal para famílias.",
        "sea_profile": "Mar calmo na enseada sul protegida pelo morro.",
        "sheltered_winds": "Sul / Sudoeste (canto sul junto ao morro)",
        "best_swell_direction": "Leste / Sudeste",
        "has_lifeguard": True,
        "has_kiosks": True,
        "display_order": 5,
    },
    {
        "name": "Praia da Tereza",
        "description": "Enseada reservada entre morros após a travessia da balsa, com paisagem preservada e excelente proteção contra ventos de Sul e Sudoeste.",
        "sea_profile": "Águas tranquilas a moderadas em enseada cercada por morros.",
        "sheltered_winds": "Sul / Sudoeste",
        "best_swell_direction": "Leste / Nordeste",
        "has_lifeguard": False,
        "has_kiosks": False,
        "display_order": 6,
    },
    {
        "name": "Praia do Tamborete",
        "description": "Pequena enseada próxima à Ponta da Barra e à Praia da Tereza, bastante protegida contra ventos de Sul, Sudoeste e Oeste.",
        "sea_profile": "Enseada abrigada de águas calmas e acesso rústico.",
        "sheltered_winds": "Sul / Sudoeste / Oeste",
        "best_swell_direction": "Leste",
        "has_lifeguard": False,
        "has_kiosks": False,
        "display_order": 7,
    },
    {
        "name": "Praia da Galheta",
        "description": "Enseada preservada na região do Cabo de Santa Marta cercada por dunas e costões, protegida de ventos de Norte, Noroeste ou Sul conforme o canto.",
        "sea_profile": "Mar limpo em baía natural com formações rochosas.",
        "sheltered_winds": "Norte / Noroeste / Sul (conforme o canto)",
        "best_swell_direction": "Leste / Sudeste",
        "has_lifeguard": False,
        "has_kiosks": False,
        "display_order": 8,
    },
    {
        "name": "Prainha do Farol (Cabo de Santa Marta)",
        "description": "Enseada clássica aos pés do Farol de Santa Marta, muito abrigada de ventos de Norte e Nordeste, procurada por famílias e pescadores.",
        "sea_profile": "Águas calmas a moderadas e fundo arenoso limpo.",
        "sheltered_winds": "Norte / Nordeste",
        "best_swell_direction": "Leste / Sul",
        "has_lifeguard": True,
        "has_kiosks": True,
        "display_order": 9,
    },
    {
        "name": "Praia Grande do Farol (Cabo de Santa Marta)",
        "description": "Praia de mar aberto referência para o surf no Cabo de Santa Marta, com proteção parcial no canto sul contra ventos de Sul e Sudoeste.",
        "sea_profile": "Ondas consistentes de mar aberto e ampla faixa de areia.",
        "sheltered_winds": "Sul / Sudoeste (proteção parcial no canto sul)",
        "best_swell_direction": "Leste / Sudeste",
        "has_lifeguard": True,
        "has_kiosks": True,
        "display_order": 10,
    },
    {
        "name": "Praia do Cardoso",
        "description": "Ao sul do Farol de Santa Marta, famosa pelas ondas pesadas de inverno e pela pesca da tainha; o canto norte oferece abrigo contra ventos de Nordeste e Norte.",
        "sea_profile": "Ondas grandes e fortes de mar aberto com fundo misto.",
        "sheltered_winds": "Norte / Nordeste (canto norte)",
        "best_swell_direction": "Sul / Sudeste",
        "has_lifeguard": True,
        "has_kiosks": False,
        "display_order": 11,
    },
    {
        "name": "Praia da Cigana",
        "description": "Enseada tranquila próxima ao acesso do Camacho e do Farol, com boa proteção contra ventos de Sul e Sudoeste.",
        "sea_profile": "Ondas moderadas e águas claras em enseada acolhedora.",
        "sheltered_winds": "Sul / Sudoeste",
        "best_swell_direction": "Leste / Nordeste",
        "has_lifeguard": True,
        "has_kiosks": True,
        "display_order": 12,
    },
    {
        "name": "Praia de Santa Marta Pequena",
        "description": "Enseada acolhedora na região da ilha do Farol, protegida contra ventos predominantes de Norte e Nordeste.",
        "sea_profile": "Mar calmo a moderado em ambiente reservado.",
        "sheltered_winds": "Norte / Nordeste",
        "best_swell_direction": "Leste / Sudeste",
        "has_lifeguard": False,
        "has_kiosks": False,
        "display_order": 13,
    },
    {
        "name": "Praia do Camacho (Trecho Laguna)",
        "description": "Faixa costeira aberta junto à barra do Camacho ao sul do município, ideal para pesca artesanal e longas caminhadas na orla.",
        "sea_profile": "Mar aberto e faixa de areia contínua exposta à ondulação.",
        "sheltered_winds": "Exposta (mar aberto)",
        "best_swell_direction": "Leste / Sudeste",
        "has_lifeguard": False,
        "has_kiosks": False,
        "display_order": 14,
    },
]

LEGACY_TARIFF_CATEGORIES = {
    "Automóvel / Caminhonete",
    "Motocicleta / Ciclomotor",
    "Bicicleta / Pedestre",
    "Caminhão Médio / Ônibus",
}

OFFICIAL_FERRY_TARIFFS = [
    {
        "category": "Passageiros / Pedestres",
        "description": "Travessia individual realizada a pé (por passageiro).",
        "price": Decimal("0.00"),
        "resident_price": Decimal("0.00"),
        "return_included": False,
        "is_active": True,
        "display_order": 1,
    },
    {
        "category": "Automóvel / Caminhonete / Van",
        "description": "Veículos de passeio, picapes leves e vans de passageiros até 2 eixos (por travessia).",
        "price": Decimal("26.00"),
        "resident_price": Decimal("14.50"),
        "return_included": False,
        "is_active": True,
        "display_order": 2,
    },
    {
        "category": "Caminhão Pequeno / Micro-ônibus",
        "description": "Veículos utilitários de carga leve, caminhões 3/4 (VUC) e micro-ônibus (por travessia).",
        "price": Decimal("35.50"),
        "resident_price": None,
        "return_included": False,
        "is_active": True,
        "display_order": 3,
    },
    {
        "category": "Caminhão Toco",
        "description": "Caminhão semipesado de 2 eixos simples, sem eixo auxiliar (por travessia).",
        "price": Decimal("59.50"),
        "resident_price": None,
        "return_included": False,
        "is_active": True,
        "display_order": 4,
    },
    {
        "category": "Caminhão Trucado",
        "description": "Caminhão pesado de 3 eixos com eixo duplo traseiro (truck) (por travessia).",
        "price": Decimal("83.50"),
        "resident_price": None,
        "return_included": False,
        "is_active": True,
        "display_order": 5,
    },
    {
        "category": "Veículo Carga Perigosa",
        "description": "Caminhões transportando produtos inflamáveis, químicos ou cargas especiais regulamentadas (por travessia).",
        "price": Decimal("101.00"),
        "resident_price": None,
        "return_included": False,
        "is_active": True,
        "display_order": 6,
    },
    {
        "category": "Ônibus Turismo",
        "description": "Ônibus rodoviários e de fretamento turístico (por travessia).",
        "price": Decimal("83.50"),
        "resident_price": None,
        "return_included": False,
        "is_active": True,
        "display_order": 7,
    },
    {
        "category": "Ônibus Linha",
        "description": "Ônibus do transporte coletivo regular de passageiros (por travessia).",
        "price": Decimal("43.00"),
        "resident_price": None,
        "return_included": False,
        "is_active": True,
        "display_order": 8,
    },
    {
        "category": "Motocicleta",
        "description": "Motos, motonetas, ciclomotores e triciclos motorizados (por travessia).",
        "price": Decimal("5.00"),
        "resident_price": Decimal("4.00"),
        "return_included": False,
        "is_active": True,
        "display_order": 9,
    },
    {
        "category": "Bicicleta",
        "description": "Ciclistas realizando a travessia com bicicleta (por travessia).",
        "price": Decimal("3.00"),
        "resident_price": None,
        "return_included": False,
        "is_active": True,
        "display_order": 10,
    },
    {
        "category": "Carroça",
        "description": "Veículos de tração animal (por travessia).",
        "price": Decimal("5.50"),
        "resident_price": None,
        "return_included": False,
        "is_active": True,
        "display_order": 11,
    },
    {
        "category": "Animais",
        "description": "Travessia de animais de grande porte conduzidos (ex.: equinos e bovinos, por unidade).",
        "price": Decimal("4.50"),
        "resident_price": None,
        "return_included": False,
        "is_active": True,
        "display_order": 12,
    },
    {
        "category": "Automóvel com Reboque",
        "description": "Carro ou caminhonete acoplado a carretinha, barco ou reboque leve (por travessia).",
        "price": Decimal("37.50"),
        "resident_price": Decimal("25.00"),
        "return_included": False,
        "is_active": True,
        "display_order": 13,
    },
    {
        "category": "Jamanta",
        "description": "Carretas, bitrens e combinações articuladas de carga pesada acima de 3 eixos (por travessia).",
        "price": Decimal("101.00"),
        "resident_price": None,
        "return_included": False,
        "is_active": True,
        "display_order": 14,
    },
]

LEGACY_ROUTE_NAMES = {
    "Centro → Barra",
    "Barra → Centro",
    "Cabeçudas → Centro",
}

INITIAL_ROUTES = [
    {
        "name": "Travessia da Balsa (Centro / Porto ↔ Ponta da Barra)",
        "subtitle": "Balsa Laguna ↔ Magalhães / Ponta da Barra",
        "category": "balsa",
        "display_order": 1,
    },
    {
        "name": "Acesso Principal BR-101 / Av. Colombo Machado Salles",
        "subtitle": "Entrada da Cidade / Acesso Centro",
        "category": "transito",
        "display_order": 2,
    },
    {
        "name": "Centro Histórico & Mercado Público",
        "subtitle": "Ruas Centrais e Orla do Porto",
        "category": "transito",
        "display_order": 3,
    },
    {
        "name": "Magalhães & Orla da Lagoa",
        "subtitle": "Acesso Balsa e Avenida Beira-Lagoa",
        "category": "transito",
        "display_order": 4,
    },
    {
        "name": "Mar Grosso & Molhes da Barra",
        "subtitle": "Orla Urbana e Acesso aos Molhes",
        "category": "transito",
        "display_order": 5,
    },
    {
        "name": "Praia do Iró & Praia do Gi",
        "subtitle": "Via Costeira / Pedra do Frade",
        "category": "transito",
        "display_order": 6,
    },
    {
        "name": "Praia do Sol & Acesso Itapirubá",
        "subtitle": "Região Norte / Divisa Imbituba",
        "category": "transito",
        "display_order": 7,
    },
    {
        "name": "Portinho & Vila Vitória",
        "subtitle": "Eixo Urbano Leste / Lagoa",
        "category": "transito",
        "display_order": 8,
    },
    {
        "name": "Progresso & Esperança",
        "subtitle": "Corredor Residencial e Comércio",
        "category": "transito",
        "display_order": 9,
    },
    {
        "name": "Campo de Fora & Jardim Juliana",
        "subtitle": "Acesso Oeste e Bairros",
        "category": "transito",
        "display_order": 10,
    },
    {
        "name": "Barranceira & Ponte Anita Garibaldi (Acesso Norte)",
        "subtitle": "BR-101 Norte / Ponte Estaiada",
        "category": "transito",
        "display_order": 11,
    },
    {
        "name": "Caputera & Perrixil",
        "subtitle": "Área Rural e Acesso Norte",
        "category": "transito",
        "display_order": 12,
    },
    {
        "name": "Barbacena & Figueira",
        "subtitle": "Margem da Lagoa / Comunidades",
        "category": "transito",
        "display_order": 13,
    },
    {
        "name": "Bentos & Parobé",
        "subtitle": "Região Agrícola e Estrada Geral",
        "category": "transito",
        "display_order": 14,
    },
    {
        "name": "Ribeirão Pequeno & Bananal (Região das Lagoas)",
        "subtitle": "Estrada Geral das Lagoas",
        "category": "transito",
        "display_order": 15,
    },
    {
        "name": "Cabeçudas & Ponta da Barra (Lado Sul da Balsa)",
        "subtitle": "Desembarque Balsa / Acesso Ilha",
        "category": "balsa",
        "display_order": 16,
    },
    {
        "name": "Passagem da Barra & Campos Verdes",
        "subtitle": "Estrada da Barra / Cabo de Santa Marta",
        "category": "transito",
        "display_order": 17,
    },
    {
        "name": "Estrada do Farol de Santa Marta & Cigana",
        "subtitle": "Acesso Cabo de Santa Marta",
        "category": "transito",
        "display_order": 18,
    },
    {
        "name": "Camacho & Cardoso (Extremo Sul)",
        "subtitle": "Faixa Sul / Barra do Camacho",
        "category": "transito",
        "display_order": 19,
    },
]

LEGACY_PLACE_RENAMES = {
    "Molhes da Barra de Laguna": "Molhes da Barra e Pesca com os Botos",
    "Mirante da Glória": "Mirante da Glória & Orla da Lagoa",
}

INITIAL_PLACES = [
    {
        "name": "Centro Histórico de Laguna",
        "category": "cultura",
        "description": "Conjunto arquitetônico tombado pelo IPHAN com ruas de pedra, casarios coloniais, Igreja Matriz Santo Antônio dos Anjos e atmosfera histórica única.",
        "neighborhood": "Centro Histórico",
        "address": "Praça Vidal Ramos - Centro Histórico, Laguna - SC",
        "likes_count": 38,
        "status": "approved",
        "submitter_name": "Equipe Radar Laguna",
    },
    {
        "name": "Casa de Anita",
        "category": "cultura",
        "description": "Museu e marco histórico dedicado a Anita Garibaldi no coração da cidade, preservando acervos e memórias da República Juliana.",
        "neighborhood": "Centro Histórico",
        "address": "Rua Anita Garibaldi, s/n - Centro Histórico, Laguna - SC",
        "likes_count": 31,
        "status": "approved",
        "submitter_name": "Equipe Radar Laguna",
    },
    {
        "name": "Mercado Público Municipal",
        "category": "gastronomia",
        "description": "Ponto tradicional às margens da lagoa para passear, comprar produtos regionais, artesanato e experimentar pratos e cafés locais.",
        "neighborhood": "Centro Histórico",
        "address": "Av. Getúlio Vargas, s/n - Centro Histórico, Laguna - SC",
        "likes_count": 34,
        "status": "approved",
        "submitter_name": "Equipe Radar Laguna",
    },
    {
        "name": "Fonte da Carioca",
        "category": "cultura",
        "description": "Construção histórica do século XIX no centro urbano, cercada por sombra e história, parada clássica em caminhadas culturais pelo Centro.",
        "neighborhood": "Centro Histórico",
        "address": "Praça da Fonte da Carioca - Centro Histórico, Laguna - SC",
        "likes_count": 21,
        "status": "approved",
        "submitter_name": "Equipe Radar Laguna",
    },
    {
        "name": "Molhes da Barra e Pesca com os Botos",
        "category": "ponto_turistico",
        "description": "Passeio icônico de Laguna para caminhar até o canal da barra e observar a histórica pesca cooperativa entre pescadores artesanais e botos-pescadores.",
        "neighborhood": "Mar Grosso",
        "address": "Av. Senador Galotti, s/n - Mar Grosso, Laguna - SC",
        "likes_count": 49,
        "status": "approved",
        "submitter_name": "Equipe Radar Laguna",
    },
    {
        "name": "Farol de Santa Marta",
        "category": "ponto_turistico",
        "description": "Cartão-postal histórico inaugurado em 1891 no Cabo de Santa Marta, com vista panorâmica do oceano, praias e enseadas da região da ilha.",
        "neighborhood": "Farol de Santa Marta",
        "address": "Cabo de Santa Marta - Laguna - SC",
        "likes_count": 46,
        "status": "approved",
        "submitter_name": "Equipe Radar Laguna",
    },
    {
        "name": "Mirante da Glória & Orla da Lagoa",
        "category": "ponto_turistico",
        "description": "Visuais panorâmicos do alto do Morro da Glória e da Avenida Beira-Lagoa, ideais para caminhar ao entardecer e contemplar a lagoa e a Ponte Anita Garibaldi.",
        "neighborhood": "Morro da Glória",
        "address": "Morro da Glória / Av. Beira-Lagoa - Laguna - SC",
        "likes_count": 33,
        "status": "approved",
        "submitter_name": "Equipe Radar Laguna",
    },
    {
        "name": "Pedra do Frade (Praia do Gi)",
        "category": "ponto_turistico",
        "description": "Formação rochosa marcante na orla da Praia do Gi, muito procurada para contemplação, fotos e caminhadas à beira-mar.",
        "neighborhood": "Praia do Gi",
        "address": "Orla da Praia do Gi - Laguna - SC",
        "likes_count": 27,
        "status": "approved",
        "submitter_name": "Equipe Radar Laguna",
    },
    {
        "name": "Calçadão e Orla do Mar Grosso",
        "category": "ponto_turistico",
        "description": "Passeio tradicional à beira-mar com ciclovia, quiosques, bares e restaurantes para caminhar, pedalar e aproveitar a praia durante todo o dia.",
        "neighborhood": "Mar Grosso",
        "address": "Av. Senador Galotti / Av. João Pinho - Mar Grosso, Laguna - SC",
        "likes_count": 36,
        "status": "approved",
        "submitter_name": "Equipe Radar Laguna",
    },
    {
        "name": "Restaurantes de Frutos do Mar na Ponta da Barra",
        "category": "gastronomia",
        "description": "Roteiro gastronômico clássico logo após a travessia da balsa, com restaurantes especializados em tainha, camarão, ostras e frutos do mar frescos.",
        "neighborhood": "Ponta da Barra",
        "address": "Passagem da Barra / Ponta da Barra - Laguna - SC",
        "likes_count": 41,
        "status": "approved",
        "submitter_name": "Equipe Radar Laguna",
    },
    {
        "name": "Cafés, Padarias e Gastronomia do Centro & Mar Grosso",
        "category": "gastronomia",
        "description": "Opções variadas para café da manhã, confeitaria artesanal, lanches e almoços entre as ruas históricas do Centro e a orla do Mar Grosso.",
        "neighborhood": "Mar Grosso",
        "address": "Centro Histórico e Av. João Pinho - Mar Grosso, Laguna - SC",
        "likes_count": 29,
        "status": "approved",
        "submitter_name": "Equipe Radar Laguna",
    },
    {
        "name": "Trilhas e Mirantes da Tereza, Galheta e Cardoso",
        "category": "ponto_turistico",
        "description": "Roteiros ao ar livre na porção sul da ilha para quem busca natureza preservada, dunas, costões rochosos e vista aberta para o mar.",
        "neighborhood": "Tereza / Galheta",
        "address": "Região Sul da Ilha (via Balsa) - Laguna - SC",
        "likes_count": 30,
        "status": "approved",
        "submitter_name": "Equipe Radar Laguna",
    },
]


def _sync_beaches(db: Session) -> None:
    changed = False
    for old_name, new_name in LEGACY_BEACH_RENAMES.items():
        old_row = db.query(Beach).filter(Beach.name == old_name).first()
        if old_row:
            target_exists = db.query(Beach).filter(Beach.name == new_name).first()
            if target_exists:
                db.delete(old_row)
            else:
                old_row.name = new_name
            changed = True
    if changed:
        db.flush()

    existing_names = {name for (name,) in db.query(Beach.name).all()}
    for beach_data in INITIAL_BEACHES:
        existing = db.query(Beach).filter(Beach.name == beach_data["name"]).first()
        if existing is None:
            db.add(Beach(**beach_data))
            changed = True
        elif existing.name in LEGACY_BEACH_RENAMES.values() and len(existing_names) <= 6:
            existing.description = beach_data["description"]
            existing.sea_profile = beach_data["sea_profile"]
            existing.sheltered_winds = beach_data["sheltered_winds"]
            existing.best_swell_direction = beach_data["best_swell_direction"]
            existing.has_lifeguard = beach_data["has_lifeguard"]
            existing.has_kiosks = beach_data["has_kiosks"]
            existing.display_order = beach_data["display_order"]
            changed = True

    if changed:
        db.commit()


def _sync_ferry_tariffs(db: Session) -> None:
    has_legacy = (
        db.query(FerryTariff)
        .filter(FerryTariff.category.in_(LEGACY_TARIFF_CATEGORIES))
        .first()
        is not None
    )
    is_empty = db.query(FerryTariff).first() is None

    if has_legacy:
        db.query(FerryTariff).filter(
            FerryTariff.category.in_(LEGACY_TARIFF_CATEGORIES)
        ).delete(synchronize_session=False)
        old_small_truck = (
            db.query(FerryTariff)
            .filter(FerryTariff.category == "Caminhão Pequeno / Micro-ônibus")
            .first()
        )
        if old_small_truck and old_small_truck.price == Decimal("42.00"):
            old_small_truck.price = Decimal("35.50")
            old_small_truck.description = OFFICIAL_FERRY_TARIFFS[2]["description"]
            old_small_truck.display_order = 3
        db.flush()

    if is_empty or has_legacy:
        existing_categories = {cat for (cat,) in db.query(FerryTariff.category).all()}
        for item in OFFICIAL_FERRY_TARIFFS:
            if item["category"] not in existing_categories:
                db.add(FerryTariff(**item))
        db.commit()


def _sync_routes(db: Session, owner_admin_id: int | None) -> None:
    existing_names = {name for (name,) in db.query(MonitoredRoute.name).all()}
    has_only_legacy = bool(existing_names and existing_names.issubset(LEGACY_ROUTE_NAMES))

    if has_only_legacy:
        db.query(MonitoredRoute).filter(
            MonitoredRoute.name.in_(LEGACY_ROUTE_NAMES)
        ).delete(synchronize_session=False)
        db.flush()
        existing_names.clear()

    added = 0
    for route_data in INITIAL_ROUTES:
        if route_data["name"] not in existing_names:
            db.add(
                MonitoredRoute(
                    **route_data,
                    is_active=True,
                    created_by_id=owner_admin_id,
                )
            )
            added += 1

    if added or has_only_legacy:
        db.commit()


def _sync_places(db: Session, owner_admin_id: int | None) -> None:
    changed = False
    for old_name, new_name in LEGACY_PLACE_RENAMES.items():
        old_row = db.query(Place).filter(Place.name == old_name).first()
        if old_row:
            target_exists = db.query(Place).filter(Place.name == new_name).first()
            if target_exists:
                db.delete(old_row)
            else:
                old_row.name = new_name
            changed = True
    if changed:
        db.flush()

    existing_names = {name for (name,) in db.query(Place.name).all()}
    for place_data in INITIAL_PLACES:
        if place_data["name"] not in existing_names:
            db.add(Place(**place_data, reviewed_by_id=owner_admin_id))
            changed = True

    if changed:
        db.commit()


def seed_initial_data(db: Session) -> None:
    try:
        now_utc = datetime.now(timezone.utc)
        is_production = settings.environment.strip().lower() == "production"

        owner_admin = db.query(Admin).first()
        if owner_admin is None:
            admin_email = settings.initial_admin_email or os.getenv("INITIAL_ADMIN_EMAIL")
            admin_password = settings.initial_admin_password or os.getenv("INITIAL_ADMIN_PASSWORD")

            if admin_email and admin_password:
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
            elif is_production:
                logger.error(
                    "INITIAL_ADMIN_EMAIL e INITIAL_ADMIN_PASSWORD não configurados em produção; conta inicial não criada."
                )
            else:
                owner_admin = Admin(
                    name="Administrador Radar Laguna",
                    email="admin@radarlaguna.local",
                    password_hash=hash_password("Admin123!"),
                    role="owner",
                    is_active=True,
                )
                db.add(owner_admin)
                db.commit()
                db.refresh(owner_admin)
                logger.warning(
                    "Admin inicial 'owner' criado apenas para desenvolvimento local (admin@radarlaguna.local)."
                )

        owner_admin_id = owner_admin.id if owner_admin else None

        _sync_beaches(db)
        _sync_ferry_tariffs(db)
        _sync_routes(db, owner_admin_id)
        _sync_places(db, owner_admin_id)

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
                    reviewed_by_id=owner_admin_id,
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
                    reviewed_by_id=owner_admin_id,
                ),
            ]
            db.add_all(initial_events)
            db.commit()

        if db.query(CityNotice).first() is None:
            logger.info("Populando avisos iniciais...")
            initial_notices = [
                CityNotice(
                    title="Orientações da Travessia da Barra e Fluxo Urbano",
                    message="Horários de maior movimento previstos entre 17h e 19h no embarque da balsa e acessos centrais. Acompanhe os trechos em tempo real.",
                    priority="high",
                    category="traffic",
                    valid_until=now_utc + timedelta(days=14),
                    is_active=True,
                    created_by_id=owner_admin_id,
                ),
                CityNotice(
                    title="Canal de Utilidade Pública e Defesa Civil",
                    message="Em casos de alagamento, ventos fortes ou emergências climáticas, consulte os avisos atualizados e os canais oficiais do município.",
                    priority="normal",
                    category="utility",
                    valid_until=now_utc + timedelta(days=30),
                    is_active=True,
                    created_by_id=owner_admin_id,
                ),
            ]
            db.add_all(initial_notices)
            db.commit()

        legacy_news = (
            db.query(NewsHighlight)
            .filter(NewsHighlight.source_name.ilike("%agora laguna%"))
            .all()
        )
        if legacy_news:
            for item in legacy_news:
                item.source_name = "Boletim Local"
            db.commit()

        if db.query(NewsHighlight).first() is None:
            logger.info("Populando manchetes iniciais de Laguna...")
            initial_news = [
                NewsHighlight(
                    title="Pesca com os botos nos Molhes da Barra segue atraindo visitantes e pesquisadores",
                    summary="Tradição secular reconhecida como patrimônio cultural movimenta o turismo sustentável e a economia pesqueira de Laguna.",
                    source_name="Boletim Local",
                    source_url="https://www.laguna.sc.gov.br",
                    published_at=now_utc - timedelta(hours=3),
                    is_active=True,
                ),
                NewsHighlight(
                    title="Centro Histórico recebe nova agenda de roteiros culturais e visitação guiada",
                    summary="Moradores e turistas podem conferir os horários estendidos do Mercado Público, Casa de Anita e praças da região central.",
                    source_name="Redação Radar Laguna",
                    source_url="https://www.laguna.sc.gov.br",
                    published_at=now_utc - timedelta(hours=8),
                    is_active=True,
                ),
            ]
            db.add_all(initial_news)
            db.commit()

    except Exception as exc:
        db.rollback()
        logger.error(f"Erro ao popular dados iniciais do seed: {exc}")
        raise

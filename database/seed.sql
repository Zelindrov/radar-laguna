-- =============================================================================
-- RADAR LAGUNA - DADOS INICIAIS (SEED SQL)
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 1. PRAIAS DE LAGUNA
-- Perfil oceanográfico e condições de vento para orientação de moradores e turistas
-- -----------------------------------------------------------------------------
INSERT INTO beaches (name, description, sea_profile, sheltered_winds, best_swell_direction, has_lifeguard, has_kiosks, display_order)
VALUES
    (
        'Mar Grosso',
        'Principal praia urbana de Laguna, com calçadão movimentado, hotéis, restaurantes e ampla faixa de areia. Excelente para caminhadas, banho e prática de esportes na orla e próximo aos Molhes da Barra.',
        'Ondas médias, fundo arenoso suave e mar aberto com boa balneabilidade.',
        'Abrigada de vento Nordeste (próximo aos Molhes da Barra)',
        'Leste / Sudeste',
        TRUE,
        TRUE,
        1
    ),
    (
        'Praia do Gi',
        'Extensa praia de mar aberto famosa pela formação rochosa mística da Pedra do Frade. Muito procurada para surf, pesca de arremesso e passeios tranquilos à beira-mar.',
        'Ondas fortes e cavadas, correnteza moderada, fundo arenoso.',
        'Abrigada de vento Sul em trechos protegidos pelas pontas',
        'Leste / Nordeste',
        TRUE,
        TRUE,
        2
    ),
    (
        'Prainha do Farol de Santa Marta',
        'Charmosa enseada aos pés do icônico Farol de Santa Marta. Mar calmo e protegido, muito procurada por famílias e banhistas na vila de pescadores.',
        'Águas calmas a moderadas, enseada abrigada e límpida.',
        'Abrigada de vento Sul e Sudoeste',
        'Leste',
        TRUE,
        TRUE,
        3
    ),
    (
        'Praia do Cardoso',
        'Conhecida mundialmente no cenário do surf pelas ondas gigantes (Big Waves) no inverno e pela tradicional pesca artesanal da tainha. Natureza imponente ao sul do Farol.',
        'Ondas tubulares e pesadas de grande porte, mar aberto e fundo de areia com pedras.',
        'Abrigada de vento Nordeste',
        'Sul / Sudeste',
        TRUE,
        FALSE,
        4
    ),
    (
        'Praia de Itapirubá (Sul)',
        'Praia que divide os municípios de Laguna e Imbituba, com mar calmo e cristalino em sua enseada sul. Ideal para famílias, caminhadas ecológicas e descanso.',
        'Mar calmo na baía protegida, areia compacta e águas límpidas.',
        'Abrigada de vento Nordeste na porção sul',
        'Leste / Sudeste',
        TRUE,
        TRUE,
        5
    )
ON CONFLICT (name) DO NOTHING;

-- -----------------------------------------------------------------------------
-- 2. TARIFAS DA BALSA (TRAVESSIA DA BARRA - LAGUNA / MAGALHÃES)
-- NOTA: Os valores abaixo são ILUSTRATIVOS para inicialização e validação da API.
-- Devem ser conferidos e atualizados pela equipe responsável através do painel /admin.
-- -----------------------------------------------------------------------------
INSERT INTO ferry_tariffs (category, description, price, return_included, is_active, display_order)
VALUES
    (
        'Automóvel / Caminhonete',
        'Veículo de passeio até 5 passageiros ou utilitário leve',
        23.00, -- Valor ilustrativo para conferência no painel administrativo
        FALSE,
        TRUE,
        1
    ),
    (
        'Motocicleta / Ciclomotor',
        'Motos, motonetas e triciclos motorizados',
        6.00, -- Valor ilustrativo para conferência no painel administrativo
        FALSE,
        TRUE,
        2
    ),
    (
        'Bicicleta / Pedestre',
        'Ciclistas e pedestres em travessia individual',
        0.00, -- Isento ou simbólico conforme portaria municipal
        FALSE,
        TRUE,
        3
    ),
    (
        'Caminhão Pequeno / Micro-ônibus',
        'Veículos comerciais de 2 eixos ou vans de passageiros',
        42.00, -- Valor ilustrativo para conferência no painel administrativo
        FALSE,
        TRUE,
        4
    ),
    (
        'Caminhão Médio / Ônibus',
        'Caminhão toco, ônibus rodoviário e veículos pesados',
        65.00, -- Valor ilustrativo para conferência no painel administrativo
        FALSE,
        TRUE,
        5
    );


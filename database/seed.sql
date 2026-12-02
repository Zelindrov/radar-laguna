INSERT INTO beaches (name, description, sea_profile, sheltered_winds, best_swell_direction, has_lifeguard, has_kiosks, display_order)
VALUES
    (
        'Praia do Mar Grosso',
        'Principal praia urbana de Laguna, com calçadão, infraestrutura completa e faixa de areia extensa. Mais protegida no canto dos Molhes em dias de vento Sul ou Sudoeste.',
        'Ondas médias, fundo arenoso suave e boa balneabilidade.',
        'Sul / Sudoeste (canto dos Molhes)',
        'Leste / Sudeste',
        TRUE,
        TRUE,
        1
    ),
    (
        'Praia do Iró',
        'Enseada urbana entre o Mar Grosso e o Gi, emoldurada por costões rochosos que oferecem bom abrigo em diferentes direções de vento.',
        'Mar moderado protegido por costões rochosos.',
        'Norte / Nordeste / Sul',
        'Leste',
        TRUE,
        TRUE,
        2
    ),
    (
        'Praia do Gi',
        'Faixa litorânea extensa conhecida pela formação da Pedra do Frade, muito procurada para surf e caminhadas. O canto sul próximo ao morro protege de ventos de Sul e Sudoeste.',
        'Ondas fortes e cavadas em mar aberto, com canto sul mais abrigado.',
        'Sul / Sudoeste (canto sul junto ao morro)',
        'Leste / Nordeste',
        TRUE,
        TRUE,
        3
    ),
    (
        'Praia do Sol',
        'Praia ampla na região norte de Laguna com mar aberto e ondas fortes; exposta aos ventos de Nordeste e Leste, com leve abrigo ao sul próximo aos morros.',
        'Mar aberto com ondas fortes e correntes variáveis.',
        'Sul (leve abrigo próximo aos morros)',
        'Leste / Sudeste',
        TRUE,
        TRUE,
        4
    ),
    (
        'Praia de Itapirubá (Lado Sul / Laguna)',
        'Enseada serena na divisa norte do município, com canto sul abrigado pelo morro contra ventos de Sul e Sudoeste, ideal para famílias.',
        'Mar calmo na enseada sul protegida pelo morro.',
        'Sul / Sudoeste (canto sul junto ao morro)',
        'Leste / Sudeste',
        TRUE,
        TRUE,
        5
    ),
    (
        'Praia da Tereza',
        'Enseada reservada entre morros após a travessia da balsa, com paisagem preservada e excelente proteção contra ventos de Sul e Sudoeste.',
        'Águas tranquilas a moderadas em enseada cercada por morros.',
        'Sul / Sudoeste',
        'Leste / Nordeste',
        FALSE,
        FALSE,
        6
    ),
    (
        'Praia do Tamborete',
        'Pequena enseada próxima à Ponta da Barra e à Praia da Tereza, bastante protegida contra ventos de Sul, Sudoeste e Oeste.',
        'Enseada abrigada de águas calmas e acesso rústico.',
        'Sul / Sudoeste / Oeste',
        'Leste',
        FALSE,
        FALSE,
        7
    ),
    (
        'Praia da Galheta',
        'Enseada preservada na região do Cabo de Santa Marta cercada por dunas e costões, protegida de ventos de Norte, Noroeste ou Sul conforme o canto.',
        'Mar limpo em baía natural com formações rochosas.',
        'Norte / Noroeste / Sul (conforme o canto)',
        'Leste / Sudeste',
        FALSE,
        FALSE,
        8
    ),
    (
        'Prainha do Farol (Cabo de Santa Marta)',
        'Enseada clássica aos pés do Farol de Santa Marta, muito abrigada de ventos de Norte e Nordeste, procurada por famílias e pescadores.',
        'Águas calmas a moderadas e fundo arenoso limpo.',
        'Norte / Nordeste',
        'Leste / Sul',
        TRUE,
        TRUE,
        9
    ),
    (
        'Praia Grande do Farol (Cabo de Santa Marta)',
        'Praia de mar aberto referência para o surf no Cabo de Santa Marta, com proteção parcial no canto sul contra ventos de Sul e Sudoeste.',
        'Ondas consistentes de mar aberto e ampla faixa de areia.',
        'Sul / Sudoeste (proteção parcial no canto sul)',
        'Leste / Sudeste',
        TRUE,
        TRUE,
        10
    ),
    (
        'Praia do Cardoso',
        'Ao sul do Farol de Santa Marta, famosa pelas ondas pesadas de inverno e pela pesca da tainha; o canto norte oferece abrigo contra ventos de Nordeste e Norte.',
        'Ondas grandes e fortes de mar aberto com fundo misto.',
        'Norte / Nordeste (canto norte)',
        'Sul / Sudeste',
        TRUE,
        FALSE,
        11
    ),
    (
        'Praia da Cigana',
        'Enseada tranquila próxima ao acesso do Camacho e do Farol, com boa proteção contra ventos de Sul e Sudoeste.',
        'Ondas moderadas e águas claras em enseada acolhedora.',
        'Sul / Sudoeste',
        'Leste / Nordeste',
        TRUE,
        TRUE,
        12
    ),
    (
        'Praia de Santa Marta Pequena',
        'Enseada acolhedora na região da ilha do Farol, protegida contra ventos predominantes de Norte e Nordeste.',
        'Mar calmo a moderado em ambiente reservado.',
        'Norte / Nordeste',
        'Leste / Sudeste',
        FALSE,
        FALSE,
        13
    ),
    (
        'Praia do Camacho (Trecho Laguna)',
        'Faixa costeira aberta junto à barra do Camacho ao sul do município, ideal para pesca artesanal e longas caminhadas na orla.',
        'Mar aberto e faixa de areia contínua exposta à ondulação.',
        'Exposta (mar aberto)',
        'Leste / Sudeste',
        FALSE,
        FALSE,
        14
    )
ON CONFLICT (name) DO NOTHING;

INSERT INTO ferry_tariffs (category, description, price, resident_price, return_included, is_active, display_order)
VALUES
    ('Passageiros / Pedestres', 'Travessia individual realizada a pé (por passageiro).', 0.00, 0.00, FALSE, TRUE, 1),
    ('Automóvel / Caminhonete / Van', 'Veículos de passeio, picapes leves e vans de passageiros até 2 eixos (por travessia).', 26.00, 14.50, FALSE, TRUE, 2),
    ('Caminhão Pequeno / Micro-ônibus', 'Veículos utilitários de carga leve, caminhões 3/4 (VUC) e micro-ônibus (por travessia).', 35.50, NULL, FALSE, TRUE, 3),
    ('Caminhão Toco', 'Caminhão semipesado de 2 eixos simples, sem eixo auxiliar (por travessia).', 59.50, NULL, FALSE, TRUE, 4),
    ('Caminhão Trucado', 'Caminhão pesado de 3 eixos com eixo duplo traseiro (truck) (por travessia).', 83.50, NULL, FALSE, TRUE, 5),
    ('Veículo Carga Perigosa', 'Caminhões transportando produtos inflamáveis, químicos ou cargas especiais regulamentadas (por travessia).', 101.00, NULL, FALSE, TRUE, 6),
    ('Ônibus Turismo', 'Ônibus rodoviários e de fretamento turístico (por travessia).', 83.50, NULL, FALSE, TRUE, 7),
    ('Ônibus Linha', 'Ônibus do transporte coletivo regular de passageiros (por travessia).', 43.00, NULL, FALSE, TRUE, 8),
    ('Motocicleta', 'Motos, motonetas, ciclomotores e triciclos motorizados (por travessia).', 5.00, 4.00, FALSE, TRUE, 9),
    ('Bicicleta', 'Ciclistas realizando a travessia com bicicleta (por travessia).', 3.00, NULL, FALSE, TRUE, 10),
    ('Carroça', 'Veículos de tração animal (por travessia).', 5.50, NULL, FALSE, TRUE, 11),
    ('Animais', 'Travessia de animais de grande porte conduzidos (ex.: equinos e bovinos, por unidade).', 4.50, NULL, FALSE, TRUE, 12),
    ('Automóvel com Reboque', 'Carro ou caminhonete acoplado a carretinha, barco ou reboque leve (por travessia).', 37.50, 25.00, FALSE, TRUE, 13),
    ('Jamanta', 'Carretas, bitrens e combinações articuladas de carga pesada acima de 3 eixos (por travessia).', 101.00, NULL, FALSE, TRUE, 14);

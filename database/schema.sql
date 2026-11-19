-- =============================================================================
-- RADAR LAGUNA - SCHEMA DO BANCO DE DADOS (PostgreSQL / Supabase / Neon)
-- Compatível com SQLAlchemy 2.0 e migrações locais SQLite
-- =============================================================================

-- 1. TABELA DE ADMINISTRADORES E COLABORADORES
CREATE TABLE IF NOT EXISTS admins (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL DEFAULT 'partner_editor' CHECK (role IN ('owner', 'partner_editor')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_admins_email ON admins (email);

-- 2. TABELA DE EVENTOS (Shows, Festivais, Cultura, Gastronomia)
CREATE TABLE IF NOT EXISTS events (
    id SERIAL PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    category VARCHAR(50),
    location_name VARCHAR(200) NOT NULL,
    address VARCHAR(255),
    start_date TIMESTAMP WITH TIME ZONE NOT NULL,
    end_date TIMESTAMP WITH TIME ZONE,
    ticket_info VARCHAR(100),
    image_url VARCHAR(500),
    source_url VARCHAR(500),
    status VARCHAR(20) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected')),
    submitter_name VARCHAR(100),
    submitter_contact VARCHAR(150), -- Dados de contato mantidos privados
    reviewed_by_id INTEGER REFERENCES admins (id) ON DELETE SET NULL,
    review_notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_events_status_date ON events (status, start_date);
CREATE INDEX IF NOT EXISTS idx_events_category ON events (category);

-- 3. TABELA DE LUGARES / GUIA LOCAL (Comércio, Gastronomia, Pontos Turísticos)
CREATE TABLE IF NOT EXISTS places (
    id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    category VARCHAR(50) NOT NULL,
    description TEXT,
    neighborhood VARCHAR(100) NOT NULL,
    address VARCHAR(255),
    phone VARCHAR(50),
    instagram VARCHAR(100),
    website_url VARCHAR(500),
    image_url VARCHAR(500),
    likes_count INTEGER NOT NULL DEFAULT 0 CHECK (likes_count >= 0),
    status VARCHAR(20) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected')),
    submitter_name VARCHAR(100),
    submitter_contact VARCHAR(150), -- Dados de contato mantidos privados
    reviewed_by_id INTEGER REFERENCES admins (id) ON DELETE SET NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_places_status_category ON places (status, category);
CREATE INDEX IF NOT EXISTS idx_places_neighborhood ON places (neighborhood);

-- 4. TABELA DE TARIFAS DA BALSA (Balsa de Laguna - Travessia da Barra / Magalhães)
CREATE TABLE IF NOT EXISTS ferry_tariffs (
    id SERIAL PRIMARY KEY,
    category VARCHAR(100) NOT NULL,
    description VARCHAR(255),
    price NUMERIC(10, 2) NOT NULL CHECK (price >= 0),
    return_included BOOLEAN NOT NULL DEFAULT FALSE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    display_order INTEGER NOT NULL DEFAULT 0,
    updated_by_id INTEGER REFERENCES admins (id) ON DELETE SET NULL,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_ferry_tariffs_active ON ferry_tariffs (is_active, display_order);

-- 5. TABELA DE REPORTES DA BALSA (Tempo de espera, fila e status de operação por sentido)
CREATE TABLE IF NOT EXISTS ferry_reports (
    id SERIAL PRIMARY KEY,
    direction VARCHAR(50) NOT NULL DEFAULT 'center_to_barra' CHECK (direction IN ('center_to_barra', 'barra_to_center')),
    status VARCHAR(50) NOT NULL,
    wait_time_minutes INTEGER,
    notes TEXT,
    source VARCHAR(50) NOT NULL DEFAULT 'community' CHECK (source IN ('official', 'community', 'admin')),
    reported_by_id INTEGER REFERENCES admins (id) ON DELETE SET NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_ferry_reports_direction ON ferry_reports (direction, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_ferry_reports_created ON ferry_reports (created_at DESC);

-- 6. TABELA DE PRAIAS DE LAGUNA (Perfil de mar, ventos abrigados e infraestrutura)
CREATE TABLE IF NOT EXISTS beaches (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    description TEXT,
    sea_profile VARCHAR(150),
    sheltered_winds VARCHAR(150),
    best_swell_direction VARCHAR(100),
    has_lifeguard BOOLEAN NOT NULL DEFAULT TRUE,
    has_kiosks BOOLEAN NOT NULL DEFAULT TRUE,
    image_url VARCHAR(500),
    display_order INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_beaches_display_order ON beaches (display_order);

-- 7. TABELA DE AVISOS DA CIDADE (Defesa Civil, Trânsito, Obras e Utilidade Pública)
CREATE TABLE IF NOT EXISTS city_notices (
    id SERIAL PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    message TEXT NOT NULL,
    priority VARCHAR(20) NOT NULL DEFAULT 'normal' CHECK (priority IN ('low', 'normal', 'high', 'urgent')),
    category VARCHAR(50),
    valid_until TIMESTAMP WITH TIME ZONE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_by_id INTEGER REFERENCES admins (id) ON DELETE SET NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_city_notices_active ON city_notices (is_active, valid_until);

-- 8. TABELA DE DESTAQUES DE NOTÍCIAS (Manchetes externas, ex: Agora Laguna)
CREATE TABLE IF NOT EXISTS news_highlights (
    id SERIAL PRIMARY KEY,
    title VARCHAR(250) NOT NULL,
    summary TEXT,
    source_name VARCHAR(100) NOT NULL DEFAULT 'Agora Laguna',
    source_url VARCHAR(500) NOT NULL,
    image_url VARCHAR(500),
    published_at TIMESTAMP WITH TIME ZONE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_news_highlights_pub ON news_highlights (is_active, published_at DESC);

-- 9. TABELA DE TRECHOS MONITORADOS (Balsa e Trânsito Urbano Dinâmico)
CREATE TABLE IF NOT EXISTS monitored_routes (
    id SERIAL PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    subtitle VARCHAR(180),
    category VARCHAR(50) NOT NULL DEFAULT 'balsa',
    display_order INTEGER NOT NULL DEFAULT 0,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_by_id INTEGER REFERENCES admins (id) ON DELETE SET NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_monitored_routes_active ON monitored_routes (is_active, display_order);

-- 10. TABELA DE RELATOS DOS TRECHOS MONITORADOS
CREATE TABLE IF NOT EXISTS route_reports (
    id SERIAL PRIMARY KEY,
    route_id INTEGER NOT NULL REFERENCES monitored_routes (id) ON DELETE CASCADE,
    queue_status VARCHAR(20) NOT NULL CHECK (queue_status IN ('free', 'moderate', 'heavy')),
    comment TEXT,
    reported_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_route_reports_route_time ON route_reports (route_id, reported_at DESC);

-- 11. TABELA DE VISITAS DO PORTAL (Métricas e Audiência)
CREATE TABLE IF NOT EXISTS site_visits (
    id SERIAL PRIMARY KEY,
    visitor_id VARCHAR(100) NOT NULL,
    path VARCHAR(255) NOT NULL DEFAULT '/',
    visited_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_site_visits_visited_at ON site_visits (visited_at DESC);
CREATE INDEX IF NOT EXISTS idx_site_visits_visitor ON site_visits (visitor_id, visited_at DESC);

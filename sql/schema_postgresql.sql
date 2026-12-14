-- Физическая модель данных для автоматизации производства игровых трейлеров
-- Целевая СУБД: PostgreSQL 16 (3НФ)

CREATE TABLE client (
    client_id      INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    company_name   VARCHAR(150) NOT NULL,
    contact_person VARCHAR(120) NOT NULL,
    email          VARCHAR(150) NOT NULL UNIQUE,
    inn            VARCHAR(12)  NOT NULL UNIQUE
        CHECK (LENGTH(inn) IN (10, 12))
);

CREATE TABLE team_member (
    member_id  INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name  VARCHAR(120) NOT NULL,
    role_name  VARCHAR(80)  NOT NULL,
    email      VARCHAR(150) NOT NULL UNIQUE
);

CREATE TABLE game_project (
    game_id       INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    client_id     INT NOT NULL REFERENCES client(client_id) ON DELETE RESTRICT,
    title         VARCHAR(150) NOT NULL,
    genre         VARCHAR(80)  NOT NULL,
    release_date  DATE         NOT NULL,
    build_version VARCHAR(40)  NOT NULL
);

CREATE TABLE trailer_order (
    trailer_id          INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    game_id             INT NOT NULL REFERENCES game_project(game_id) ON DELETE RESTRICT,
    producer_id         INT NOT NULL REFERENCES team_member(member_id) ON DELETE RESTRICT,
    trailer_type        VARCHAR(30) NOT NULL
        CHECK (trailer_type IN ('TEASER', 'CINEMATIC', 'GAMEPLAY', 'COMBINED', 'DLC')),
    target_duration_sec SMALLINT NOT NULL CHECK (target_duration_sec > 0),
    budget_rub          NUMERIC(12, 2) NOT NULL CHECK (budget_rub > 0),
    deadline_date       DATE NOT NULL,
    status              VARCHAR(20) NOT NULL DEFAULT 'IN_PROGRESS'
        CHECK (status IN ('NEW', 'IN_PROGRESS', 'QA', 'APPROVED', 'PUBLISHED'))
);

CREATE TABLE approval_gate (
    gate_id         INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    trailer_id      INT NOT NULL REFERENCES trailer_order(trailer_id) ON DELETE CASCADE,
    reviewer_id     INT NOT NULL REFERENCES team_member(member_id) ON DELETE RESTRICT,
    gate_number     SMALLINT NOT NULL CHECK (gate_number BETWEEN 1 AND 5),
    gate_name       VARCHAR(80) NOT NULL,
    planned_date    DATE NOT NULL,
    actual_date     DATE,
    revision_count  SMALLINT NOT NULL DEFAULT 0 CHECK (revision_count >= 0),
    decision_status VARCHAR(20) NOT NULL DEFAULT 'PENDING'
        CHECK (decision_status IN ('PENDING', 'IN_PROGRESS', 'APPROVED', 'REJECTED')),
    CONSTRAINT uq_trailer_gate UNIQUE (trailer_id, gate_number)
);

CREATE TABLE platform_profile (
    platform_id      INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    platform_name    VARCHAR(50) NOT NULL UNIQUE,
    min_width        INT NOT NULL CHECK (min_width > 0),
    min_height       INT NOT NULL CHECK (min_height > 0),
    allowed_fps      VARCHAR(30) NOT NULL,
    min_bitrate_kbps INT NOT NULL CHECK (min_bitrate_kbps > 0),
    video_codecs     VARCHAR(60) NOT NULL,
    audio_codecs     VARCHAR(40) NOT NULL,
    min_lufs         NUMERIC(4, 1) NOT NULL,
    max_lufs         NUMERIC(4, 1) NOT NULL,
    max_true_peak_db NUMERIC(4, 1) NOT NULL CHECK (max_true_peak_db <= 0.0),
    max_duration_sec INT NOT NULL CHECK (max_duration_sec > 0),
    CHECK (min_lufs < max_lufs)
);

CREATE TABLE video_artifact (
    artifact_id   INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    trailer_id    INT NOT NULL REFERENCES trailer_order(trailer_id) ON DELETE CASCADE,
    platform_id   INT NOT NULL REFERENCES platform_profile(platform_id) ON DELETE RESTRICT,
    artifact_type VARCHAR(30) NOT NULL
        CHECK (artifact_type IN ('MASTER', 'PLATFORM_CUT', 'CLEAN_FEED', 'VERTICAL_9X16')),
    file_path     VARCHAR(255) NOT NULL,
    width         INT NOT NULL CHECK (width > 0),
    height        INT NOT NULL CHECK (height > 0),
    fps           SMALLINT NOT NULL CHECK (fps > 0),
    bitrate_kbps  INT NOT NULL CHECK (bitrate_kbps > 0),
    video_codec   VARCHAR(20) NOT NULL,
    audio_codec   VARCHAR(20) NOT NULL,
    lufs          NUMERIC(4, 1) NOT NULL,
    true_peak_db  NUMERIC(4, 1) NOT NULL,
    duration_sec  INT NOT NULL CHECK (duration_sec > 0),
    qa_passed     BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX idx_game_client ON game_project(client_id);
CREATE INDEX idx_order_deadline ON trailer_order(deadline_date, status);
CREATE INDEX idx_gate_trailer_status ON approval_gate(trailer_id, decision_status);
CREATE INDEX idx_artifact_trailer_qa ON video_artifact(trailer_id, qa_passed);

-- Тестовое наполнение справочников и оперативных таблиц
INSERT INTO client (company_name, contact_person, email, inn) VALUES
('ООО «КиберФронтир Студио»', 'Иванов А.С.', 'ivanov@cyberfrontier.ru', '7701234567'),
('ООО «Нордик Геймс»', 'Петрова Е.В.', 'petrova@nordicgames.ru', '7809876543');

INSERT INTO team_member (full_name, role_name, email) VALUES
('Смирнов Д.А.', 'Продюсер ролика', 'smirnov@trailerlab.ru'),
('Кузнецова О.И.', 'Режиссёр монтажа', 'kuznetsova@trailerlab.ru'),
('Волков М.П.', 'QA-инженер', 'volkov@trailerlab.ru');

INSERT INTO game_project (client_id, title, genre, release_date, build_version) VALUES
(1, 'Cyber Frontier', 'Action RPG', '2026-11-15', 'v0.9.4-rc2'),
(2, 'Nordic Echoes', 'Adventure', '2026-12-10', 'v0.8.1-beta');

INSERT INTO trailer_order (game_id, producer_id, trailer_type, target_duration_sec, budget_rub, deadline_date, status) VALUES
(1, 1, 'GAMEPLAY', 95, 450000.00, '2026-10-25', 'IN_PROGRESS'),
(2, 1, 'TEASER', 45, 280000.00, '2026-11-05', 'IN_PROGRESS');

INSERT INTO approval_gate (trailer_id, reviewer_id, gate_number, gate_name, planned_date, actual_date, revision_count, decision_status) VALUES
(1, 1, 1, 'ТС №1 Концепция и смета', '2026-10-02', '2026-10-02', 0, 'APPROVED'),
(1, 1, 2, 'ТС №2 Сценарий и раскадровка', '2026-10-08', '2026-10-09', 1, 'APPROVED'),
(1, 2, 3, 'ТС №3 Черновой монтаж (Rough Cut)', '2026-10-15', NULL, 2, 'IN_PROGRESS'),
(1, 2, 4, 'ТС №4 Чистовой монтаж (Fine Cut)', '2026-10-21', NULL, 0, 'PENDING'),
(1, 3, 5, 'ТС №5 Финальная приёмка', '2026-10-24', NULL, 0, 'PENDING');

INSERT INTO platform_profile (platform_name, min_width, min_height, allowed_fps, min_bitrate_kbps, video_codecs, audio_codecs, min_lufs, max_lufs, max_true_peak_db, max_duration_sec) VALUES
('Steam', 1920, 1080, '30,60', 5000, 'H.264,H.265', 'AAC', -16.0, -14.0, -1.0, 180),
('VK Play', 1920, 1080, '30,60', 8000, 'H.264,H.265', 'AAC', -16.0, -14.0, -1.0, 300),
('Social_9x16', 1080, 1920, '30,60', 5000, 'H.264', 'AAC', -16.0, -14.0, -1.0, 30);

INSERT INTO video_artifact (trailer_id, platform_id, artifact_type, file_path, width, height, fps, bitrate_kbps, video_codec, audio_codec, lufs, true_peak_db, duration_sec, qa_passed) VALUES
(1, 1, 'PLATFORM_CUT', 'assets/tr01_steam_1080p60.mp4', 1920, 1080, 60, 12000, 'H.264', 'AAC', -14.5, -1.2, 95, TRUE),
(1, 2, 'PLATFORM_CUT', 'assets/tr01_vkplay_draft.mp4', 1280, 720, 25, 4200, 'H.264', 'AAC', -11.0, -0.3, 110, FALSE),
(2, 3, 'VERTICAL_9X16', 'assets/tr02_shorts_9x16.mp4', 1080, 1920, 30, 6500, 'H.264', 'AAC', -15.0, -1.5, 28, TRUE);

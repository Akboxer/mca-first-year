-- ============================================================
--  EduReach Institute — FAQ System
--  Database Schema
--  MySQL 8.0+
-- ============================================================

CREATE DATABASE IF NOT EXISTS edureach_faq
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE edureach_faq;

-- ────────────────────────────────────────────────────────────
--  ADMINS
-- ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS admins (
    id            INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    name          VARCHAR(120)        NOT NULL,
    email         VARCHAR(180)        NOT NULL UNIQUE,
    password_hash VARCHAR(255)        NOT NULL,        -- bcrypt
    role          ENUM('super','admin') DEFAULT 'admin',
    is_active     TINYINT(1)          DEFAULT 1,
    created_at    DATETIME            DEFAULT CURRENT_TIMESTAMP,
    updated_at    DATETIME            DEFAULT CURRENT_TIMESTAMP
                                      ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ────────────────────────────────────────────────────────────
--  CATEGORIES
-- ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS categories (
    id          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(120)  NOT NULL,
    slug        VARCHAR(120)  NOT NULL UNIQUE,          -- e.g. "admissions"
    icon        VARCHAR(10)   DEFAULT '📋',
    sort_order  INT UNSIGNED  DEFAULT 0,
    is_active   TINYINT(1)    DEFAULT 1,
    created_at  DATETIME      DEFAULT CURRENT_TIMESTAMP,
    updated_at  DATETIME      DEFAULT CURRENT_TIMESTAMP
                              ON UPDATE CURRENT_TIMESTAMP,
    created_by  INT UNSIGNED,
    FOREIGN KEY (created_by) REFERENCES admins(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- ────────────────────────────────────────────────────────────
--  QUESTIONS & ANSWERS
-- ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS qa_pairs (
    id            INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    category_id   INT UNSIGNED  NOT NULL,
    question      TEXT          NOT NULL,
    answer        LONGTEXT      NOT NULL,
    tags          VARCHAR(255)  DEFAULT NULL,           -- comma-separated
    status        ENUM('live','draft') DEFAULT 'live',
    view_count    INT UNSIGNED  DEFAULT 0,
    helpful_yes   INT UNSIGNED  DEFAULT 0,
    helpful_no    INT UNSIGNED  DEFAULT 0,
    sort_order    INT UNSIGNED  DEFAULT 0,
    created_at    DATETIME      DEFAULT CURRENT_TIMESTAMP,
    updated_at    DATETIME      DEFAULT CURRENT_TIMESTAMP
                                ON UPDATE CURRENT_TIMESTAMP,
    created_by    INT UNSIGNED,
    updated_by    INT UNSIGNED,
    FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE CASCADE,
    FOREIGN KEY (created_by)  REFERENCES admins(id) ON DELETE SET NULL,
    FOREIGN KEY (updated_by)  REFERENCES admins(id) ON DELETE SET NULL,
    FULLTEXT INDEX ft_qa (question, answer)
) ENGINE=InnoDB;

-- ────────────────────────────────────────────────────────────
--  PENDING / "OTHER" QUERIES  (submitted by users)
-- ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS pending_queries (
    id              INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    student_name    VARCHAR(120)  NOT NULL,
    contact         VARCHAR(120)  NOT NULL,             -- phone or email
    category_hint   VARCHAR(120)  DEFAULT NULL,         -- what user typed
    query_text      TEXT          NOT NULL,
    status          ENUM('new','in_review','responded','dismissed','converted')
                                  DEFAULT 'new',
    priority        ENUM('low','medium','high')  DEFAULT 'medium',
    converted_qa_id INT UNSIGNED  DEFAULT NULL,         -- filled if converted
    admin_note      TEXT          DEFAULT NULL,
    submitted_at    DATETIME      DEFAULT CURRENT_TIMESTAMP,
    resolved_at     DATETIME      DEFAULT NULL,
    resolved_by     INT UNSIGNED  DEFAULT NULL,
    ip_address      VARCHAR(45)   DEFAULT NULL,
    FOREIGN KEY (converted_qa_id) REFERENCES qa_pairs(id) ON DELETE SET NULL,
    FOREIGN KEY (resolved_by)     REFERENCES admins(id)   ON DELETE SET NULL
) ENGINE=InnoDB;

-- ────────────────────────────────────────────────────────────
--  FEEDBACK LOG  (helpful / not helpful per Q&A)
-- ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS feedback_log (
    id          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    qa_id       INT UNSIGNED  NOT NULL,
    is_helpful  TINYINT(1)    NOT NULL,   -- 1 = yes, 0 = no
    ip_address  VARCHAR(45)   DEFAULT NULL,
    logged_at   DATETIME      DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (qa_id) REFERENCES qa_pairs(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ────────────────────────────────────────────────────────────
--  QUERY LOG  (analytics — every time a Q is viewed)
-- ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS query_log (
    id          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    qa_id       INT UNSIGNED  NOT NULL,
    ip_address  VARCHAR(45)   DEFAULT NULL,
    viewed_at   DATETIME      DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (qa_id) REFERENCES qa_pairs(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ────────────────────────────────────────────────────────────
--  ADMIN SESSION TOKENS  (simple token-based auth)
-- ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS admin_sessions (
    id          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    admin_id    INT UNSIGNED  NOT NULL,
    token       VARCHAR(64)   NOT NULL UNIQUE,
    expires_at  DATETIME      NOT NULL,
    created_at  DATETIME      DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (admin_id) REFERENCES admins(id) ON DELETE CASCADE
) ENGINE=InnoDB;

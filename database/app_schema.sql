BEGIN;

-- =========================================
-- VERIFY TARGET DATABASE
-- =========================================

DO $$
BEGIN

    IF current_database() <> 'querymind_app_db' THEN

        RAISE EXCEPTION
            'Incorrect database. Connect to querymind_app_db.';

    END IF;

END $$;


-- =========================================
-- APPLICATION SCHEMA
-- =========================================

CREATE SCHEMA app_data
AUTHORIZATION postgres;


-- Remove unnecessary public schema access.

REVOKE ALL ON SCHEMA public FROM PUBLIC;

REVOKE ALL ON SCHEMA app_data FROM PUBLIC;


-- =========================================
-- USERS TABLE
-- =========================================

CREATE TABLE app_data.users (

    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    full_name VARCHAR(100) NOT NULL,

    email VARCHAR(254) NOT NULL UNIQUE,

    password_hash TEXT NOT NULL,

    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT valid_full_name
        CHECK (LENGTH(TRIM(full_name)) > 0),

    CONSTRAINT normalized_email
        CHECK (
            email = LOWER(TRIM(email))
            AND LENGTH(email) > 0
        ),

    CONSTRAINT valid_password_hash
        CHECK (LENGTH(password_hash) > 0)

);


-- =========================================
-- AUTHENTICATION SESSIONS
-- =========================================

CREATE TABLE app_data.sessions (

    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    user_id UUID NOT NULL,

    token_hash VARCHAR(64) NOT NULL UNIQUE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    expires_at TIMESTAMPTZ NOT NULL,

    revoked_at TIMESTAMPTZ,

    CONSTRAINT session_user_fk

        FOREIGN KEY (user_id)

        REFERENCES app_data.users(id)

        ON DELETE CASCADE,

    CONSTRAINT valid_session_expiration

        CHECK (expires_at > created_at),

    CONSTRAINT valid_token_hash

        CHECK (token_hash ~ '^[a-f0-9]{64}$')

);


-- =========================================
-- SESSION INDEXES
-- =========================================

CREATE INDEX idx_sessions_user_id

ON app_data.sessions(user_id);


CREATE INDEX idx_sessions_expires_at

ON app_data.sessions(expires_at);


-- =========================================
-- APPLICATION ROLE PERMISSIONS
-- =========================================

GRANT USAGE

ON SCHEMA app_data

TO querymind_app_user;


GRANT SELECT, INSERT, UPDATE

ON TABLE app_data.users

TO querymind_app_user;


GRANT SELECT, INSERT, UPDATE, DELETE

ON TABLE app_data.sessions

TO querymind_app_user;


-- =========================================
-- RESTRICT AI READER ACCESS
-- =========================================

REVOKE ALL

ON SCHEMA app_data

FROM querymind_reader;


REVOKE ALL

ON ALL TABLES IN SCHEMA app_data

FROM querymind_reader;


COMMIT;
BEGIN;

DO $$
BEGIN
    IF current_database() <> 'querymind_app_db' THEN
        RAISE EXCEPTION
            'Migration must run on querymind_app_db';
    END IF;
END
$$;

ALTER TABLE app_data.users
ADD COLUMN role VARCHAR(16) NOT NULL DEFAULT 'user'
CHECK (role IN ('user', 'admin'));


-- Prevent the application role from assigning admin privileges.

REVOKE INSERT, UPDATE
ON app_data.users
FROM querymind_app_user;

GRANT INSERT (
    id,
    full_name,
    email,
    password_hash,
    is_active,
    created_at,
    updated_at,
    email_verified_at
)
ON app_data.users
TO querymind_app_user;

GRANT UPDATE (
    full_name,
    email,
    password_hash,
    is_active,
    updated_at,
    email_verified_at
)
ON app_data.users
TO querymind_app_user;


-- Security audit events.

CREATE TABLE app_data.audit_events (

    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    actor_user_id UUID,

    target_user_id UUID,

    event_type VARCHAR(64) NOT NULL,

    created_at TIMESTAMPTZ NOT NULL
        DEFAULT statement_timestamp()

);

CREATE INDEX idx_audit_events_created
ON app_data.audit_events(created_at DESC);

CREATE INDEX idx_audit_events_target
ON app_data.audit_events(target_user_id);

REVOKE ALL PRIVILEGES
ON app_data.audit_events
FROM PUBLIC, querymind_reader;

GRANT SELECT, INSERT
ON app_data.audit_events
TO querymind_app_user;


-- Account lifecycle audit events.

CREATE FUNCTION app_data.audit_user_lifecycle()
RETURNS TRIGGER

LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog

AS $$

BEGIN

    IF TG_OP = 'INSERT' THEN

        INSERT INTO app_data.audit_events (
            target_user_id,
            event_type
        )
        VALUES (
            NEW.id,
            'account_registered'
        );

        RETURN NEW;

    END IF;

    IF OLD.email_verified_at IS NULL
       AND NEW.email_verified_at IS NOT NULL THEN

        INSERT INTO app_data.audit_events (
            target_user_id,
            event_type
        )
        VALUES (
            NEW.id,
            'email_verified'
        );

    END IF;

    IF OLD.password_hash IS DISTINCT FROM
       NEW.password_hash THEN

        INSERT INTO app_data.audit_events (
            target_user_id,
            event_type
        )
        VALUES (
            NEW.id,
            'password_changed'
        );

    END IF;

    IF OLD.role IS DISTINCT FROM NEW.role THEN

        INSERT INTO app_data.audit_events (
            target_user_id,
            event_type
        )
        VALUES (
            NEW.id,
            'account_role_changed'
        );

    END IF;

    RETURN NEW;

END;

$$;


CREATE TRIGGER trg_audit_user_lifecycle

AFTER INSERT OR UPDATE

ON app_data.users

FOR EACH ROW

EXECUTE FUNCTION app_data.audit_user_lifecycle();


-- Session lifecycle audit events.

CREATE FUNCTION app_data.audit_session_lifecycle()
RETURNS TRIGGER

LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog

AS $$

BEGIN

    IF TG_OP = 'INSERT' THEN

        INSERT INTO app_data.audit_events (
            target_user_id,
            event_type
        )
        VALUES (
            NEW.user_id,
            'session_created'
        );

    ELSIF OLD.revoked_at IS NULL
          AND NEW.revoked_at IS NOT NULL THEN

        INSERT INTO app_data.audit_events (
            target_user_id,
            event_type
        )
        VALUES (
            NEW.user_id,
            'session_revoked'
        );

    END IF;

    RETURN NEW;

END;

$$;


CREATE TRIGGER trg_audit_session_lifecycle

AFTER INSERT OR UPDATE

ON app_data.sessions

FOR EACH ROW

EXECUTE FUNCTION app_data.audit_session_lifecycle();


REVOKE ALL
ON FUNCTION app_data.audit_user_lifecycle()
FROM PUBLIC;

REVOKE ALL
ON FUNCTION app_data.audit_session_lifecycle()
FROM PUBLIC;

COMMIT;
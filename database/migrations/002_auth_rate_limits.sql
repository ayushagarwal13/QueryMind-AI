BEGIN;

DO $$
BEGIN

    IF current_database() <> 'querymind_app_db' THEN

        RAISE EXCEPTION
            'Migration must run on querymind_app_db';

    END IF;

END
$$;


CREATE TABLE app_data.auth_rate_limits (

    scope VARCHAR(64) NOT NULL,

    subject_hash VARCHAR(64) NOT NULL,

    request_count INTEGER NOT NULL DEFAULT 1,

    window_started_at TIMESTAMPTZ NOT NULL,

    expires_at TIMESTAMPTZ NOT NULL,

    PRIMARY KEY (
        scope,
        subject_hash
    ),

    CONSTRAINT chk_rate_limit_subject

        CHECK (
            subject_hash ~ '^[a-f0-9]{64}$'
        ),

    CONSTRAINT chk_rate_limit_count

        CHECK (
            request_count > 0
        ),

    CONSTRAINT chk_rate_limit_expiry

        CHECK (
            expires_at > window_started_at
        )

);


CREATE INDEX idx_auth_rate_limits_expiry

ON app_data.auth_rate_limits(expires_at);


REVOKE ALL PRIVILEGES

ON TABLE app_data.auth_rate_limits

FROM PUBLIC;


REVOKE ALL PRIVILEGES

ON TABLE app_data.auth_rate_limits

FROM querymind_reader;


GRANT SELECT, INSERT, UPDATE

ON TABLE app_data.auth_rate_limits

TO querymind_app_user;


COMMIT;
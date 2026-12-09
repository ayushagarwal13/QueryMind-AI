BEGIN;

DO $$
BEGIN
    IF current_database() <> 'querymind_app_db' THEN
        RAISE EXCEPTION
            'Migration must run on querymind_app_db';
    END IF;
END
$$;

CREATE TABLE app_data.query_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    user_id UUID NOT NULL
        REFERENCES app_data.users(id)
        ON DELETE CASCADE,

    payload JSONB NOT NULL,

    is_saved BOOLEAN NOT NULL DEFAULT FALSE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_query_history_object
        CHECK (jsonb_typeof(payload) = 'object'),

    CONSTRAINT chk_query_history_size
        CHECK (octet_length(payload::text) <= 524288)
);

CREATE INDEX idx_query_history_user_created
ON app_data.query_history (
    user_id,
    created_at DESC,
    id DESC
);

CREATE INDEX idx_query_history_saved
ON app_data.query_history (
    user_id,
    is_saved,
    created_at DESC
);

REVOKE ALL PRIVILEGES
ON TABLE app_data.query_history
FROM PUBLIC, querymind_reader;

GRANT SELECT, INSERT, UPDATE, DELETE
ON TABLE app_data.query_history
TO querymind_app_user;

COMMIT;
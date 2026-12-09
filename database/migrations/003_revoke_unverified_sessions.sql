BEGIN;

DO $$
BEGIN
    IF current_database() <> 'querymind_app_db' THEN
        RAISE EXCEPTION
            'Migration must run on querymind_app_db';
    END IF;
END
$$;

UPDATE app_data.sessions s

SET revoked_at = NOW()

FROM app_data.users u

WHERE s.user_id = u.id
  AND u.email_verified_at IS NULL
  AND s.revoked_at IS NULL;

COMMIT;
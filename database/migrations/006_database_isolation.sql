BEGIN;

DO $$
BEGIN

    IF current_database() <> 'querymind_db' THEN

        RAISE EXCEPTION
            'Execute this migration on querymind_db';

    END IF;

END
$$;


REVOKE CONNECT, CREATE, TEMPORARY

ON DATABASE querymind_db

FROM PUBLIC;


REVOKE CONNECT, CREATE, TEMPORARY

ON DATABASE querymind_db

FROM querymind_app_user;


GRANT CONNECT

ON DATABASE querymind_db

TO querymind_reader;


REVOKE CREATE, TEMPORARY

ON DATABASE querymind_db

FROM querymind_reader;


DO $$
BEGIN

    IF has_database_privilege(
        'querymind_app_user',
        'querymind_db',
        'CONNECT'
    ) THEN

        RAISE EXCEPTION
            'Application role still has analytical DB access';

    END IF;

    IF NOT has_database_privilege(
        'querymind_reader',
        'querymind_db',
        'CONNECT'
    ) THEN

        RAISE EXCEPTION
            'Analytical reader cannot connect';

    END IF;

END
$$;

COMMIT;
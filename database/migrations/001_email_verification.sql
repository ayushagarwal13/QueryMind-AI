BEGIN;


-- =========================================
-- DATABASE SAFETY CHECK
-- =========================================

DO $$
BEGIN

    IF current_database() <> 'querymind_app_db' THEN

        RAISE EXCEPTION
            'Migration must run on querymind_app_db';

    END IF;

END
$$;


-- =========================================
-- EXTEND USER ACCOUNTS
-- =========================================

ALTER TABLE app_data.users

ADD COLUMN email_verified_at TIMESTAMPTZ;


-- =========================================
-- VERIFICATION CHALLENGES
-- =========================================

CREATE TABLE app_data.verification_challenges (

    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    user_id UUID NOT NULL,

    purpose VARCHAR(32) NOT NULL,

    otp_digest VARCHAR(64) NOT NULL,

    failed_attempts INTEGER NOT NULL DEFAULT 0,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    expires_at TIMESTAMPTZ NOT NULL,

    consumed_at TIMESTAMPTZ,


    -- USER RELATIONSHIP

    CONSTRAINT fk_verification_user

        FOREIGN KEY (user_id)

        REFERENCES app_data.users(id)

        ON DELETE CASCADE,


    -- ALLOWED VERIFICATION PURPOSES

    CONSTRAINT chk_verification_purpose

        CHECK (
            purpose IN (
                'email_verification',
                'password_reset'
            )
        ),


    -- STORE ONLY VALID HMAC DIGESTS

    CONSTRAINT chk_verification_digest

        CHECK (
            otp_digest ~ '^[a-f0-9]{64}$'
        ),


    -- LIMIT INCORRECT ATTEMPTS

    CONSTRAINT chk_verification_attempts

        CHECK (
            failed_attempts BETWEEN 0 AND 5
        ),


    -- MAXIMUM OTP LIFETIME

    CONSTRAINT chk_verification_expiry

        CHECK (
            expires_at > created_at

            AND

            expires_at <=
                created_at + INTERVAL '10 minutes'
        ),


    -- VALID CONSUMPTION TIMESTAMP

    CONSTRAINT chk_verification_consumption

        CHECK (
            consumed_at IS NULL

            OR

            (
                consumed_at >= created_at

                AND consumed_at < expires_at

                AND failed_attempts < 5
            )
        ),


    -- ONE CURRENT CHALLENGE PER USER AND PURPOSE

    CONSTRAINT uq_verification_user_purpose

        UNIQUE (user_id, purpose)

);


-- =========================================
-- INDEXES
-- =========================================

CREATE INDEX idx_verification_expires_at

ON app_data.verification_challenges(expires_at);


-- =========================================
-- DATABASE PERMISSIONS
-- =========================================

REVOKE ALL PRIVILEGES

ON TABLE app_data.verification_challenges

FROM PUBLIC;


REVOKE ALL PRIVILEGES

ON TABLE app_data.verification_challenges

FROM querymind_reader;


GRANT SELECT, INSERT, UPDATE

ON TABLE app_data.verification_challenges

TO querymind_app_user;


COMMIT;
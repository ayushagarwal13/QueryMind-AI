import React, {
    useEffect,
    useState
} from "react";

import {
    Mail,
    ShieldCheck,
    LockKeyhole,
    ArrowRight,
    CircleAlert,
    CheckCircle2,
    LoaderCircle
} from "lucide-react";

import {
    requestPasswordReset,
    completePasswordReset
} from "../lib/api.js";

import PasswordRequirements from "./PasswordRequirements.jsx";

import {
    isValidPassword,
    getPasswordError
} from "../lib/passwordValidation.js";

const DEMO_EMAIL = "demo@querymind";


export default function PasswordRecovery({
    onBack,
    onComplete
}) {

    const [email, setEmail] = useState("");
    const [otp, setOtp] = useState("");
    const [password, setPassword] = useState("");
    const [confirmPassword, setConfirmPassword] = useState("");
    const [stage, setStage] = useState("request");
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");
    const [message, setMessage] = useState("");
    const [resendAt, setResendAt] = useState(0);
    const [now, setNow] = useState(Date.now());

    useEffect(() => {

        const timer = setInterval(
            () => setNow(Date.now()),
            1000
        );

        return () => clearInterval(timer);

    }, []);

    const remaining = Math.max(
        0,
        Math.ceil((resendAt - now) / 1000)
    );


    async function sendCode(event) {

        event?.preventDefault();

        if (loading || remaining > 0) {
            return;
        }

        setError("");
        setMessage("");

        if (email.trim().toLowerCase() === DEMO_EMAIL) {

            setError(
                "The public demo password cannot be changed or reset."
            );

            return;
        }

        setLoading(true);

        try {

            const result = await requestPasswordReset(
                email.trim().toLowerCase()
            );

            setStage("reset");
            setOtp("");
            setMessage(result.message);
            setResendAt(Date.now() + 60000);

        } catch (error) {

            setError(error.message);

        } finally {

            setLoading(false);

        }

    }


    async function resetPassword(event) {

        event.preventDefault();

        if (loading) {
            return;
        }

        setError("");
        setMessage("");

        if (email.trim().toLowerCase() === DEMO_EMAIL) {

            setError(
                "The public demo password cannot be changed or reset."
            );

            return;
        }

        if (!/^[0-9]{6}$/.test(otp)) {

            setError("Enter a valid six-digit code.");

            return;

        }

        if (!isValidPassword(password)) {

            setError(getPasswordError(password));

            return;
        }

        if (password !== confirmPassword) {

            setError("Passwords do not match.");

            return;

        }

        setLoading(true);

        try {

            await completePasswordReset(
                email.trim().toLowerCase(),
                otp,
                password
            );

            setPassword("");
            setConfirmPassword("");
            setOtp("");

            onComplete();

        } catch (error) {

            setError(error.message);

        } finally {

            setLoading(false);

        }

    }


    return (

        <>

            <div className="login-card-icon">

                <ShieldCheck size={30} />

            </div>

            <div className="login-card-header">

                <h2>

                    {stage === "request"
                        ? "Forgot your password?"
                        : "Create a new password"}

                </h2>

                <p>
                    Recover secure access to your
                    QueryMind AI workspace.
                </p>

            </div>

            <form
                className="login-form"
                onSubmit={
                    stage === "request"
                        ? sendCode
                        : resetPassword
                }
                aria-busy={loading}
            >

                <div className="form-group">

                    <label htmlFor="recovery-email">
                        Email address
                    </label>

                    <div className="input-wrapper">

                        <Mail size={19} />

                        <input
                            id="recovery-email"
                            type="email"
                            autoComplete="email"
                            placeholder="Registered email address"
                            value={email}
                            maxLength={254}
                            disabled={
                                loading ||
                                stage === "reset"
                            }
                            onChange={
                                e => setEmail(e.target.value)
                            }
                            required
                        />

                    </div>

                </div>

                {stage === "reset" && (

                    <>

                        <div className="form-group">

                            <label htmlFor="recovery-otp">
                                Recovery code
                            </label>

                            <div className="input-wrapper">

                                <ShieldCheck size={19} />

                                <input
                                    id="recovery-otp"
                                    type="text"
                                    inputMode="numeric"
                                    autoComplete="one-time-code"
                                    placeholder="000000"
                                    pattern="[0-9]{6}"
                                    maxLength={6}
                                    value={otp}
                                    disabled={loading}
                                    onChange={e => setOtp(
                                        e.target.value
                                            .replace(/[^0-9]/g, "")
                                            .slice(0, 6)
                                    )}
                                    required
                                />

                            </div>

                        </div>

                        <div className="form-group">

                            <label htmlFor="new-password">
                                New password
                            </label>

                            <div className="input-wrapper">

                                <LockKeyhole size={19} />

                                <input
                                    id="new-password"
                                    type="password"
                                    autoComplete="new-password"
                                    placeholder="Create a strong password"
                                    value={password}
                                    disabled={loading}
                                    onChange={e =>
                                        setPassword(e.target.value)
                                    }
                                    required
                                />

                            </div>

                            <PasswordRequirements password={password} />

                        </div>

                        <div className="form-group">

                            <label htmlFor="confirm-new-password">
                                Confirm password
                            </label>

                            <div className="input-wrapper">

                                <LockKeyhole size={19} />

                                <input
                                    id="confirm-new-password"
                                    type="password"
                                    autoComplete="new-password"
                                    placeholder="Confirm your new password"
                                    value={confirmPassword}
                                    disabled={loading}
                                    onChange={e =>
                                        setConfirmPassword(
                                            e.target.value
                                        )
                                    }
                                    required
                                />

                            </div>

                            {confirmPassword &&
                                password !== confirmPassword && (
                                    <p
                                        role="alert"
                                        style={{
                                            color: "#f87171",
                                            fontSize: "12px",
                                            marginTop: "7px"
                                        }}
                                    >
                                        Passwords do not match.
                                    </p>
                                )}

                        </div>

                    </>

                )}

                <button
                    className="login-submit"
                    type="submit"
                    disabled={
                        loading ||
                        (
                            stage === "reset" &&
                            (
                                !isValidPassword(password) ||
                                password !== confirmPassword
                            )
                        )
                    }
                >

                    {loading
                        ? "Please wait..."
                        : stage === "request"
                            ? "Send recovery code"
                            : "Reset password"}

                    {loading
                        ? <LoaderCircle
                            size={19}
                            className="rotating"
                        />
                        : <ArrowRight size={19} />}

                </button>

            </form>

            {error && (

                <div className="login-error" role="alert">

                    <CircleAlert size={17} />

                    <span>{error}</span>

                </div>

            )}

            {message && (

                <div
                    role="status"
                    style={{
                        display: "flex",
                        gap: "10px",
                        color: "#2dd4bf",
                        marginTop: "16px",
                        fontSize: "13px",
                        lineHeight: 1.6
                    }}
                >

                    <CheckCircle2 size={18} />

                    <span>{message}</span>

                </div>

            )}

            <div className="login-divider" />

            {stage === "reset" && (

                <button
                    type="button"
                    className="demo-fill-button"
                    disabled={loading || remaining > 0}
                    onClick={sendCode}
                >

                    {remaining > 0
                        ? `Resend in ${remaining}s`
                        : "Resend recovery code"}

                </button>

            )}

            <button
                type="button"
                className="demo-fill-button"
                disabled={loading}
                onClick={onBack}
                style={{
                    display: "block",
                    margin: "18px auto 0"
                }}
            >

                Back to sign in

            </button>

        </>

    );

}
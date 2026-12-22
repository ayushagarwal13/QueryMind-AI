import React, { useState, useRef } from "react";

import {
    Mail,
    LockKeyhole,
    Eye,
    EyeOff,
    ArrowRight,
    Database,
    ShieldCheck,
    Sparkles,
    ChartNoAxesCombined,
    CircleAlert,
    CheckCircle2,
    Fingerprint,
    Heart,
    UserRound,
    LoaderCircle
} from "lucide-react";

import Brand from "../components/Brand.jsx";
import PasswordRecovery from "../components/PasswordRecovery.jsx";
import EmailVerification from "../components/EmailVerification.jsx";

import PasswordRequirements from "../components/PasswordRequirements.jsx";

import {
    MAX_PASSWORD_LENGTH,
    isValidPassword,
    getPasswordError
} from "../lib/passwordValidation.js";

import {
    loginUser,
    registerUser,
    getCurrentUser,
    requestVerification,
    verifyEmail
} from "../lib/api.js";


// Public demo credentials — not administrator credentials.

const DEMO_EMAIL = "demo@querymind";
const DEMO_PASSWORD = "123456789";


const features = [
    {
        icon: Sparkles,
        title: "Natural Language Intelligence",
        description:
            "Transform business questions into structured database insights."
    },
    {
        icon: ChartNoAxesCombined,
        title: "Interactive Analytics",
        description:
            "Explore query results through dynamic visualizations and tables."
    },
    {
        icon: ShieldCheck,
        title: "Secure Data Access",
        description:
            "Validated queries and restricted database permissions."
    }
];


export default function Login({ onLogin }) {

    const [mode, setMode] = useState("login");
    const [name, setName] = useState("");
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [confirmPassword, setConfirmPassword] = useState("");
    const [showPassword, setShowPassword] = useState(false);

    const [otp, setOtp] = useState("");
    const [challengeId, setChallengeId] = useState(null);
    const [resendAvailableAt, setResendAvailableAt] = useState(0);

    const [error, setError] = useState("");
    const [success, setSuccess] = useState("");
    const [loading, setLoading] = useState(false);

    const requestInProgress = useRef(false);

    const isRegister = mode === "register";
    const isVerify = mode === "verify";


    // COMMON FORM HELPERS

    function clearMessages() {
        setError("");
        setSuccess("");
    }

    function clearVerification() {
        setOtp("");
        setChallengeId(null);
        setResendAvailableAt(0);
    }

    function switchMode() {

        if (requestInProgress.current) {
            return;
        }

        setMode(isRegister ? "login" : "register");

        setPassword("");
        setConfirmPassword("");
        setShowPassword(false);

        clearMessages();
        clearVerification();
    }

    function backToLogin() {

        if (requestInProgress.current) {
            return;
        }

        setMode("login");

        setPassword("");
        setConfirmPassword("");
        setShowPassword(false);

        clearMessages();
        clearVerification();
    }


    // PUBLIC DEMO ACCESS

    function fillDemoCredentials() {

        if (requestInProgress.current) {
            return;
        }

        clearMessages();
        clearVerification();

        setMode("login");
        setName("");
        setEmail(DEMO_EMAIL);
        setPassword(DEMO_PASSWORD);
        setConfirmPassword("");
        setShowPassword(false);

        setSuccess(
            "Demo credentials filled. " +
            "Click Sign in to workspace to explore QueryMind AI."
        );
    }


    // COMMON ASYNCHRONOUS REQUEST HANDLER

    async function runAction(action) {

        if (requestInProgress.current) {
            return;
        }

        requestInProgress.current = true;

        setLoading(true);
        clearMessages();

        try {

            await action();

        } catch (error) {

            setError(
                error.message ||
                "Unable to complete the request."
            );

        } finally {

            requestInProgress.current = false;
            setLoading(false);
        }
    }


    // REQUEST VERIFICATION CODE

    async function sendCode(
        accountEmail,
        accountPassword
    ) {

        try {

            const result = await requestVerification(
                accountEmail,
                accountPassword
            );

            setChallengeId(result.challenge_id);
            setOtp("");

            setResendAvailableAt(
                Date.now() +
                result.resend_cooldown_seconds * 1000
            );

            setSuccess(
                "Verification code sent to your email."
            );

        } catch (error) {

            if (
                error.status === 429 ||
                error.status === 503
            ) {

                setResendAvailableAt(
                    Date.now() + 60000
                );
            }

            throw error;
        }
    }


    // ENTER EMAIL VERIFICATION MODE

    async function startVerification(
        accountEmail,
        accountPassword
    ) {

        setEmail(accountEmail);
        setMode("verify");

        setName("");
        setConfirmPassword("");
        setShowPassword(false);

        clearVerification();

        await sendCode(
            accountEmail,
            accountPassword
        );
    }


    // LOGIN AND REGISTRATION

    async function handleSubmit(event) {

        event.preventDefault();

        if (requestInProgress.current) {
            return;
        }

        clearMessages();

        const normalizedEmail =
            email.trim().toLowerCase();

        const normalizedName = name.trim();

        if (!normalizedEmail || !password) {

            setError(
                "Please enter your email and password."
            );

            return;
        }

        if (Array.from(password).length > MAX_PASSWORD_LENGTH) {

            setError(
                "Password must not exceed 128 characters."
            );

            return;
        }

        if (isRegister) {

            if (normalizedEmail === DEMO_EMAIL) {

                setError(
                    "This email is reserved for the public demo. " +
                    "Please use your personal email to register."
                );

                return;
            }

            if (!normalizedName) {

                setError(
                    "Please enter your full name."
                );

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
        }

        await runAction(async () => {

            if (isRegister) {

                const user = await registerUser(
                    normalizedName,
                    normalizedEmail,
                    password
                );

                await startVerification(
                    user.email,
                    password
                );

                return;
            }

            let user;

            try {

                user = await loginUser(
                    normalizedEmail,
                    password
                );

            } catch (error) {

                if (
                    error.status === 403 &&
                    error.message ===
                        "Email verification required."
                ) {

                    if (normalizedEmail === DEMO_EMAIL) {

                        setPassword("");

                        throw new Error(
                            "The demo account is currently unavailable. " +
                            "Please try again later."
                        );
                    }

                    await startVerification(
                        normalizedEmail,
                        password
                    );

                    return;
                }

                setPassword("");
                throw error;
            }

            const authenticatedUser =
                await getCurrentUser();

            if (authenticatedUser.id !== user.id) {

                setPassword("");

                throw new Error(
                    "Session verification failed."
                );
            }

            setPassword("");

            onLogin(authenticatedUser);
        });
    }


    // VERIFY OTP

    async function handleVerify(event) {

        event.preventDefault();

        if (
            !challengeId ||
            !/^[0-9]{6}$/.test(otp)
        ) {

            setError(
                "Enter a valid six-digit verification code."
            );

            return;
        }

        await runAction(async () => {

            const result = await verifyEmail(
                email,
                password,
                challengeId,
                otp
            );

            if (result.verified !== true) {

                throw new Error(
                    "Email verification could not be completed."
                );
            }

            setMode("login");

            setPassword("");
            setConfirmPassword("");
            setShowPassword(false);

            clearVerification();

            setSuccess(
                "Email verified successfully. " +
                "Sign in to access your workspace."
            );
        });
    }


    // RESEND OTP

    async function handleResend() {

        if (
            Date.now() < resendAvailableAt ||
            requestInProgress.current
        ) {
            return;
        }

        await runAction(async () => {
            await sendCode(email, password);
        });
    }


    return (

        <main className="login-page">

            <div className="login-background-grid" />

            <div className="login-glow login-glow-left" />
            <div className="login-glow login-glow-right" />


            {/* INTRODUCTION PANEL */}

            <section className="login-intro">

                <Brand />

                <div className="login-intro-content">

                    <div className="eyebrow">
                        <Sparkles size={15} />
                        AI-POWERED DATA INTELLIGENCE
                    </div>

                    <h1>
                        Your data.<br />
                        Your questions.<br />
                        <span>Your intelligence.</span>
                    </h1>

                    <p className="login-description">
                        Unlock the power of your database
                        with intelligent natural-language
                        queries, secure execution and
                        actionable insights.
                    </p>

                    <div className="login-features">

                        {features.map((feature) => {

                            const Icon = feature.icon;

                            return (

                                <div
                                    className="login-feature"
                                    key={feature.title}
                                >

                                    <div className="feature-icon">
                                        <Icon size={22} />
                                    </div>

                                    <div>
                                        <h3>{feature.title}</h3>
                                        <p>{feature.description}</p>
                                    </div>

                                </div>
                            );
                        })}

                    </div>

                </div>

                <div className="login-intro-footer">
                    <Database size={17} />
                    Enterprise Database Intelligence Platform
                </div>

            </section>


            {/* AUTHENTICATION PANEL */}

            <section className="login-auth">

                <div className="login-card">

                    {mode === "recovery" ? (

                        <PasswordRecovery
                            onBack={backToLogin}
                            onComplete={() => {

                                backToLogin();

                                setSuccess(
                                    "Password reset successfully. " +
                                    "Sign in with your new password."
                                );
                            }}
                        />

                    ) : isVerify ? (

                        <EmailVerification
                            email={email}
                            otp={otp}
                            setOtp={setOtp}
                            challengeId={challengeId}
                            resendAvailableAt={resendAvailableAt}
                            loading={loading}
                            onVerify={handleVerify}
                            onResend={handleResend}
                            onBack={backToLogin}
                        />

                    ) : (

                        <>

                            <div className="login-card-icon">

                                {isRegister
                                    ? <UserRound size={30} />
                                    : <Fingerprint size={30} />}
                            </div>

                            <div className="login-card-header">

                                <h2>
                                    {isRegister
                                        ? "Create your account"
                                        : "Welcome back"}
                                </h2>

                                <p>
                                    {isRegister
                                        ? "Start your intelligent database workspace."
                                        : "Sign in to your intelligent data workspace."}
                                </p>

                            </div>


                            {/* PUBLIC DEMO ACCESS */}

                            {!isRegister && (

                                <div
                                    className="demo-notice"
                                    style={{
                                        marginBottom: "20px",
                                        background: "rgba(45,212,191,0.06)",
                                        border: "1px solid rgba(45,212,191,0.22)",
                                        borderRadius: "10px",
                                        padding: "14px"
                                    }}
                                >

                                    <Sparkles
                                        size={19}
                                        color="#2dd4bf"
                                        style={{ flexShrink: 0 }}
                                    />

                                    <div style={{ flex: 1 }}>

                                        <strong style={{ color: "#2dd4bf" }}>
                                            Explore the Live Demo
                                        </strong>

                                        <p style={{ marginTop: "5px" }}>
                                            Try QueryMind AI without creating
                                            an account or verifying your email.
                                        </p>

                                        <div
                                            style={{
                                                marginTop: "10px",
                                                fontSize: "12px",
                                                lineHeight: 1.8,
                                                color: "var(--text-secondary)"
                                            }}
                                        >

                                            <div>
                                                Email:{" "}
                                                <code>{DEMO_EMAIL}</code>
                                            </div>

                                            <div>
                                                Password:{" "}
                                                <code>{DEMO_PASSWORD}</code>
                                            </div>

                                        </div>

                                        <button
                                            type="button"
                                            className="demo-fill-button"
                                            disabled={loading}
                                            onClick={fillDemoCredentials}
                                            style={{ marginTop: "10px" }}
                                        >

                                            Try Demo
                                            <ArrowRight size={14} />

                                        </button>

                                        <p
                                            style={{
                                                fontSize: "11px",
                                                marginTop: "8px",
                                                color: "var(--text-muted)"
                                            }}
                                        >
                                            Shared demo account.
                                            Usage limits apply.
                                            Persistent query history is disabled.
                                        </p>

                                    </div>

                                </div>
                            )}


                            {/* LOGIN AND REGISTRATION FORM */}

                            <form
                                className="login-form"
                                onSubmit={handleSubmit}
                                aria-busy={loading}
                            >

                                {isRegister && (

                                    <div className="form-group">

                                        <label htmlFor="name">
                                            Full name
                                        </label>

                                        <div className="input-wrapper">

                                            <UserRound size={19} />

                                            <input
                                                id="name"
                                                type="text"
                                                autoComplete="name"
                                                placeholder="Enter your full name"
                                                value={name}
                                                maxLength={100}
                                                disabled={loading}
                                                onChange={(event) => {
                                                    setName(event.target.value);
                                                    clearMessages();
                                                }}
                                                required
                                            />

                                        </div>

                                    </div>
                                )}


                                <div className="form-group">

                                    <label htmlFor="email">
                                        Email address
                                    </label>

                                    <div className="input-wrapper">

                                        <Mail size={19} />

                                        <input
                                            id="email"
                                            type="email"
                                            placeholder="Enter your email"
                                            autoComplete="email"
                                            value={email}
                                            maxLength={254}
                                            disabled={loading}
                                            onChange={(event) => {
                                                setEmail(event.target.value);
                                                clearMessages();
                                            }}
                                            required
                                        />

                                    </div>

                                </div>


                                <div className="form-group">

                                    <label htmlFor="password">
                                        Password
                                    </label>

                                    <div className="input-wrapper">

                                        <LockKeyhole size={19} />

                                        <input
                                            id="password"
                                            type={
                                                showPassword
                                                    ? "text"
                                                    : "password"
                                            }
                                            placeholder={
                                                isRegister
                                                    ? "Create a strong password"
                                                    : "Enter your password"
                                            }
                                            autoComplete={
                                                isRegister
                                                    ? "new-password"
                                                    : "current-password"
                                            }
                                            value={password}
                                            disabled={loading}
                                            onChange={(event) => {
                                                setPassword(event.target.value);
                                                clearMessages();
                                            }}
                                            required
                                        />

                                        <button
                                            type="button"
                                            className="password-toggle"
                                            disabled={loading}
                                            aria-label={
                                                showPassword
                                                    ? "Hide password"
                                                    : "Show password"
                                            }
                                            aria-pressed={showPassword}
                                            onClick={() => {
                                                setShowPassword(
                                                    (previous) => !previous
                                                );
                                            }}
                                        >

                                            {showPassword
                                                ? <EyeOff size={19} />
                                                : <Eye size={19} />}

                                        </button>

                                    </div>

                                    {isRegister && (

                                        <PasswordRequirements password={password} />
                                    )}

                                </div>


                                {isRegister && (

                                    <div className="form-group">

                                        <label htmlFor="confirm-password">
                                            Confirm password
                                        </label>

                                        <div className="input-wrapper">

                                            <LockKeyhole size={19} />

                                            <input
                                                id="confirm-password"
                                                type={
                                                    showPassword
                                                        ? "text"
                                                        : "password"
                                                }
                                                autoComplete="new-password"
                                                placeholder="Confirm password"
                                                value={confirmPassword}
                                                disabled={loading}
                                                onChange={(event) => {
                                                    setConfirmPassword(
                                                        event.target.value
                                                    );
                                                    clearMessages();
                                                }}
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
                                )}


                                <button
                                    type="submit"
                                    className="login-submit"
                                    disabled={
                                        loading ||
                                        (
                                            isRegister &&
                                            (
                                                !isValidPassword(password) ||
                                                password !== confirmPassword
                                            )
                                        )
                                    }
                                >

                                    {loading
                                        ? (
                                            isRegister
                                                ? "Creating account..."
                                                : "Signing in..."
                                        )
                                        : (
                                            isRegister
                                                ? "Create account"
                                                : "Sign in to workspace"
                                        )
                                    }

                                    {loading
                                        ? (
                                            <LoaderCircle
                                                size={19}
                                                className="rotating"
                                            />
                                        )
                                        : <ArrowRight size={19} />
                                    }

                                </button>

                            </form>


                            {/* PASSWORD RECOVERY */}

                            {!isRegister && (

                                <button
                                    type="button"
                                    className="demo-fill-button"
                                    disabled={loading}
                                    onClick={() => {

                                        if (
                                            email.trim().toLowerCase()
                                            === DEMO_EMAIL
                                        ) {

                                            clearMessages();

                                            setError(
                                                "The public demo password " +
                                                "cannot be changed or reset."
                                            );

                                            return;
                                        }

                                        clearMessages();
                                        clearVerification();

                                        setPassword("");
                                        setConfirmPassword("");
                                        setShowPassword(false);

                                        setMode("recovery");
                                    }}
                                    style={{
                                        display: "block",
                                        margin: "14px 0 0 auto"
                                    }}
                                >

                                    Forgot password?

                                </button>
                            )}


                            <div className="login-divider" />


                            {/* ACCOUNT MODE SWITCH */}

                            <div className="demo-notice">

                                <UserRound size={17} />

                                <div>

                                    <strong>
                                        {isRegister
                                            ? "Already have an account?"
                                            : "New to QueryMind AI?"}
                                    </strong>

                                    <p>
                                        {isRegister
                                            ? "Sign in using your existing account."
                                            : "Create your personal database workspace."}
                                    </p>

                                    <button
                                        type="button"
                                        className="demo-fill-button"
                                        disabled={loading}
                                        onClick={switchMode}
                                    >

                                        {isRegister
                                            ? "Sign in"
                                            : "Create an account"}

                                        <ArrowRight size={14} />

                                    </button>

                                </div>

                            </div>

                        </>
                    )}


                    {/* ERROR MESSAGE */}

                    {error && (

                        <div
                            className="login-error"
                            role="alert"
                            style={{ marginTop: "18px" }}
                        >

                            <CircleAlert size={17} />

                            <span>{error}</span>

                        </div>
                    )}


                    {/* SUCCESS MESSAGE */}

                    {success && (

                        <div
                            role="status"
                            style={{
                                display: "flex",
                                alignItems: "flex-start",
                                gap: "10px",
                                padding: "12px",
                                marginTop: "18px",
                                borderRadius: "9px",
                                background: "rgba(45,212,191,0.08)",
                                border: "1px solid rgba(45,212,191,0.25)",
                                color: "#2dd4bf",
                                fontSize: "13px",
                                lineHeight: 1.6
                            }}
                        >

                            <CheckCircle2
                                size={18}
                                style={{ flexShrink: 0 }}
                            />

                            <span>{success}</span>

                        </div>
                    )}

                </div>


                <div className="login-security">

                    <ShieldCheck size={15} />

                    <span>
                        Verified email and secure session access
                    </span>

                </div>

            </section>


            {/* DEVELOPER FOOTER */}

            <footer
                className="login-developer-footer"
                style={{
                    gridColumn: "1 / -1",
                    padding: "22px 16px",
                    borderTop: "1px solid var(--border)",
                    background: "rgba(8,15,28,0.75)",
                    textAlign: "center",
                    alignSelf: "end"
                }}
            >

                <div
                    style={{
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                        flexWrap: "wrap",
                        gap: "6px",
                        fontSize: "12px",
                        color: "var(--text-secondary)"
                    }}
                >

                    <span>Designed & developed with</span>

                    <Heart
                        size={14}
                        color="var(--primary)"
                        fill="var(--primary)"
                        aria-label="love"
                    />

                    <span>by</span>

                    <strong
                        style={{
                            color: "var(--primary-light)",
                            fontWeight: 600
                        }}
                    >
                        Ayush Agarwal
                    </strong>

                </div>

                <p
                    style={{
                        marginTop: "9px",
                        fontSize: "11px",
                        color: "var(--text-muted)"
                    }}
                >
                    {"\u00A9"} 2026 QueryMind AI.
                    All rights reserved.
                </p>

            </footer>

        </main>
    );
}
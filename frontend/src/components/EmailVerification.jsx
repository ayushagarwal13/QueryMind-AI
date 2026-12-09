import React, {
    useEffect,
    useState
} from "react";

import {
    MailCheck,
    ShieldCheck,
    RefreshCw,
    ArrowRight,
    LoaderCircle
} from "lucide-react";


export default function EmailVerification({

    email,
    otp,
    setOtp,
    challengeId,
    resendAvailableAt,
    loading,
    onVerify,
    onResend,
    onBack

}) {

    const [now, setNow] = useState(Date.now());

    useEffect(() => {

        setNow(Date.now());

        const timer = setInterval(
            () => setNow(Date.now()),
            1000
        );

        return () => clearInterval(timer);

    }, [resendAvailableAt]);

    const remainingSeconds = Math.max(
        0,
        Math.ceil(
            (resendAvailableAt - now) / 1000
        )
    );

    const resendDisabled =
        loading || remainingSeconds > 0;


    return (

        <>

            <div className="login-card-icon">

                <MailCheck size={30} />

            </div>

            <div className="login-card-header">

                <h2>Verify your email</h2>

                <p>
                    {challengeId
                        ? "Enter the six-digit code sent to"
                        : "Request a verification code for"}
                </p>

                <p
                    style={{
                        color: "#2dd4bf",
                        marginTop: "8px",
                        overflowWrap: "anywhere"
                    }}
                >
                    {email}
                </p>

            </div>

            <form
                className="login-form"
                onSubmit={onVerify}
                aria-busy={loading}
            >

                <div className="form-group">

                    <label htmlFor="verification-code">

                        Verification code

                    </label>

                    <div className="input-wrapper">

                        <ShieldCheck size={19} />

                        <input
                            id="verification-code"
                            type="text"
                            inputMode="numeric"
                            autoComplete="one-time-code"
                            pattern="[0-9]{6}"
                            maxLength={6}
                            placeholder="000000"
                            value={otp}
                            disabled={
                                loading || !challengeId
                            }
                            onChange={(event) => {

                                setOtp(
                                    event.target.value
                                        .replace(/[^0-9]/g, "")
                                        .slice(0, 6)
                                );

                            }}
                            style={{
                                letterSpacing: "9px",
                                fontSize: "23px",
                                fontWeight: 600,
                                textAlign: "center"
                            }}
                            required
                        />

                    </div>

                    <p
                        style={{
                            color: "#94a3b8",
                            fontSize: "12px",
                            marginTop: "8px"
                        }}
                    >
                        Verification codes expire
                        10 minutes after issuance.
                    </p>

                </div>

                <button
                    className="login-submit"
                    type="submit"
                    disabled={
                        loading ||
                        !challengeId ||
                        otp.length !== 6
                    }
                >

                    {loading
                        ? "Please wait..."
                        : "Verify email address"}

                    {loading
                        ? <LoaderCircle size={19} className="rotating" />
                        : <ArrowRight size={19} />}

                </button>

            </form>

            <div className="login-divider" />

            <div className="demo-notice">

                <MailCheck size={18} />

                <div>

                    <strong>
                        Didn't receive the code?
                    </strong>

                    <p>
                        Check your inbox and spam folder.
                    </p>

                    <button
                        className="demo-fill-button"
                        type="button"
                        disabled={resendDisabled}
                        onClick={onResend}
                    >

                        <RefreshCw size={14} />

                        {remainingSeconds > 0

                            ? `Resend in ${remainingSeconds}s`

                            : challengeId
                                ? "Resend verification code"
                                : "Send verification code"

                        }

                    </button>

                </div>

            </div>

            <button
                className="demo-fill-button"
                type="button"
                disabled={loading}
                onClick={onBack}
                style={{
                    display: "block",
                    margin: "20px auto 0"
                }}
            >

                Back to sign in

            </button>

        </>

    );

}
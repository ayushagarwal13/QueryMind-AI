import React, {
    useState,
    useEffect,
    useRef
} from "react";

import {
    LoaderCircle,
    CircleAlert,
    RefreshCw
} from "lucide-react";

import Login from "./pages/Login.jsx";
import Workspace from "./pages/Workspace.jsx";
import Brand from "./components/Brand.jsx";

import {
    getCurrentUser,
    logoutUser
} from "./lib/api.js";


export default function App() {

    const [profile, setProfile] = useState(null);

    useEffect(() => {

        function handleExpiredSession() {

            setProfile(null);

        }

        window.addEventListener(
            "querymind:session-expired",
            handleExpiredSession
        );

        return () => window.removeEventListener(
            "querymind:session-expired",
            handleExpiredSession
        );

    }, []);

    const [initializing, setInitializing] =
        useState(true);

    const [sessionError, setSessionError] =
        useState("");

    const [logoutError, setLogoutError] =
        useState("");

    const [retryCount, setRetryCount] =
        useState(0);

    const logoutInProgress = useRef(false);


    // RESTORE EXISTING AUTHENTICATION SESSION

    useEffect(() => {

        let active = true;

        async function restoreSession() {

            setInitializing(true);

            setSessionError("");

            try {

                const user = await getCurrentUser();

                if (active) {

                    setProfile(user);

                }

            } catch (error) {

                if (!active) {
                    return;
                }

                setProfile(null);

                if (error.status !== 401) {

                    setSessionError(
                        error.message ||
                        "Unable to verify your session."
                    );

                }

            } finally {

                if (active) {

                    setInitializing(false);

                }

            }

        }

        restoreSession();

        return () => {

            active = false;

        };

    }, [retryCount]);


    // HANDLE SUCCESSFUL LOGIN

    function handleLogin(userProfile) {

        setSessionError("");

        setLogoutError("");

        setProfile(userProfile);

    }


    // REVOKE SESSION AND LOG OUT

    async function handleLogout() {

        if (logoutInProgress.current) {
            return;
        }

        logoutInProgress.current = true;

        setLogoutError("");

        try {

            await logoutUser();

            setProfile(null);

        } catch (error) {

            setLogoutError(
                error.message ||
                "Unable to sign out. Please try again."
            );

        } finally {

            logoutInProgress.current = false;

        }

    }


    // SESSION INITIALIZATION SCREEN

    if (initializing || sessionError) {

        return (

            <main
                style={{
                    minHeight: "100dvh",
                    display: "grid",
                    placeItems: "center",
                    padding: "24px",
                    background: "#0b1220"
                }}
            >

                <div
                    className="login-card"
                    style={{
                        width: "100%",
                        maxWidth: "440px",
                        textAlign: "center"
                    }}
                >

                    <Brand />

                    <div
                        style={{
                            marginTop: "28px"
                        }}
                    >

                        {initializing ? (

                            <div role="status">

                                <LoaderCircle
                                    size={32}
                                    className="rotating"
                                    color="#2dd4bf"
                                />

                                <h2
                                    style={{
                                        marginTop: "16px"
                                    }}
                                >
                                    Initializing workspace
                                </h2>

                                <p
                                    style={{
                                        marginTop: "10px",
                                        color: "#94a3b8"
                                    }}
                                >
                                    Verifying your authentication session.
                                </p>

                            </div>

                        ) : (

                            <div>

                                <CircleAlert
                                    size={32}
                                    color="#f87171"
                                />

                                <h2
                                    style={{
                                        marginTop: "16px"
                                    }}
                                >
                                    Connection unavailable
                                </h2>

                                <p
                                    role="alert"
                                    style={{
                                        margin: "14px 0",
                                        color: "#94a3b8"
                                    }}
                                >
                                    {sessionError}
                                </p>

                                <button
                                    type="button"
                                    className="login-submit"
                                    onClick={() =>
                                        setRetryCount(
                                            (count) => count + 1
                                        )
                                    }
                                >

                                    Retry connection

                                    <RefreshCw size={18} />

                                </button>

                            </div>

                        )}

                    </div>

                </div>

            </main>

        );

    }


    // UNAUTHENTICATED USER

    if (!profile) {

        return (

            <Login onLogin={handleLogin} />

        );

    }


    // AUTHENTICATED WORKSPACE

    return (

        <>

            {logoutError && (

                <div
                    className="login-error"
                    role="alert"
                    style={{
                        position: "fixed",
                        top: "16px",
                        right: "16px",
                        left: "auto",
                        maxWidth: "420px",
                        zIndex: 1000
                    }}
                >

                    <CircleAlert size={18} />

                    <span>{logoutError}</span>

                    <button
                        type="button"
                        className="secondary-button"
                        onClick={handleLogout}
                    >
                        Retry
                    </button>

                </div>

            )}

            <Workspace
                key={profile.id}
                profile={profile}
                onLogout={handleLogout}
            />

        </>

    );

}
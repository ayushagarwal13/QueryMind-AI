import React, {
    useEffect,
    useState,
    useRef
} from "react";

import {
    Users,
    UserCheck,
    UserX,
    ShieldCheck,
    Database,
    Bookmark,
    Fingerprint,
    ScrollText,
    RefreshCw,
    CircleAlert,
    ChevronLeft,
    ChevronRight
} from "lucide-react";

import {
    getAdminSummary,
    getAdminUsers,
    getAdminAudit,
    updateAdminAccount,
    revokeAdminSessions
} from "../lib/api.js";

import "./Admin.css";


const PAGE_SIZE = 25;

const metrics = [
    ["Registered users", "registered_users", Users],
    ["Verified accounts", "verified_users", UserCheck],
    ["Active accounts", "active_accounts", ShieldCheck],
    ["Suspended accounts", "suspended_accounts", UserX],
    ["Valid sessions", "valid_sessions", Fingerprint],
    ["Retained queries", "retained_queries", Database],
    ["Saved results", "saved_results", Bookmark],
    ["Security events · 24h", "recent_security_events", ScrollText]
];


function dateLabel(value) {

    if (!value) {
        return "—";
    }

    const date = new Date(value);

    return Number.isNaN(date.getTime())
        ? "—"
        : date.toLocaleString();

}


function eventLabel(value) {

    return value
        .replaceAll("_", " ")
        .replace(/^./, character =>
            character.toUpperCase()
        );

}


export default function Admin() {

    const [summary, setSummary] = useState(null);
    const [users, setUsers] = useState([]);
    const [events, setEvents] = useState([]);

    const [offset, setOffset] = useState(0);
    const [hasMore, setHasMore] = useState(false);
    const [version, setVersion] = useState(0);

    const [loading, setLoading] = useState(true);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState("");
    const [message, setMessage] = useState("");

    const actionPending = useRef(false);
    const mounted = useRef(false);

    useEffect(() => {

        mounted.current = true;

        return () => {

            mounted.current = false;

        };

    }, []);


    useEffect(() => {

        let active = true;

        setLoading(true);
        setError("");

        async function load() {

            try {

                const [
                    summaryData,
                    userData,
                    auditData
                ] = await Promise.all([

                    getAdminSummary(),

                    getAdminUsers(
                        PAGE_SIZE,
                        offset
                    ),

                    getAdminAudit()

                ]);

                if (!active) {
                    return;
                }

                setSummary(summaryData);
                setUsers(userData.users);
                setHasMore(userData.has_more);
                setEvents(auditData.events);

            } catch (error) {

                if (active) {

                    setSummary(null);
                    setUsers([]);
                    setEvents([]);
                    setHasMore(false);

                    setError(
                        error.message ||
                        "Unable to load administration."
                    );

                }

            } finally {

                if (active) {
                    setLoading(false);
                }

            }

        }

        load();

        return () => {
            active = false;
        };

    }, [offset, version]);


    async function manageAccount(user, action) {

        if (
            actionPending.current ||
            user.role !== "user"
        ) {
            return;
        }

        const description = action === "revoke"
            ? "Revoke all existing sessions"
            : user.is_active
                ? "Suspend account"
                : "Reactivate account";

        if (!window.confirm(
            `${description}: ${user.name}?`
        )) {
            return;
        }

        actionPending.current = true;

        setBusy(true);
        setMessage("");
        setError("");

        try {

            if (action === "revoke") {

                const result = await revokeAdminSessions(
                    user.id
                );

                if (mounted.current) {

                    setMessage(
                        `${result.revoked_sessions} session(s) revoked.`
                    );

                }

            } else {

                const result = await updateAdminAccount(
                    user.id,
                    !user.is_active
                );

                if (mounted.current) {

                    setMessage(
                        result.is_active
                            ? "Account reactivated."
                            : "Account suspended and sessions revoked."
                    );

                }

            }

            if (mounted.current) {

                setVersion(previous => previous + 1);

            }

        } catch (error) {

            if (mounted.current) {

                setError(
                    error.message ||
                    "Unable to update account."
                );

            }

        } finally {

            actionPending.current = false;

            if (mounted.current) {
                setBusy(false);
            }

        }

    }


    return (

        <div
            className="admin-page"
            aria-busy={loading || busy}
        >

            <div className="admin-heading">

                <div>

                    <div className="admin-eyebrow">
                        <ShieldCheck size={15} />
                        PLATFORM ADMINISTRATION
                    </div>

                    <h1>Administration</h1>

                    <p>
                        Manage accounts and monitor
                        platform activity securely.
                    </p>

                </div>

                <button
                    type="button"
                    className="secondary-button"
                    disabled={loading || busy}
                    onClick={() =>
                        setVersion(value => value + 1)
                    }
                >

                    <RefreshCw size={16} />

                    Refresh

                </button>

            </div>

            {error && (

                <div
                    className="admin-alert"
                    role="alert"
                >

                    <CircleAlert size={18} />

                    {error}

                </div>

            )}

            {message && (

                <p
                    className="admin-message"
                    role="status"
                >

                    {message}

                </p>

            )}

            <div className="admin-metrics">

                {metrics.map(([label, key, Icon]) => (

                    <div
                        className="admin-metric"
                        key={key}
                    >

                        <Icon
                            size={21}
                            color="#2dd4bf"
                        />

                        <span>{label}</span>

                        <strong>
                            {summary?.[key] == null
                                ? "—"
                                : Number(
                                    summary[key]
                                ).toLocaleString()}
                        </strong>

                    </div>

                ))}

            </div>

            <p className="admin-footnote">

                Valid sessions represent unexpired,
                non-revoked sessions, not live online users.
                Query statistics cover retained history.

            </p>

            <section className="admin-panel">

                <h2>User management</h2>

                <p>
                    Registered accounts, verification
                    status and session activity.
                </p>

                <div className="admin-table-scroll">

                    <table className="admin-table">

                        <thead>

                            <tr>
                                <th>Account</th>
                                <th>Status</th>
                                <th>Verification</th>
                                <th>Last login</th>
                                <th>Sessions</th>
                                <th>Queries</th>
                                <th>Actions</th>
                            </tr>

                        </thead>

                        <tbody>

                            {users.map(user => (

                                <tr key={user.id}>

                                    <td>

                                        <strong>
                                            {user.name}
                                        </strong>

                                        <small>
                                            {user.email}
                                        </small>

                                        <small>
                                            {user.role}
                                        </small>

                                    </td>

                                    <td>

                                        <span className={
                                            user.is_active
                                                ? "admin-positive"
                                                : "admin-negative"
                                        }>

                                            {user.is_active
                                                ? "Active"
                                                : "Suspended"}

                                        </span>

                                    </td>

                                    <td>

                                        <span className={
                                            user.email_verified_at
                                                ? "admin-positive"
                                                : ""
                                        }>

                                            {user.email_verified_at
                                                ? "Verified"
                                                : "Pending"}

                                        </span>

                                    </td>

                                    <td>
                                        {dateLabel(user.last_login_at)}
                                    </td>

                                    <td>{user.valid_sessions}</td>

                                    <td>{user.retained_queries}</td>

                                    <td>

                                        {user.role === "admin" ? (

                                            <small>
                                                Protected account
                                            </small>

                                        ) : (

                                            <div className="admin-actions">

                                                <button
                                                    type="button"
                                                    className="secondary-button"
                                                    disabled={
                                                        loading || busy
                                                    }
                                                    onClick={() =>
                                                        manageAccount(
                                                            user,
                                                            "status"
                                                        )
                                                    }
                                                >

                                                    {user.is_active
                                                        ? "Suspend"
                                                        : "Reactivate"}

                                                </button>

                                                <button
                                                    type="button"
                                                    className="secondary-button"
                                                    disabled={
                                                        loading ||
                                                        busy ||
                                                        user.valid_sessions === 0
                                                    }
                                                    onClick={() =>
                                                        manageAccount(
                                                            user,
                                                            "revoke"
                                                        )
                                                    }
                                                >

                                                    Revoke sessions

                                                </button>

                                            </div>

                                        )}

                                    </td>

                                </tr>

                            ))}

                        </tbody>

                    </table>

                </div>

                {!users.length && (

                    <p className="admin-empty">

                        {loading
                            ? "Loading accounts..."
                            : error
                                ? "Account data unavailable."
                                : "No accounts on this page."}

                    </p>

                )}

                <div className="admin-pagination">

                    <button
                        type="button"
                        className="secondary-button"
                        disabled={
                            loading || busy || offset === 0
                        }
                        onClick={() =>
                            setOffset(value =>
                                Math.max(0, value - PAGE_SIZE)
                            )
                        }
                    >

                        <ChevronLeft size={16} />
                        Previous

                    </button>

                    <span>
                        Page {Math.floor(offset / PAGE_SIZE) + 1}
                    </span>

                    <button
                        type="button"
                        className="secondary-button"
                        disabled={
                            loading || busy || !hasMore
                        }
                        onClick={() =>
                            setOffset(value =>
                                value + PAGE_SIZE
                            )
                        }
                    >

                        Next
                        <ChevronRight size={16} />

                    </button>

                </div>

            </section>

            <section className="admin-panel">

                <h2>Security audit log</h2>

                <p>
                    Latest 50 recorded account and
                    session lifecycle events.
                </p>

                <div className="admin-table-scroll">

                    <table className="admin-table">

                        <thead>

                            <tr>
                                <th>Event</th>
                                <th>Actor</th>
                                <th>Account</th>
                                <th>Timestamp</th>
                            </tr>

                        </thead>

                        <tbody>

                            {events.map(event => (

                                <tr key={event.id}>

                                    <td>
                                        {eventLabel(event.event_type)}
                                    </td>

                                    <td>
                                        {event.actor_name ||
                                            "Not recorded"}
                                    </td>

                                    <td>
                                        {event.target_name ||
                                            "Unknown account"}
                                    </td>

                                    <td>
                                        {dateLabel(event.created_at)}
                                    </td>

                                </tr>

                            ))}

                        </tbody>

                    </table>

                </div>

                {!events.length && (

                    <p className="admin-empty">

                        {loading
                            ? "Loading security events..."
                            : error
                                ? "Audit data unavailable."
                                : "No security events recorded yet."}

                    </p>

                )}

            </section>

        </div>

    );

}
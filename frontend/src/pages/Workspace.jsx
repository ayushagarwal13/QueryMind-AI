import React, {
    useState,
    useEffect,
    useCallback,
    useRef
} from "react";

import {
    LayoutDashboard,
    MessageSquare,
    History,
    Settings as SettingsIcon,
    LogOut,
    Database,
    ChevronDown,
    PanelLeftClose,
    PanelLeftOpen,
    Sparkles,
    ArrowUpRight,
    ShieldCheck,
    CircleAlert,
    RefreshCw,
    Send,
    LoaderCircle
} from "lucide-react";

import Brand from "../components/Brand.jsx";

import Admin from "./Admin.jsx";

import { getAdminAccess } from "../lib/api.js";

import {
    HistoryToolbar,
    ResultHistoryControls,
    HistoryNotice
} from "../components/HistoryControls.jsx";
import Analytics from "../components/Analytics.jsx";

import QueryWorkspace from "./QueryWorkspace.jsx";
import QueryHistory, { HistoryTable } from "./QueryHistory.jsx";
import Settings from "./Settings.jsx";

import {
    getHealth,
    getSystemStatus,
    getSchemaSummary,
    getConfiguration,
    executeQuery,
    getQueryHistory,
    getHistoryEntry,
    setHistorySaved,
    deleteHistoryEntry
} from "../lib/api.js";


// =========================================
// WORKSPACE CONFIGURATION
// =========================================



const baseNavigation = [
    {
        id: "overview",
        label: "Overview",
        icon: LayoutDashboard
    },
    {
        id: "query",
        label: "Query Workspace",
        icon: MessageSquare
    },
    {
        id: "history",
        label: "Query History",
        icon: History
    },
    {
        id: "settings",
        label: "Settings",
        icon: SettingsIcon
    }
];


// =========================================
// MAIN WORKSPACE
// =========================================

export default function Workspace({
    profile,
    onLogout
}) {

    // Navigation state

    const [activePage, setActivePage] =
        useState("overview");

    const [collapsed, setCollapsed] =
        useState(false);

    const [profileOpen, setProfileOpen] =
        useState(false);


    // Query state

    const [question, setQuestion] =
        useState("");

    const [response, setResponse] =
        useState(null);

    const [queryLoading, setQueryLoading] =
        useState(false);

    const [queryError, setQueryError] =
        useState("");

    const [history, setHistory] = useState([]);

    const [savedOnly, setSavedOnly] = useState(false);
    const [historyLoading, setHistoryLoading] = useState(false);
    const [historyError, setHistoryError] = useState("");

    const historyRequestId = useRef(0);


    // Backend metadata state

    const [backendConnected, setBackendConnected] =
        useState(null);

    const [systemStatus, setSystemStatus] =
        useState(null);

    const [schemaSummary, setSchemaSummary] =
        useState(null);

    const [configuration, setConfiguration] =
        useState(null);

    const [metadataLoading, setMetadataLoading] =
        useState(false);

    const [metadataError, setMetadataError] =
        useState("");


    // Request management

    const queryInProgress = useRef(false);

    const metadataRequestId = useRef(0);

    const workspaceActive = useRef(true);

    const [isAdmin, setIsAdmin] = useState(false);

    useEffect(() => {

        let active = true;

        getAdminAccess()
            .then(data => {

                if (active) {

                    setIsAdmin(
                        data.is_admin === true
                    );

                }

            })
            .catch(() => {

                if (active) {
                    setIsAdmin(false);
                }

            });

        return () => {
            active = false;
        };

    }, [profile.id]);

    const navigation = isAdmin
        ? [
            ...baseNavigation,
            {
                id: "admin",
                label: "Administration",
                icon: ShieldCheck
            }
        ]
        : baseNavigation;

    const currentPage = navigation.find(
        (item) => item.id === activePage
    );


    // =====================================
    // FETCH BACKEND METADATA
    // =====================================

    const refreshMetadata = useCallback(async () => {

        const requestId = ++metadataRequestId.current;

        setMetadataLoading(true);

        setMetadataError("");

        try {

            const [
                healthResult,
                statusResult,
                schemaResult,
                configurationResult
            ] = await Promise.allSettled([

                getHealth(),

                getSystemStatus(),

                getSchemaSummary(),

                getConfiguration()

            ]);

            if (
                !workspaceActive.current ||
                requestId !== metadataRequestId.current
            ) {
                return;
            }

            const errors = [];


            // Backend health

            if (
                healthResult.status === "fulfilled" &&
                healthResult.value?.status !== "failed"
            ) {

                setBackendConnected(true);

            } else {

                setBackendConnected(false);

                errors.push(
                    "Backend health check failed."
                );

            }


            // Workflow status

            if (statusResult.status === "fulfilled") {

                setSystemStatus(statusResult.value);

            } else {

                setSystemStatus(null);

                errors.push(
                    "Workflow status is unavailable."
                );

            }


            // Schema metadata

            if (schemaResult.status === "fulfilled") {

                setSchemaSummary(schemaResult.value);

            } else {

                setSchemaSummary(null);

                errors.push(
                    "Database schema summary is unavailable."
                );

            }


            // AI configuration

            if (
                configurationResult.status === "fulfilled"
            ) {

                setConfiguration(
                    configurationResult.value
                );

            } else {

                setConfiguration(null);

                errors.push(
                    "AI configuration is unavailable."
                );

            }

            setMetadataError(errors.join(" "));

        } finally {

            if (
                workspaceActive.current &&
                requestId === metadataRequestId.current
            ) {

                setMetadataLoading(false);

            }

        }

    }, []);


    // =====================================
    // INITIAL WORKSPACE LOADING
    // =====================================

    
    const refreshHistory = useCallback(async () => {

        const requestId = ++historyRequestId.current;

        setHistoryLoading(true);
        setHistoryError("");

        try {

            const data = await getQueryHistory();

            if (!Array.isArray(data.entries)) {
                throw new Error("Invalid history response.");
            }

            if (
                workspaceActive.current &&
                requestId === historyRequestId.current
            ) {

                setHistory(data.entries);

            }

        } catch (error) {

            if (
                workspaceActive.current &&
                requestId === historyRequestId.current
            ) {

                setHistoryError(
                    error.message ||
                    "Unable to load personal query history."
                );

            }

        } finally {

            if (
                workspaceActive.current &&
                requestId === historyRequestId.current
            ) {

                setHistoryLoading(false);

            }

        }

    }, []);


useEffect(() => {

        workspaceActive.current = true;

        refreshMetadata();
        refreshHistory();

        return () => {

            workspaceActive.current = false;

            metadataRequestId.current += 1;
            historyRequestId.current += 1;

        };

    }, [refreshMetadata, refreshHistory]);


    // =====================================
    // UPDATE QUESTION
    // =====================================

    function handleQuestionChange(value) {

        setQuestion(value);

        setQueryError("");

    }


    // =====================================
    // RECORD QUERY HISTORY
    // =====================================




    // =====================================
    // EXECUTE NATURAL LANGUAGE QUERY
    // =====================================

    async function handleExecute(inputQuestion) {

        const normalizedQuestion =
            inputQuestion.trim();

        if (
            !normalizedQuestion ||
            normalizedQuestion.length > 1000 ||
            queryInProgress.current
        ) {
            return;
        }

        queryInProgress.current = true;

        setQuestion(normalizedQuestion);

        setActivePage("query");

        setQueryLoading(true);

        setQueryError("");

        setResponse(null);

        

        try {

            const data = await executeQuery(
                normalizedQuestion
            );

            if (!workspaceActive.current) {
                return;
            }

            const entry = data;

            setResponse(entry);

            await refreshHistory();

        } catch (error) {

            if (!workspaceActive.current) {
                return;
            }

            const errorMessage =
                error.message ||
                "Unable to complete the request.";

            setQueryError(errorMessage);

            

        } finally {

            queryInProgress.current = false;

            if (workspaceActive.current) {

                setQueryLoading(false);

            }

        }

    }


    // =====================================
    // CLEAR CURRENT QUERY
    // =====================================

    function handleClear() {

        if (queryInProgress.current) {
            return;
        }

        setQuestion("");

        setResponse(null);

        setQueryError("");

    }


    // =====================================
    // OPEN PREVIOUS QUERY RESULT
    // =====================================

    async function handleOpenHistory(entry) {

        if (queryInProgress.current) {
            return;
        }

        queryInProgress.current = true;

        setQuestion(entry.question);
        setResponse(null);
        setQueryError("");
        setActivePage("query");
        setQueryLoading(true);

        try {

            const result = await getHistoryEntry(entry.id);

            if (workspaceActive.current) {
                setResponse(result);
            }

        } catch (error) {

            if (workspaceActive.current) {

                setQueryError(
                    error.message || "Unable to reopen result."
                );

                await refreshHistory();

            }

        } finally {

            queryInProgress.current = false;

            if (workspaceActive.current) {
                setQueryLoading(false);
            }

        }

    }


    async function handleHistoryAction(action) {

        if (
            queryInProgress.current ||
            !response?.id
        ) {
            return;
        }

        if (
            action === "delete" &&
            !window.confirm(
                "Delete this result from your personal history?"
            )
        ) {
            return;
        }

        const entryId = response.id;

        queryInProgress.current = true;

        setQueryLoading(true);
        setHistoryError("");

        try {

            if (action === "delete") {

                await deleteHistoryEntry(entryId);

                if (workspaceActive.current) {

                    setResponse(previous => ({
                        ...previous,
                        id: null,
                        saved: false,
                        history_warning: "Removed from query history."
                    }));

                }

            } else {

                const data = await setHistorySaved(
                    entryId,
                    !response.saved
                );

                if (workspaceActive.current) {

                    setResponse(previous => ({
                        ...previous,
                        saved: data.saved,
                        id: data.retained ? entryId : null,
                        history_warning: data.retained
                            ? null
                            : "Result is outside the retained history limit."
                    }));

                }

            }

            if (workspaceActive.current) {
                await refreshHistory();
            }

        } catch (error) {

            if (workspaceActive.current) {

                setHistoryError(
                    error.message ||
                    "Unable to update query history."
                );

            }

        } finally {

            queryInProgress.current = false;

            if (workspaceActive.current) {
                setQueryLoading(false);
            }

        }

    }


    // =====================================
    // START NEW QUERY
    // =====================================

    function handleNewQuery() {

        handleClear();

        setActivePage("query");

    }


    // =====================================
    // PAGE NAVIGATION
    // =====================================

    function handleNavigation(page) {

        setActivePage(page);

        setProfileOpen(false);

    }


    // =====================================
    // RECENT QUERIES
    // =====================================

    const recentQueries = history.slice(0, 5);

    const savedCount = history.filter(
        entry => entry.saved
    ).length;

    const visibleHistory = savedOnly
        ? history.filter(entry => entry.saved)
        : history;


    return (

        <div
            className={`workspace-layout ${
                collapsed ? "sidebar-collapsed" : ""
            }`}
        >

            {/* SIDEBAR */}

            <aside className="workspace-sidebar">

                <div className="sidebar-brand">

                    <Brand compact={collapsed} />

                </div>

                <div className="sidebar-content">

                    {!collapsed && (

                        <div className="sidebar-label">
                            WORKSPACE
                        </div>

                    )}

                    <nav
                        className="sidebar-navigation"
                        aria-label="Workspace navigation"
                    >

                        {navigation.map((item) => {

                            const Icon = item.icon;

                            return (

                                <button
                                    type="button"
                                    key={item.id}
                                    title={item.label}
                                    aria-label={item.label}
                                    aria-current={
                                        activePage === item.id
                                            ? "page"
                                            : undefined
                                    }
                                    className={`nav-item ${
                                        activePage === item.id
                                            ? "nav-active"
                                            : ""
                                    }`}
                                    onClick={() =>
                                        handleNavigation(item.id)
                                    }
                                >

                                    <Icon size={19} />

                                    {!collapsed && (
                                        <span>{item.label}</span>
                                    )}

                                </button>

                            );

                        })}

                    </nav>

                </div>

                <div className="sidebar-footer">

                    {!collapsed && (

                        <div className="sidebar-security">

                            <ShieldCheck size={19} />

                            <div>

                                <strong>
                                    Read-only workspace
                                </strong>

                                <p>
                                    Restricted database access
                                </p>

                            </div>

                        </div>

                    )}

                    <button
                        type="button"
                        className="nav-item logout-button"
                        onClick={onLogout}
                        title="Sign out"
                        aria-label="Sign out"
                    >

                        <LogOut size={19} />

                        {!collapsed && <span>Sign out</span>}

                    </button>

                </div>

            </aside>


            {/* MAIN WORKSPACE */}

            <div className="workspace-main">


                {/* HEADER */}

                <header className="workspace-header">

                    <div className="header-left">

                        <button
                            type="button"
                            className="icon-button"
                            aria-label={
                                collapsed
                                    ? "Expand sidebar"
                                    : "Collapse sidebar"
                            }
                            aria-expanded={!collapsed}
                            onClick={() =>
                                setCollapsed(!collapsed)
                            }
                        >

                            {collapsed
                                ? <PanelLeftOpen size={21} />
                                : <PanelLeftClose size={21} />
                            }

                        </button>

                        <div className="header-breadcrumb">

                            <span>Workspace</span>

                            <span>/</span>

                            <strong>
                                {currentPage.label}
                            </strong>

                        </div>

                    </div>


                    <div className="header-right">

                        <div className="workspace-environment">

                            <span
                                className={`status-dot ${
                                    backendConnected === true
                                        ? "status-online"
                                        : "status-unknown"
                                }`}
                            />

                            <span>

                                {backendConnected === true

                                    ? "Backend connected"

                                    : backendConnected === false

                                        ? "Backend unavailable"

                                        : "Checking backend"

                                }

                            </span>

                        </div>


                        {/* PROFILE MENU */}

                        <div className="profile-container">

                            <button
                                type="button"
                                className="profile-button"
                                aria-label="Account menu"
                                aria-expanded={profileOpen}
                                onClick={() =>
                                    setProfileOpen(!profileOpen)
                                }
                            >

                                <div className="profile-avatar">

                                    {profile.name
                                        .charAt(0)
                                        .toUpperCase()}

                                </div>

                                <div className="profile-text">

                                    <strong>
                                        {profile.name}
                                    </strong>

                                    <span>
                                        {profile.email}
                                    </span>

                                </div>

                                <ChevronDown size={16} />

                            </button>

                            {profileOpen && (

                                <div className="profile-dropdown">

                                    <p>{profile.email}</p>

                                    <button
                                        type="button"
                                        onClick={onLogout}
                                    >

                                        <LogOut size={16} />

                                        Sign out

                                    </button>

                                </div>

                            )}

                        </div>

                    </div>

                </header>


                {/* MAIN PAGE CONTENT */}

                <main className="workspace-content">


                    {/* OVERVIEW DASHBOARD */}

                    {activePage === "overview" && (

                        <>

                            <div className="page-heading">

                                <div>

                                    <div className="page-eyebrow">

                                        INTELLIGENCE OVERVIEW

                                    </div>

                                    <h1>

                                        Welcome back, {profile.name}

                                    </h1>

                                    <p>

                                        Explore your database and
                                        monitor query activity.

                                    </p>

                                </div>

                                <button
                                    type="button"
                                    className="primary-button"
                                    onClick={handleNewQuery}
                                >

                                    <Sparkles size={18} />

                                    New query

                                    <ArrowUpRight size={17} />

                                </button>

                            </div>


                            {/* QUICK QUERY PANEL */}

                            <section className="welcome-banner">

                                <div
                                    className="welcome-content"
                                    style={{ width: "100%" }}
                                >

                                    <div className="welcome-tag">

                                        <Sparkles size={15} />

                                        AI DATABASE ASSISTANT

                                    </div>

                                    <h2>

                                        Ask your data anything.

                                    </h2>

                                    <p>

                                        Transform natural-language
                                        questions into database insights.

                                    </p>

                                    <form
                                        className="query-form"
                                        style={{ marginTop: 20 }}
                                        onSubmit={(event) => {

                                            event.preventDefault();

                                            handleExecute(question);

                                        }}
                                    >

                                        <textarea
                                            className="query-textarea"
                                            aria-label="Quick query"
                                            placeholder="Ask a question about your data..."
                                            value={question}
                                            maxLength={1000}
                                            disabled={queryLoading}
                                            rows={2}
                                            onChange={(event) =>
                                                handleQuestionChange(
                                                    event.target.value
                                                )
                                            }
                                        />

                                        <div className="query-actions">

                                            <button
                                                type="submit"
                                                className="primary-button"
                                                disabled={
                                                    !question.trim() ||
                                                    queryLoading
                                                }
                                            >

                                                {queryLoading

                                                    ? (
                                                        <LoaderCircle
                                                            size={17}
                                                            className="rotating"
                                                        />
                                                    )

                                                    : <Send size={17} />

                                                }

                                                {queryLoading
                                                    ? "Processing..."
                                                    : "Execute query"
                                                }

                                            </button>

                                        </div>

                                    </form>

                                </div>

                                <div
                                    className="welcome-illustration"
                                    aria-hidden="true"
                                >

                                    <Database size={100} />

                                </div>

                            </section>


                            {/* BACKEND ERROR NOTICE */}

                            {metadataError && (

                                <div className="analytics-panel">

                                    <div className="panel-heading">

                                        <div>

                                            <h3>

                                                System information unavailable

                                            </h3>

                                            <p>{metadataError}</p>

                                        </div>

                                        <CircleAlert size={20} />

                                    </div>

                                    <button
                                        type="button"
                                        className="secondary-button"
                                        disabled={metadataLoading}
                                        onClick={refreshMetadata}
                                    >

                                        <RefreshCw
                                            size={16}
                                            className={
                                                metadataLoading
                                                    ? "rotating"
                                                    : ""
                                            }
                                        />

                                        Retry connection

                                    </button>

                                </div>

                            )}


                            {/* DYNAMIC ANALYTICS */}

                            <p style={{
                                color: "#94a3b8",
                                fontSize: "12px",
                                marginBottom: "12px"
                            }}>
                                Personal analytics are based on
                                your retained query history.
                            </p>

                            <Analytics
                                history={history}
                                systemStatus={systemStatus}
                                schemaSummary={schemaSummary}
                                loading={metadataLoading || historyLoading}
                                onRefresh={refreshMetadata}
                            />


                            {/* RECENT QUERIES */}

                            <section className="history-panel">

                                <div className="panel-heading">

                                    <div>

                                        <h3>Recent queries</h3>

                                        <p>

                                            Latest recorded workspace requests

                                        </p>

                                    </div>

                                    <button
                                        type="button"
                                        className="secondary-button"
                                        onClick={() =>
                                            handleNavigation("history")
                                        }
                                    >

                                        View all

                                        <ArrowUpRight size={15} />

                                    </button>

                                </div>

                                {recentQueries.length > 0 ? (

                                    <HistoryTable
                                        entries={recentQueries}
                                        onOpen={handleOpenHistory}
                                        loading={queryLoading}
                                    />

                                ) : (

                                    <div className="history-empty">

                                        <History size={32} />

                                        <h3>No recent queries</h3>

                                        <p>

                                            Submit your first question
                                            to begin recording activity.

                                        </p>

                                    </div>

                                )}

                            </section>

                        </>

                    )}


                    <HistoryNotice
                        error={historyError}
                        onRetry={refreshHistory}
                        loading={historyLoading}
                    />

                    {/* QUERY WORKSPACE */}

                    {activePage === "query" && (

                        <>
                            <ResultHistoryControls
                                response={response}
                                loading={queryLoading}
                                onAction={handleHistoryAction}
                            />

                            <QueryWorkspace
                            question={question}
                            onQuestionChange={handleQuestionChange}
                            onExecute={handleExecute}
                            onClear={handleClear}
                            response={response}
                            loading={queryLoading}
                            error={queryError}
                        />
                        </>

                    )}


                    {/* QUERY HISTORY */}

                    {activePage === "history" && (

                        <>

                            <HistoryToolbar
                                savedOnly={savedOnly}
                                setSavedOnly={setSavedOnly}
                                savedCount={savedCount}
                                loading={historyLoading}
                                onRefresh={refreshHistory}
                            />

                            <QueryHistory
                                history={visibleHistory}
                                onOpen={handleOpenHistory}
                                loading={
                                    queryLoading || historyLoading
                                }
                            />

                        </>

                    )}


                    {/* ADMINISTRATION */}

                    {activePage === "admin" && isAdmin && (

                        <Admin />

                    )}

                    {/* SETTINGS PAGE */}

                    {activePage === "settings" && (

                        <Settings
                            profile={profile}
                            systemStatus={systemStatus}
                            schemaSummary={schemaSummary}
                            configuration={configuration}
                            backendConnected={backendConnected}
                            loading={metadataLoading}
                            onRefresh={refreshMetadata}
                            metadataError={metadataError}
                        />

                    )}

                </main>

            </div>

        </div>

    );

}
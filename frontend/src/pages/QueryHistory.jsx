import React, { useMemo, useState } from "react";

import {
    History,
    Search,
    Filter,
    ArrowUpRight,
    Clock3,
    CheckCircle2,
    CircleAlert,
    XCircle,
    Database,
    Inbox,
    HelpCircle
} from "lucide-react";

import {
    formatLatency,
    formatNumber
} from "../lib/analytics.js";


// =========================================
// QUERY STATUS CONFIGURATION
// =========================================

const statusConfig = {

    executed: {
        label: "Executed",
        tone: "success",
        icon: CheckCircle2
    },

    rejected: {
        label: "Rejected",
        tone: "danger",
        icon: XCircle
    },

    failed: {
        label: "Failed",
        tone: "danger",
        icon: XCircle
    },

    clarification_required: {
        label: "Clarification required",
        tone: "info",
        icon: HelpCircle
    },

    review_required: {
        label: "Review required",
        tone: "warning",
        icon: CircleAlert
    },

    connection_error: {
        label: "Connection error",
        tone: "danger",
        icon: CircleAlert
    }

};


// =========================================
// TIMESTAMP FORMATTER
// =========================================

function formatTimestamp(timestamp) {

    if (!timestamp) {

        return "—";

    }

    const date = new Date(timestamp);

    if (Number.isNaN(date.getTime())) {

        return "—";

    }

    return new Intl.DateTimeFormat("en-IN", {

        day: "2-digit",
        month: "short",
        year: "numeric",

        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",

        hour12: true

    }).format(date);

}


// =========================================
// PLANNING METHOD FORMATTER
// =========================================

function formatPlanningMethod(method) {

    if (method === "python") {

        return "Python";

    }

    if (method === "llm") {

        return "LLM";

    }

    return "—";

}


// =========================================
// QUERY STATUS COMPONENT
// =========================================

function QueryStatus({ status }) {

    const config = statusConfig[status] ?? {

        label: "Unknown",
        tone: "neutral",
        icon: CircleAlert

    };

    const Icon = config.icon;


    return (

        <span
            className={`history-status history-status-${config.tone}`}
        >

            <Icon size={14} />

            {config.label}

        </span>

    );

}


// =========================================
// REUSABLE HISTORY TABLE
// =========================================

export function HistoryTable({

    entries = [],

    onOpen,

    loading = false

}) {

    return (

        <div className="history-table-wrapper">

            <table className="history-table">

                <thead>

                    <tr>

                        <th>Question</th>

                        <th>Status</th>

                        <th>Latency</th>

                        <th>Planning</th>

                        <th>Rows</th>

                        <th>Executed at</th>

                        <th>Action</th>

                    </tr>

                </thead>


                <tbody>

                    {entries.map((entry) => (

                        <tr key={entry.id}>


                            {/* QUESTION */}

                            <td>

                                <div
                                    className="history-question"
                                    title={entry.question}
                                >

                                    {entry.question}

                                </div>

                            </td>


                            {/* EXECUTION STATUS */}

                            <td>

                                <QueryStatus
                                    status={entry.status}
                                />

                            </td>


                            {/* PIPELINE LATENCY */}

                            <td>

                                <div className="history-latency">

                                    <Clock3 size={14} />

                                    {formatLatency(
                                        entry.pipeline_latency_ms
                                    )}

                                </div>

                            </td>


                            {/* PLANNING METHOD */}

                            <td>

                                <span
                                    className={
                                        "history-planning-method"
                                    }
                                >

                                    {formatPlanningMethod(
                                        entry.planning_method
                                    )}

                                </span>

                            </td>


                            {/* RETURNED RECORDS */}

                            <td>

                                <div className="history-row-count">

                                    <Database size={14} />

                                    {formatNumber(
                                        entry.result?.row_count
                                    )}

                                </div>

                            </td>


                            {/* EXECUTION TIMESTAMP */}

                            <td>

                                <span className="history-timestamp">

                                    {formatTimestamp(
                                        entry.timestamp
                                    )}

                                </span>

                            </td>


                            {/* REOPEN PREVIOUS RESULT */}

                            <td>

                                <button
                                    type="button"
                                    className="history-open-button"
                                    disabled={loading || !onOpen}
                                    title="Open previous query result"
                                    aria-label={
                                        `Open result for ${entry.question}`
                                    }
                                    onClick={() => {

                                        onOpen(entry);

                                    }}
                                >

                                    View

                                    <ArrowUpRight size={15} />

                                </button>

                            </td>

                        </tr>

                    ))}

                </tbody>

            </table>

        </div>

    );

}


// =========================================
// MAIN QUERY HISTORY PAGE
// =========================================

export default function QueryHistory({

    history = [],

    onOpen,

    loading = false

}) {

    const [search, setSearch] = useState("");

    const [statusFilter, setStatusFilter] =
        useState("all");


    // =====================================
    // DYNAMIC SEARCH AND FILTERING
    // =====================================

    const filteredHistory = useMemo(() => {

        const searchTerm = search.trim().toLowerCase();


        return [...history]

            .filter((entry) => {

                const matchesSearch =

                    !searchTerm ||

                    entry.question
                        ?.toLowerCase()
                        .includes(searchTerm);


                const matchesStatus =

                    statusFilter === "all" ||

                    entry.status === statusFilter;


                return matchesSearch && matchesStatus;

            })

            .sort(

                (first, second) =>

                    new Date(second.timestamp) -

                    new Date(first.timestamp)

            );

    }, [history, search, statusFilter]);


    function resetFilters() {

        setSearch("");

        setStatusFilter("all");

    }


    return (

        <div className="history-page">


            {/* PAGE HEADER */}

            <div className="page-heading">

                <div>

                    <div className="page-eyebrow">

                        WORKSPACE ACTIVITY

                    </div>

                    <h1>Query History</h1>

                    <p>

                        Explore previous requests,
                        execution outcomes and
                        database results.

                    </p>

                </div>

            </div>


            {/* HISTORY PANEL */}

            <section className="history-panel">

                <div className="history-panel-heading">

                    <div className="history-heading-content">

                        <div className="history-heading-icon">

                            <History size={23} />

                        </div>


                        <div>

                            <h2>Recorded queries</h2>

                            <p>

                                {formatNumber(history.length)}

                                {" requests recorded in this session"}

                            </p>

                        </div>

                    </div>

                </div>


                {/* SEARCH AND FILTER CONTROLS */}

                <div className="history-toolbar">

                    <div className="history-search">

                        <Search size={18} />

                        <input
                            type="search"
                            placeholder="Search previous questions..."
                            aria-label="Search query history"
                            value={search}
                            onChange={(event) => {

                                setSearch(event.target.value);

                            }}
                        />

                    </div>


                    <div className="history-filter">

                        <Filter size={16} />

                        <select
                            value={statusFilter}
                            aria-label="Filter queries by status"
                            onChange={(event) => {

                                setStatusFilter(
                                    event.target.value
                                );

                            }}
                        >

                            <option value="all">

                                All statuses

                            </option>


                            {Object.entries(statusConfig).map(

                                ([status, config]) => (

                                    <option
                                        key={status}
                                        value={status}
                                    >

                                        {config.label}

                                    </option>

                                )

                            )}

                        </select>

                    </div>


                    {(search || statusFilter !== "all") && (

                        <button
                            type="button"
                            className="secondary-button"
                            onClick={resetFilters}
                        >

                            Reset filters

                        </button>

                    )}

                </div>


                {/* HISTORY RESULTS */}

                {filteredHistory.length > 0 ? (

                    <HistoryTable

                        entries={filteredHistory}

                        onOpen={onOpen}

                        loading={loading}

                    />

                ) : (

                    <div className="history-empty">

                        <Inbox size={38} />

                        <h3>

                            {history.length === 0

                                ? "No query history yet"

                                : "No matching queries"

                            }

                        </h3>

                        <p>

                            {history.length === 0

                                ? "Your submitted questions and their results will appear here."

                                : "Try a different search term or change the status filter."

                            }

                        </p>


                        {history.length > 0 && (

                            <button
                                type="button"
                                className="secondary-button"
                                onClick={resetFilters}
                            >

                                Reset filters

                            </button>

                        )}

                    </div>

                )}


                {/* HISTORY FOOTER */}

                <div className="history-footer">

                    <span>

                        Showing{" "}

                        {formatNumber(
                            filteredHistory.length
                        )}

                        {" of "}

                        {formatNumber(history.length)}

                        {" requests"}

                    </span>

                    <span>

                        Session history · Newest first

                    </span>

                </div>

            </section>

        </div>

    );

}
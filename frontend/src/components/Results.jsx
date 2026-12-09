import React, { useState } from "react";

import {
    Table2,
    BarChart3,
    Code2,
    Download,
    Copy,
    Check,
    Clock3,
    Database,
    ChevronLeft,
    ChevronRight,
    CheckCircle2,
    CircleAlert
} from "lucide-react";

import {
    formatLatency,
    formatNumber
} from "../lib/analytics.js";


// =========================================
// CONFIGURATION
// =========================================

const PAGE_SIZE = 10;

const MAX_CHART_ROWS = 12;

const STATUS_LABELS = {
    executed: "Executed successfully",
    rejected: "Query rejected",
    failed: "Execution failed",
    clarification_required: "Clarification required",
    review_required: "Review required",
    connection_error: "Connection error"
};


// =========================================
// CELL VALUE FORMATTER
// =========================================

function formatCell(value) {

    if (value === null || value === undefined) {

        return "NULL";

    }

    if (typeof value === "object") {

        return JSON.stringify(value);

    }

    return String(value);

}


// =========================================
// COLUMN NAME FORMATTER
// =========================================

function formatColumnName(column) {

    return column
        .replaceAll("_", " ")
        .replace(/\b\w/g, (letter) => letter.toUpperCase());

}


// =========================================
// CSV VALUE SANITIZATION
// =========================================

function escapeCSV(value) {

    let text = value === null || value === undefined

        ? ""

        : formatCell(value);


    // Protect against spreadsheet formula injection.

    if (
        typeof value !== "number" &&
        /^[\s]*[=+\-@]|^[\t\r\n]/.test(text)
    ) {

        text = "'" + text;

    }

    return `"${text.replaceAll('"', '""')}"`;

}


// =========================================
// CSV EXPORT
// =========================================

function downloadCSV(columns, rows) {

    const header = columns
        .map(escapeCSV)
        .join(",");

    const records = rows.map((row) =>

        columns.map(
            (column) => escapeCSV(row[column])
        ).join(",")

    );

    const csv = [header, ...records].join("\r\n");

    const blob = new Blob(
        ["\uFEFF", csv],
        {
            type: "text/csv;charset=utf-8;"
        }
    );

    const url = URL.createObjectURL(blob);

    const link = document.createElement("a");

    link.href = url;

    link.download =
        `querymind-results-${Date.now()}.csv`;

    document.body.appendChild(link);

    link.click();

    link.remove();

    setTimeout(() => {

        URL.revokeObjectURL(url);

    }, 1000);

}


// =========================================
// NUMERIC VALUE DETECTION
// =========================================

function isNumeric(value) {

    if (typeof value === "number") {

        return Number.isFinite(value);

    }

    if (typeof value !== "string") {

        return false;

    }

    return (
        /^[+-]?(?:\d+(?:\.\d+)?|\.\d+)$/
            .test(value.trim()) &&
        Number.isFinite(Number(value))
    );

}


// =========================================
// AUTOMATIC CHART DATA SELECTION
// =========================================

function buildChartData(columns, rows) {

    if (rows.length < 2) {

        return null;

    }

    const categoryColumn = columns.find(
        (column) => {

            const labels = rows.map(
                (row) => row[column]
            );

            return (

                labels.every(
                    (value) =>
                        typeof value === "string" &&
                        value.trim() !== "" &&
                        !isNumeric(value)
                ) &&

                new Set(labels).size === labels.length

            );

        }
    );

    const numericColumn = columns.find(
        (column) => {

            // Avoid plotting identifier columns.

            if (/(^|_)id($|_)/i.test(column)) {

                return false;

            }

            return rows.every(
                (row) =>
                    isNumeric(row[column]) &&
                    Number(row[column]) >= 0
            );

        }
    );


    if (!categoryColumn || !numericColumn) {

        return null;

    }


    return {

        categoryColumn,

        numericColumn,

        totalRows: rows.length,

        data: rows.slice(0, MAX_CHART_ROWS).map(
            (row) => ({

                label: String(row[categoryColumn]),

                value: Number(row[numericColumn])

            })
        )

    };

}


// =========================================
// DYNAMIC RESULT CHART
// =========================================

function ResultChart({ chart }) {

    if (!chart) {

        return (

            <div className="result-empty">

                <BarChart3 size={32} />

                <h3>No suitable chart available</h3>

                <p>
                    This result does not contain a suitable
                    combination of distinct labels and
                    non-negative numeric values.
                </p>

            </div>

        );

    }


    const maxValue = Math.max(

        ...chart.data.map((item) => item.value),

        1

    );


    return (

        <div className="result-chart">

            <div className="result-chart-heading">

                <h3>
                    {formatColumnName(chart.numericColumn)}
                    {" by "}
                    {formatColumnName(chart.categoryColumn)}
                </h3>

                <p>
                    Showing {chart.data.length} of{" "}
                    {chart.totalRows} returned rows
                </p>

            </div>


            <div className="result-bars">

                {chart.data.map((item, index) => (

                    <div
                        className="result-bar-row"
                        key={index}
                    >

                        <div className="result-bar-label">

                            <span title={item.label}>
                                {item.label}
                            </span>

                            <strong>
                                {formatNumber(item.value)}
                            </strong>

                        </div>


                        <div className="result-bar-track">

                            <div
                                className="result-bar-fill"
                                style={{
                                    width:
                                        `${item.value / maxValue * 100}%`
                                }}
                                title={
                                    `${item.label}: ${item.value}`
                                }
                            />

                        </div>

                    </div>

                ))}

            </div>

        </div>

    );

}


// =========================================
// PAGINATED RESULT TABLE
// =========================================

function ResultTable({ columns, rows }) {

    const [page, setPage] = useState(1);

    const totalPages = Math.max(
        1,
        Math.ceil(rows.length / PAGE_SIZE)
    );

    const currentPage = Math.min(
        page,
        totalPages
    );

    const start = (currentPage - 1) * PAGE_SIZE;

    const end = Math.min(
        start + PAGE_SIZE,
        rows.length
    );

    const visibleRows = rows.slice(start, end);


    if (!rows.length) {

        return (

            <div className="result-empty">

                <Database size={32} />

                <h3>No records found</h3>

                <p>
                    The query executed successfully,
                    but no rows matched your conditions.
                </p>

            </div>

        );

    }


    return (

        <>

            <div className="result-table-wrapper">

                <table className="result-table">

                    <thead>

                        <tr>

                            <th>#</th>

                            {columns.map((column) => (

                                <th key={column}>

                                    {formatColumnName(column)}

                                </th>

                            ))}

                        </tr>

                    </thead>


                    <tbody>

                        {visibleRows.map((row, index) => (

                            <tr key={start + index}>

                                <td>{start + index + 1}</td>

                                {columns.map((column) => (

                                    <td
                                        key={column}
                                        title={formatCell(row[column])}
                                    >

                                        {formatCell(row[column])}

                                    </td>

                                ))}

                            </tr>

                        ))}

                    </tbody>

                </table>

            </div>


            <div className="table-pagination">

                <span>

                    Showing {start + 1}–{end} of{" "}
                    {formatNumber(rows.length)} records

                </span>


                <div className="pagination-controls">

                    <button
                        type="button"
                        className="icon-button"
                        disabled={currentPage === 1}
                        aria-label="Previous page"
                        onClick={() => {

                            setPage(currentPage - 1);

                        }}
                    >

                        <ChevronLeft size={17} />

                    </button>


                    <span>

                        {currentPage} / {totalPages}

                    </span>


                    <button
                        type="button"
                        className="icon-button"
                        disabled={currentPage === totalPages}
                        aria-label="Next page"
                        onClick={() => {

                            setPage(currentPage + 1);

                        }}
                    >

                        <ChevronRight size={17} />

                    </button>

                </div>

            </div>

        </>

    );

}


// =========================================
// GENERATED SQL VIEWER
// =========================================

function SQLViewer({ sql }) {

    const [copied, setCopied] = useState(false);

    const [copyError, setCopyError] = useState("");


    async function copySQL() {

        try {

            await navigator.clipboard.writeText(sql);

            setCopied(true);

            setCopyError("");

        } catch {

            setCopied(false);

            setCopyError(
                "Unable to copy automatically. Select and copy the SQL manually."
            );

        }

    }


    if (!sql) {

        return (

            <div className="result-empty">

                <Code2 size={32} />

                <p>No generated SQL is available.</p>

            </div>

        );

    }


    return (

        <div className="sql-viewer">

            <div className="sql-toolbar">

                <span>PostgreSQL</span>

                <button
                    type="button"
                    className="secondary-button"
                    onClick={copySQL}
                >

                    {copied

                        ? <Check size={15} />

                        : <Copy size={15} />

                    }

                    {copied ? "Copied" : "Copy SQL"}

                </button>

            </div>


            <pre>

                <code>{sql}</code>

            </pre>


            {copyError && (

                <p role="alert">{copyError}</p>

            )}


            <div className="sql-footer">

                Generated SQL may contain bound
                parameter placeholders. Parameter values
                are handled by the backend.

            </div>

        </div>

    );

}


// =========================================
// MAIN RESULTS COMPONENT
// =========================================

export default function Results({ response }) {

    const [activeTab, setActiveTab] = useState("table");


    if (!response) {

        return null;

    }


    const executed = response.status === "executed";

    const result = response.result;

    const columns = result?.columns ?? [];

    const rows = result?.rows ?? [];

    const chart = buildChartData(columns, rows);


    const tabs = [

        {
            id: "table",
            label: "Table",
            icon: Table2
        },

        {
            id: "chart",
            label: "Visualization",
            icon: BarChart3
        },

        {
            id: "sql",
            label: "Generated SQL",
            icon: Code2
        }

    ];


    return (

        <section className="results-panel">


            {/* QUERY STATUS */}

            <div className="results-header">

                <div
                    className={`result-status ${
                        executed
                            ? "result-success"
                            : "result-notice"
                    }`}
                >

                    {executed

                        ? <CheckCircle2 size={21} />

                        : <CircleAlert size={21} />

                    }


                    <div>

                        <h3>

                            {STATUS_LABELS[response.status]
                                ?? response.status}

                        </h3>

                        <p>{response.question}</p>

                    </div>

                </div>


                {executed && rows.length > 0 && (

                    <button
                        type="button"
                        className="secondary-button"
                        onClick={() => {

                            downloadCSV(columns, rows);

                        }}
                    >

                        <Download size={16} />

                        Export CSV

                    </button>

                )}

            </div>


            {/* UNSUCCESSFUL OR INCOMPLETE QUERY */}

            {!executed && (

                <div className="result-message">

                    <p>

                        {response.reason ??
                            "The request could not be executed."}

                    </p>

                </div>

            )}


            {/* SUCCESSFUL QUERY METADATA */}

            {executed && (

                <>

                    <div className="result-metadata">

                        <div className="result-meta-item">

                            <Database size={16} />

                            <div>

                                <span>Rows returned</span>

                                <strong>

                                    {formatNumber(
                                        result?.row_count
                                    )}

                                </strong>

                            </div>

                        </div>


                        <div className="result-meta-item">

                            <Clock3 size={16} />

                            <div>

                                <span>Pipeline latency</span>

                                <strong>

                                    {formatLatency(
                                        response.pipeline_latency_ms
                                    )}

                                </strong>

                            </div>

                        </div>


                        <div className="result-meta-item">

                            <Clock3 size={16} />

                            <div>

                                <span>SQL execution</span>

                                <strong>

                                    {formatLatency(
                                        result?.execution_time_ms
                                    )}

                                </strong>

                            </div>

                        </div>


                        <div className="result-meta-item">

                            <Code2 size={16} />

                            <div>

                                <span>Planning method</span>

                                <strong>

                                    {response.planning_method === "llm"

                                        ? "LLM"

                                        : response.planning_method === "python"

                                            ? "Python"

                                            : "—"

                                    }

                                </strong>

                            </div>

                        </div>

                    </div>


                    {/* RESULT NAVIGATION */}

                    <div className="result-tabs">

                        {tabs.map((tab) => {

                            const Icon = tab.icon;

                            return (

                                <button
                                    type="button"
                                    key={tab.id}
                                    className={`result-tab ${
                                        activeTab === tab.id
                                            ? "result-tab-active"
                                            : ""
                                    }`}
                                    aria-pressed={activeTab === tab.id}
                                    onClick={() => {

                                        setActiveTab(tab.id);

                                    }}
                                >

                                    <Icon size={17} />

                                    {tab.label}

                                </button>

                            );

                        })}

                    </div>


                    {/* SELECTED RESULT VIEW */}

                    <div className="result-content">

                        {activeTab === "table" && (

                            <ResultTable
                                columns={columns}
                                rows={rows}
                            />

                        )}


                        {activeTab === "chart" && (

                            <ResultChart chart={chart} />

                        )}


                        {activeTab === "sql" && (

                            <SQLViewer sql={response.sql} />

                        )}

                    </div>

                </>

            )}

        </section>

    );

}
import React, { useMemo } from "react";

import {
    Activity,
    Clock3,
    CheckCircle2,
    Database,
    BarChart3,
    ShieldCheck,
    GitBranch,
    Layers,
    Table2,
    Columns3,
    RefreshCw,
    BrainCircuit
} from "lucide-react";

import {
    calculateAnalytics,
    formatLatency,
    formatPercentage,
    formatNumber
} from "../lib/analytics.js";


// =========================================
// REUSABLE KPI CARD
// =========================================

function MetricCard({
    icon: Icon,
    label,
    value,
    description,
    tone = "teal"
}) {

    return (

        <article className={`metric-card metric-${tone}`}>

            <div className="metric-header">

                <span>{label}</span>

                <div className="metric-icon">
                    <Icon size={19} />
                </div>

            </div>

            <div className="metric-value">
                {value}
            </div>

            <p className="metric-description">
                {description}
            </p>

        </article>

    );

}


// =========================================
// EMPTY CHART STATE
// =========================================

function EmptyChart({ message }) {

    return (

        <div className="chart-empty">

            <BarChart3 size={32} />

            <span>{message}</span>

        </div>

    );

}


// =========================================
// DYNAMIC LATENCY GRAPH
// =========================================

function LatencyChart({ data }) {

    if (!data.length) {

        return (
            <EmptyChart
                message="Submit a query to view latency measurements."
            />
        );

    }


    const width = 640;
    const height = 240;

    const padding = {
        top: 24,
        right: 24,
        bottom: 35,
        left: 75
    };


    const chartWidth =
        width - padding.left - padding.right;

    const chartHeight =
        height - padding.top - padding.bottom;


    const maxLatency = Math.max(
        ...data.map((item) => item.latency),
        1
    ) * 1.15;


    const points = data.map((item, index) => ({

        x: data.length === 1

            ? padding.left + chartWidth / 2

            : padding.left +
              (index / (data.length - 1)) * chartWidth,

        y: padding.top +
           chartHeight -
           (item.latency / maxLatency) * chartHeight,

        ...item

    }));


    const linePath = points.map(
        (point, index) =>
            `${index === 0 ? "M" : "L"} ${point.x} ${point.y}`
    ).join(" ");


    const baseline = height - padding.bottom;


    const areaPath = points.length > 1

        ? `${linePath}
           L ${points[points.length - 1].x} ${baseline}
           L ${points[0].x} ${baseline}
           Z`

        : null;


    const gridLines = Array.from(
        { length: 5 },
        (_, index) => index
    );


    return (

        <div className="latency-chart">

            <svg
                viewBox={`0 0 ${width} ${height}`}
                role="img"
                aria-label="Measured query pipeline latency graph"
            >

                <defs>

                    <linearGradient
                        id="latency-gradient"
                        x1="0"
                        y1="0"
                        x2="0"
                        y2="1"
                    >

                        <stop
                            offset="0%"
                            stopColor="#2dd4bf"
                            stopOpacity="0.28"
                        />

                        <stop
                            offset="100%"
                            stopColor="#2dd4bf"
                            stopOpacity="0"
                        />

                    </linearGradient>

                </defs>


                {gridLines.map((index) => {

                    const y =
                        padding.top +
                        (chartHeight / 4) * index;

                    const value =
                        maxLatency -
                        (maxLatency / 4) * index;


                    return (

                        <g key={index}>

                            <line
                                x1={padding.left}
                                y1={y}
                                x2={width - padding.right}
                                y2={y}
                                stroke="#233247"
                                strokeDasharray="4 5"
                            />

                            <text
                                x={padding.left - 12}
                                y={y + 4}
                                textAnchor="end"
                                fill="#94a3b8"
                                fontSize="10"
                            >
                                {formatLatency(value)}
                            </text>

                        </g>

                    );

                })}


                {areaPath && (

                    <path
                        d={areaPath}
                        fill="url(#latency-gradient)"
                    />

                )}


                {points.length > 1 && (

                    <path
                        d={linePath}
                        fill="none"
                        stroke="#2dd4bf"
                        strokeWidth="2.5"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                    />

                )}


                {points.map((point, index) => (

                    <circle
                        key={index}
                        cx={point.x}
                        cy={point.y}
                        r="4"
                        fill="#5eead4"
                        stroke="#0d1726"
                        strokeWidth="2"
                    >

                        <title>
                            {`${point.question}: ${formatLatency(
                                point.latency
                            )}`}
                        </title>

                    </circle>

                ))}


                {points.map((point, index) => {

                    const interval = Math.max(
                        1,
                        Math.ceil(points.length / 5)
                    );

                    if (
                        index % interval !== 0 &&
                        index !== points.length - 1
                    ) {

                        return null;

                    }

                    return (

                        <text
                            key={index}
                            x={point.x}
                            y={height - 12}
                            textAnchor="middle"
                            fill="#94a3b8"
                            fontSize="10"
                        >

                            {new Date(
                                point.timestamp
                            ).toLocaleTimeString([], {
                                hour: "2-digit",
                                minute: "2-digit",
                                hour12: false
                            })}

                        </text>

                    );

                })}

            </svg>

        </div>

    );

}


// =========================================
// DISTRIBUTION DONUT CHART
// =========================================

function DistributionChart({
    data,
    centerLabel = "Requests"
}) {

    const total = data.reduce(
        (sum, item) => sum + item.value,
        0
    );


    if (!total) {

        return (
            <EmptyChart
                message="No recorded activity yet."
            />
        );

    }


    const radius = 48;

    const circumference = 2 * Math.PI * radius;

    let offset = 0;


    return (

        <div className="distribution-chart">

            <svg
                viewBox="0 0 130 130"
                className="donut-chart"
                role="img"
                aria-label={`${centerLabel} distribution`}
            >

                <circle
                    cx="65"
                    cy="65"
                    r={radius}
                    fill="none"
                    stroke="#233247"
                    strokeWidth="15"
                />


                {data.filter(
                    (item) => item.value > 0
                ).map((item) => {

                    const length =
                        (item.value / total) * circumference;

                    const segmentOffset = offset;

                    offset += length;


                    return (

                        <circle
                            key={item.label}
                            cx="65"
                            cy="65"
                            r={radius}
                            fill="none"
                            stroke={item.color}
                            strokeWidth="15"
                            strokeDasharray={
                                `${length} ${circumference - length}`
                            }
                            strokeDashoffset={-segmentOffset}
                            transform="rotate(-90 65 65)"
                        >

                            <title>
                                {`${item.label}: ${item.value}`}
                            </title>

                        </circle>

                    );

                })}


                <text
                    x="65"
                    y="62"
                    textAnchor="middle"
                    fontSize="23"
                    fontWeight="700"
                    fill="#e8edf5"
                >
                    {total}
                </text>


                <text
                    x="65"
                    y="79"
                    textAnchor="middle"
                    fontSize="9"
                    fill="#94a3b8"
                >
                    {centerLabel}
                </text>

            </svg>


            <div className="chart-legend">

                {data.map((item) => (

                    <div
                        className="legend-item"
                        key={item.label}
                    >

                        <span
                            className="legend-dot"
                            style={{
                                background: item.color
                            }}
                        />

                        <span className="legend-label">
                            {item.label}
                        </span>

                        <strong>
                            {formatNumber(item.value)}
                        </strong>

                    </div>

                ))}

            </div>

        </div>

    );

}


// =========================================
// SCHEMA STATISTIC
// =========================================

function SchemaStat({
    icon: Icon,
    label,
    value
}) {

    return (

        <div className="schema-stat">

            <div className="schema-stat-icon">
                <Icon size={18} />
            </div>

            <div>

                <span>{label}</span>

                <strong>{formatNumber(value)}</strong>

            </div>

        </div>

    );

}


// =========================================
// MAIN ANALYTICS COMPONENT
// =========================================

export default function Analytics({

    history = [],

    systemStatus = null,

    schemaSummary = null,

    loading = false,

    onRefresh

}) {

    const analytics = useMemo(

        () => calculateAnalytics(history),

        [history]

    );


    return (

        <div className="analytics-container">


            {/* PRIMARY KPI CARDS */}

            <section className="metrics-grid">

                <MetricCard
                    icon={Activity}
                    label="Queries today"
                    value={formatNumber(
                        analytics.queriesToday
                    )}
                    description="Recorded workspace requests"
                    tone="teal"
                />

                <MetricCard
                    icon={Clock3}
                    label="Average latency"
                    value={formatLatency(
                        analytics.averageLatency
                    )}
                    description="Measured pipeline duration"
                    tone="blue"
                />

                <MetricCard
                    icon={CheckCircle2}
                    label="Successful queries"
                    value={formatNumber(
                        analytics.successfulQueries
                    )}
                    description={
                        analytics.successRate === null

                            ? "No requests evaluated"

                            : `${formatPercentage(
                                analytics.successRate
                            )} execution success rate`
                    }
                    tone="green"
                />

                <MetricCard
                    icon={Database}
                    label="Data source"
                    value={
                        schemaSummary?.database_type ?? "—"
                    }
                    description={
                        systemStatus?.workflow_initialized === true

                            ? "Workflow initialized"

                            : "Status not confirmed"
                    }
                    tone="purple"
                />

            </section>


            {/* LATENCY AND QUERY OUTCOMES */}

            <section className="analytics-chart-grid">

                <article className="analytics-panel">

                    <div className="panel-heading">

                        <div>

                            <h3>Query performance</h3>

                            <p>
                                Latest measured pipeline latencies
                            </p>

                        </div>

                        <Activity size={20} />

                    </div>


                    <LatencyChart
                        data={analytics.latencyTrend}
                    />


                    <div className="performance-summary">

                        <div>

                            <span>Minimum</span>

                            <strong>
                                {formatLatency(
                                    analytics.minimumLatency
                                )}
                            </strong>

                        </div>

                        <div>

                            <span>Average</span>

                            <strong>
                                {formatLatency(
                                    analytics.averageLatency
                                )}
                            </strong>

                        </div>

                        <div>

                            <span>Maximum</span>

                            <strong>
                                {formatLatency(
                                    analytics.maximumLatency
                                )}
                            </strong>

                        </div>

                    </div>

                </article>


                <article className="analytics-panel">

                    <div className="panel-heading">

                        <div>

                            <h3>Query outcomes</h3>

                            <p>
                                Recorded request status distribution
                            </p>

                        </div>

                        <BarChart3 size={20} />

                    </div>


                    <DistributionChart
                        data={analytics.outcomeDistribution}
                        centerLabel="Requests"
                    />

                </article>

            </section>


            {/* QUERY QUALITY */}

            <section className="analytics-panel">

                <div className="panel-heading">

                    <div>

                        <h3>Request quality</h3>

                        <p>
                            Observed validation and execution metrics
                        </p>

                    </div>

                    <ShieldCheck size={20} />

                </div>


                <div className="quality-grid">

                    <div className="quality-item">

                        <span>Execution success rate</span>

                        <strong>
                            {formatPercentage(
                                analytics.successRate
                            )}
                        </strong>

                    </div>


                    <div className="quality-item">

                        <span>SQL validation pass rate</span>

                        <strong>
                            {formatPercentage(
                                analytics.validationPassRate
                            )}
                        </strong>

                    </div>


                    <div className="quality-item">

                        <span>Repaired queries</span>

                        <strong>
                            {analytics.validationPassRate === null

                                ? "—"

                                : formatNumber(
                                    analytics.repairedQueries
                                )
                            }
                        </strong>

                    </div>


                    <div className="quality-item">

                        <span>Records returned</span>

                        <strong>
                            {formatNumber(
                                analytics.totalRecordsReturned
                            )}
                        </strong>

                    </div>

                </div>


                <div className="benchmark-notice">

                    <BrainCircuit size={17} />

                    <span>
                        Intent, planning and SQL accuracy require
                        independent benchmark evaluation.
                    </span>

                </div>

            </section>


            {/* PLANNING AND DATABASE INTELLIGENCE */}

            <section className="analytics-chart-grid">

                <article className="analytics-panel">

                    <div className="panel-heading">

                        <div>

                            <h3>Planning distribution</h3>

                            <p>
                                Python versus LLM query planning
                            </p>

                        </div>

                        <BrainCircuit size={20} />

                    </div>


                    <DistributionChart
                        data={analytics.planningDistribution}
                        centerLabel="Planned"
                    />

                </article>


                <article className="analytics-panel">

                    <div className="panel-heading">

                        <div>

                            <h3>Database intelligence</h3>

                            <p>
                                Live schema and retrieval metadata
                            </p>

                        </div>


                        <button
                            type="button"
                            className="icon-button"
                            title="Refresh database metadata"
                            aria-label="Refresh database metadata"
                            disabled={loading || !onRefresh}
                            onClick={onRefresh}
                        >

                            <RefreshCw
                                size={17}
                                className={
                                    loading ? "rotating" : ""
                                }
                            />

                        </button>

                    </div>


                    <div className="schema-grid">

                        <SchemaStat
                            icon={Table2}
                            label="Database tables"
                            value={schemaSummary?.table_count}
                        />

                        <SchemaStat
                            icon={Columns3}
                            label="Database columns"
                            value={schemaSummary?.column_count}
                        />

                        <SchemaStat
                            icon={GitBranch}
                            label="Relationships"
                            value={schemaSummary?.relationship_count}
                        />

                        <SchemaStat
                            icon={Layers}
                            label="Metadata documents"
                            value={systemStatus?.keyword_documents}
                        />

                        <SchemaStat
                            icon={Database}
                            label="Indexed vectors"
                            value={systemStatus?.indexed_vectors}
                        />

                    </div>


                    <div className="schema-footer">

                        <span
                            className={`status-dot ${
                                systemStatus?.indexes_initialized === true
                                    ? "status-online"
                                    : "status-unknown"
                            }`}
                        />

                        <span>

                            {systemStatus?.indexes_initialized === true

                                ? "Hybrid retrieval indexes initialized"

                                : "Retrieval status not confirmed"
                            }

                        </span>

                    </div>

                </article>

            </section>

        </div>

    );

}
// =========================================
// QUERYMIND AI — ANALYTICS ENGINE
// =========================================

export function calculateAnalytics(history = []) {

    const totalQueries = history.length;

    const now = new Date();


    // =========================================
    // QUERIES SUBMITTED TODAY
    // =========================================

    const queriesToday = history.filter((entry) => {

        const date = new Date(entry.timestamp);

        return date.toDateString() === now.toDateString();

    }).length;


    // =========================================
    // QUERY OUTCOMES
    // =========================================

    const successfulQueries = history.filter(
        (entry) => entry.status === "executed"
    ).length;

    const rejectedQueries = history.filter(
        (entry) => entry.status === "rejected"
    ).length;

    const failedQueries = history.filter(
        (entry) => entry.status === "failed"
    ).length;

    const clarificationQueries = history.filter(
        (entry) =>
            entry.status === "clarification_required"
    ).length;

    const reviewQueries = history.filter(
        (entry) =>
            entry.status === "review_required"
    ).length;

    const connectionErrors = history.filter(
        (entry) => entry.status === "connection_error"
    ).length;


    // =========================================
    // EXECUTION SUCCESS RATE
    // =========================================

    const successRate = totalQueries > 0

        ? (successfulQueries / totalQueries) * 100

        : null;


    // =========================================
    // PIPELINE LATENCY
    // =========================================

    const validLatencies = history

        .map((entry) => entry.pipeline_latency_ms)

        .filter(
            (latency) =>
                typeof latency === "number" &&
                Number.isFinite(latency) &&
                latency >= 0
        );


    const averageLatency = validLatencies.length > 0

        ? validLatencies.reduce(
            (sum, latency) => sum + latency,
            0
        ) / validLatencies.length

        : null;


    const minimumLatency = validLatencies.length > 0

        ? Math.min(...validLatencies)

        : null;


    const maximumLatency = validLatencies.length > 0

        ? Math.max(...validLatencies)

        : null;


    // =========================================
    // PLANNING METHOD DISTRIBUTION
    // =========================================

    const pythonQueries = history.filter(
        (entry) => entry.planning_method === "python"
    ).length;

    const llmQueries = history.filter(
        (entry) => entry.planning_method === "llm"
    ).length;


    const plannedQueries = pythonQueries + llmQueries;


    const pythonPlanningRate = plannedQueries > 0

        ? (pythonQueries / plannedQueries) * 100

        : null;


    const llmPlanningRate = plannedQueries > 0

        ? (llmQueries / plannedQueries) * 100

        : null;


    // =========================================
    // SQL VALIDATION AND REPAIR
    // =========================================

    const validationEntries = history.filter(
        (entry) =>
            ["validated", "repaired", "rejected"]
                .includes(entry.validation_status)
    );


    const validatedQueries = validationEntries.filter(
        (entry) =>
            entry.validation_status === "validated" ||
            entry.validation_status === "repaired"
    ).length;


    const repairedQueries = validationEntries.filter(
        (entry) => entry.validation_status === "repaired"
    ).length;


    const totalRepairAttempts = validationEntries.reduce(
        (sum, entry) => {

            const attempts = entry.repair_attempts;

            return sum + (
                Number.isInteger(attempts) &&
                attempts >= 0
                    ? attempts
                    : 0
            );

        },
        0
    );


    const validationPassRate = validationEntries.length > 0

        ? (
            validatedQueries / validationEntries.length
        ) * 100

        : null;


    // =========================================
    // DATABASE RECORDS RETURNED
    // =========================================

    const totalRecordsReturned = history.reduce(
        (sum, entry) => {

            if (entry.status !== "executed") {

                return sum;

            }

            const count = entry.result?.row_count;

            return sum + (
                Number.isInteger(count) && count >= 0
                    ? count
                    : 0
            );

        },
        0
    );


    // =========================================
    // LATENCY GRAPH DATA
    // =========================================

    const latencyTrend = [...history]

        .sort(
            (first, second) =>
                new Date(first.timestamp) -
                new Date(second.timestamp)
        )

        .filter(
            (entry) =>
                typeof entry.pipeline_latency_ms === "number" &&
                Number.isFinite(entry.pipeline_latency_ms) &&
                entry.pipeline_latency_ms >= 0
        )

        .slice(-20)

        .map((entry) => ({

            timestamp: entry.timestamp,

            question: entry.question,

            latency: entry.pipeline_latency_ms

        }));


    // =========================================
    // OUTCOME GRAPH DATA
    // =========================================

    const outcomeDistribution = [

        {
            label: "Executed",
            value: successfulQueries,
            color: "#34d399"
        },

        {
            label: "Clarification",
            value: clarificationQueries,
            color: "#60a5fa"
        },

        {
            label: "Review required",
            value: reviewQueries,
            color: "#fbbf24"
        },

        {
            label: "Rejected",
            value: rejectedQueries,
            color: "#f87171"
        },

        {
            label: "Failed",
            value: failedQueries,
            color: "#fb7185"
        },

        {
            label: "Connection error",
            value: connectionErrors,
            color: "#94a3b8"
        }

    ];


    // =========================================
    // PLANNING GRAPH DATA
    // =========================================

    const planningDistribution = [

        {
            label: "Python",
            value: pythonQueries,
            color: "#2dd4bf"
        },

        {
            label: "LLM",
            value: llmQueries,
            color: "#818cf8"
        }

    ];


    // =========================================
    // FINAL ANALYTICS OBJECT
    // =========================================

    return {

        totalQueries,
        queriesToday,

        successfulQueries,
        rejectedQueries,
        failedQueries,
        clarificationQueries,
        reviewQueries,
        connectionErrors,

        successRate,

        averageLatency,
        minimumLatency,
        maximumLatency,

        pythonQueries,
        llmQueries,
        plannedQueries,

        pythonPlanningRate,
        llmPlanningRate,

        validatedQueries,
        repairedQueries,
        totalRepairAttempts,
        validationPassRate,

        totalRecordsReturned,

        latencyTrend,
        outcomeDistribution,
        planningDistribution

    };

}


// =========================================
// LATENCY FORMATTER
// =========================================

export function formatLatency(milliseconds) {

    if (
        typeof milliseconds !== "number" ||
        !Number.isFinite(milliseconds) ||
        milliseconds < 0
    ) {

        return "—";

    }


    if (milliseconds >= 1000) {

        return `${(milliseconds / 1000).toFixed(2)} s`;

    }


    return `${milliseconds.toFixed(2)} ms`;

}


// =========================================
// PERCENTAGE FORMATTER
// =========================================

export function formatPercentage(value) {

    if (
        typeof value !== "number" ||
        !Number.isFinite(value)
    ) {

        return "—";

    }


    return `${value.toFixed(1)}%`;

}


// =========================================
// NUMBER FORMATTER
// =========================================

export function formatNumber(value) {

    if (
        typeof value !== "number" ||
        !Number.isFinite(value)
    ) {

        return "—";

    }


    return new Intl.NumberFormat("en-IN").format(value);

}
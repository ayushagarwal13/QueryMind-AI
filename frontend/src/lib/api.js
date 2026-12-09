const API_BASE = "/api/v1";

const DEFAULT_TIMEOUT = 15000;
const EMAIL_TIMEOUT = 30000;
const QUERY_TIMEOUT = 120000;


export class ApiError extends Error {

    constructor(message, status = null) {

        super(message);

        this.name = "ApiError";
        this.status = status;

    }

}


async function request(
    endpoint,
    options = {},
    timeout = DEFAULT_TIMEOUT
) {

    const controller = new AbortController();

    const timer = setTimeout(
        () => controller.abort(),
        timeout
    );

    try {

        const response = await fetch(endpoint, {

            ...options,

            credentials: "same-origin",

            headers: {
                Accept: "application/json",
                ...options.headers
            },

            signal: controller.signal

        });

        if (response.status === 204) {

            return null;

        }

        const contentType =
            response.headers.get("content-type") || "";

        if (!contentType.includes("application/json")) {

            throw new ApiError(
                "Unexpected response from the backend.",
                response.status
            );

        }

        const data = await response.json();

        if (!response.ok) {

            const protectedEndpoints = [
                `${API_BASE}/query`,
                `${API_BASE}/status`,
                `${API_BASE}/schema-summary`,
                `${API_BASE}/configuration`
            ];

            if (
                response.status === 401 &&
                (
                    protectedEndpoints.includes(endpoint) ||
                    endpoint.startsWith(`${API_BASE}/history`) ||
                    endpoint.startsWith(`${API_BASE}/admin`)
                )
            ) {

                window.dispatchEvent(
                    new Event("querymind:session-expired")
                );

            }


            if (
                endpoint === `${API_BASE}/query` &&
                response.status === 503 &&
                data?.status === "failed"
            ) {

                return data;

            }

            const message =
                typeof data?.detail === "string"
                    ? data.detail
                    : response.status === 422
                        ? "Invalid request. Please check your input."
                        : "The backend could not complete the request.";

            throw new ApiError(
                message,
                response.status
            );

        }

        return data;

    } catch (error) {

        if (error.name === "AbortError") {

            throw new ApiError(
                "The request timed out. Please try again."
            );

        }

        if (error instanceof ApiError) {

            throw error;

        }

        throw new ApiError(
            "Unable to connect to the backend. " +
            "Please check whether FastAPI is running."
        );

    } finally {

        clearTimeout(timer);

    }

}


function postJSON(
    endpoint,
    payload,
    timeout = DEFAULT_TIMEOUT
) {

    return request(
        endpoint,
        {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(payload)
        },
        timeout
    );

}


// REGISTRATION

export async function registerUser(
    name,
    email,
    password
) {

    return postJSON(
        `${API_BASE}/auth/register`,
        { name, email, password }
    );

}


// LOGIN

export async function loginUser(email, password) {

    return postJSON(
        `${API_BASE}/auth/login`,
        { email, password }
    );

}


// REQUEST OR RESEND OTP

export async function requestVerification(
    email,
    password
) {

    return postJSON(
        `${API_BASE}/auth/request-verification`,
        { email, password },
        EMAIL_TIMEOUT
    );

}


// VERIFY EMAIL

export async function verifyEmail(
    email,
    password,
    challengeId,
    otp
) {

    return postJSON(
        `${API_BASE}/auth/verify-email`,
        {
            email,
            password,
            challenge_id: challengeId,
            otp
        }
    );

}


// CURRENT USER

export async function getCurrentUser() {

    return request(`${API_BASE}/auth/me`);

}


// LOGOUT

export async function logoutUser() {

    return request(
        `${API_BASE}/auth/logout`,
        { method: "POST" }
    );

}


// BACKEND HEALTH

export async function getHealth() {

    return request("/health");

}


// WORKFLOW STATUS

export async function getSystemStatus() {

    return request(`${API_BASE}/status`);

}


// DATABASE SCHEMA

export async function getSchemaSummary() {

    return request(`${API_BASE}/schema-summary`);

}


// AI CONFIGURATION

export async function getConfiguration() {

    return request(`${API_BASE}/configuration`);

}


// NATURAL LANGUAGE QUERY

export async function executeQuery(question) {

    if (typeof question !== "string") {

        throw new ApiError(
            "Question must be a string."
        );

    }

    const normalizedQuestion = question.trim();

    if (!normalizedQuestion) {

        throw new ApiError(
            "Please enter a question."
        );

    }

    if (normalizedQuestion.length > 1000) {

        throw new ApiError(
            "Question must not exceed 1000 characters."
        );

    }

    return postJSON(
        `${API_BASE}/query`,
        { question: normalizedQuestion },
        QUERY_TIMEOUT
    );

}

export async function requestPasswordReset(email) {

    return postJSON(
        `${API_BASE}/auth/forgot-password`,
        { email },
        EMAIL_TIMEOUT
    );

}


export async function completePasswordReset(
    email,
    otp,
    newPassword
) {

    return postJSON(
        `${API_BASE}/auth/reset-password`,
        {
            email,
            otp,
            new_password: newPassword
        }
    );

}


export async function getQueryHistory() {

    return request(`${API_BASE}/history`);

}


export async function getHistoryEntry(entryId) {

    return request(
        `${API_BASE}/history/${encodeURIComponent(entryId)}`
    );

}


export async function setHistorySaved(entryId, saved) {

    return request(
        `${API_BASE}/history/${encodeURIComponent(entryId)}/saved`,
        {
            method: "PATCH",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ saved })
        }
    );

}


export async function deleteHistoryEntry(entryId) {

    return request(
        `${API_BASE}/history/${encodeURIComponent(entryId)}`,
        { method: "DELETE" }
    );

}


export async function getAdminAccess() {

    return request(`${API_BASE}/admin/access`);

}

export async function getAdminSummary() {

    return request(`${API_BASE}/admin/summary`);

}

export async function getAdminUsers(
    limit = 25,
    offset = 0
) {

    return request(
        `${API_BASE}/admin/users?limit=${limit}&offset=${offset}`
    );

}

export async function getAdminAudit() {

    return request(`${API_BASE}/admin/audit`);

}

export async function updateAdminAccount(
    userId,
    active
) {

    return request(
        `${API_BASE}/admin/users/${encodeURIComponent(userId)}/status`,
        {
            method: "PATCH",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ active })
        }
    );

}

export async function revokeAdminSessions(userId) {

    return request(
        `${API_BASE}/admin/users/${encodeURIComponent(userId)}/revoke-sessions`,
        {
            method: "POST"
        }
    );

}

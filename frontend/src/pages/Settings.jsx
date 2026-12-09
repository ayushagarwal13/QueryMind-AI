import React from "react";

import {
    UserRound,
    Server,
    Database,
    BrainCircuit,
    ShieldCheck,
    RefreshCw,
    CheckCircle2,
    CircleAlert,
    Layers,
    History,
    LockKeyhole
} from "lucide-react";

import { formatNumber } from "../lib/analytics.js";


// =========================================
// REUSABLE SETTINGS SECTION
// =========================================

function SettingsSection({
    icon: Icon,
    title,
    description,
    children
}) {
    return (
        <section className="settings-panel">

            <div className="settings-panel-heading">

                <div className="settings-panel-icon">
                    <Icon size={22} />
                </div>

                <div>
                    <h2>{title}</h2>
                    <p>{description}</p>
                </div>

            </div>

            <div className="settings-panel-content">
                {children}
            </div>

        </section>
    );
}


// =========================================
// REUSABLE SETTINGS ROW
// =========================================

function SettingRow({
    label,
    description,
    value
}) {
    return (
        <div className="setting-row">

            <div className="setting-label">

                <strong>{label}</strong>

                {description && (
                    <p>{description}</p>
                )}

            </div>

            <div className="setting-value">
                {value ?? "\u2014"}
            </div>

        </div>
    );
}


// =========================================
// SYSTEM STATUS INDICATOR
// =========================================

function StatusIndicator({
    status,
    positiveLabel = "Available",
    negativeLabel = "Unavailable"
}) {
    const confirmed = status === true;

    const unavailable = status === false;

    return (
        <span
            className={`settings-status ${
                confirmed
                    ? "settings-status-success"
                    : unavailable
                        ? "settings-status-danger"
                        : "settings-status-unknown"
            }`}
        >

            {confirmed
                ? <CheckCircle2 size={15} />
                : <CircleAlert size={15} />
            }

            {confirmed
                ? positiveLabel
                : unavailable
                    ? negativeLabel
                    : "Not confirmed"
            }

        </span>
    );
}


// =========================================
// MAIN SETTINGS PAGE
// =========================================

export default function Settings({
    profile,
    systemStatus = null,
    schemaSummary = null,
    configuration = null,
    backendConnected = null,
    loading = false,
    onRefresh,
    metadataError = ""
}) {
    return (
        <div className="settings-page">

            {/* PAGE HEADER */}

            <div className="page-heading">

                <div>

                    <div className="page-eyebrow">
                        WORKSPACE CONFIGURATION
                    </div>

                    <h1>Settings</h1>

                    <p>
                        Manage your workspace information
                        and monitor system configuration.
                    </p>

                </div>

                <button
                    type="button"
                    className="secondary-button"
                    disabled={loading || !onRefresh}
                    onClick={onRefresh}
                >

                    <RefreshCw
                        size={17}
                        className={
                            loading ? "rotating" : ""
                        }
                    />

                    {loading
                        ? "Refreshing..."
                        : "Refresh system status"
                    }

                </button>

            </div>


            {/* METADATA ERROR */}

            {metadataError && (
                <div
                    className="query-error"
                    role="alert"
                >
                    <CircleAlert size={18} />
                    <span>{metadataError}</span>
                </div>
            )}


            <div className="settings-grid">

                {/* ACCOUNT INFORMATION */}

                <SettingsSection
                    icon={UserRound}
                    title="Account information"
                    description="Your current workspace profile"
                >

                    <div className="settings-profile">

                        <div className="settings-avatar">
                            {profile?.name
                                ?.charAt(0)
                                .toUpperCase() ?? "?"}
                        </div>

                        <div>
                            <h3>
                                {profile?.name ?? "\u2014"}
                            </h3>
                            <p>
                                {profile?.email ?? "\u2014"}
                            </p>
                        </div>

                    </div>

                    <SettingRow
                        label="Display name"
                        value={profile?.name}
                    />

                    <SettingRow
                        label="Email address"
                        value={profile?.email}
                    />

                    <SettingRow
                        label="Authentication"
                        description="Current account access mechanism"
                        value="Local demo access"
                    />

                </SettingsSection>


                {/* BACKEND CONNECTIVITY */}

                <SettingsSection
                    icon={Server}
                    title="Backend connectivity"
                    description="FastAPI and workflow availability"
                >

                    <SettingRow
                        label="Backend connection"
                        description="Latest health check response"
                        value={
                            <StatusIndicator
                                status={backendConnected}
                                positiveLabel="Connected"
                                negativeLabel="Disconnected"
                            />
                        }
                    />

                    <SettingRow
                        label="Agentic workflow"
                        description="Workflow initialization status"
                        value={
                            <StatusIndicator
                                status={
                                    systemStatus
                                        ?.workflow_initialized
                                }
                                positiveLabel="Initialized"
                                negativeLabel="Not initialized"
                            />
                        }
                    />

                    <SettingRow
                        label="Backend API"
                        value="/api/v1"
                    />

                    <SettingRow
                        label="Environment"
                        value="Local development"
                    />

                </SettingsSection>


                {/* DATABASE INFORMATION */}

                <SettingsSection
                    icon={Database}
                    title="Database configuration"
                    description="Current analytical schema information"
                >

                    <SettingRow
                        label="Database engine"
                        value={schemaSummary?.database_type}
                    />

                    <SettingRow
                        label="Schema"
                        value={schemaSummary?.schema_name}
                    />

                    <SettingRow
                        label="Database tables"
                        value={formatNumber(
                            schemaSummary?.table_count
                        )}
                    />

                    <SettingRow
                        label="Database columns"
                        value={formatNumber(
                            schemaSummary?.column_count
                        )}
                    />

                    <SettingRow
                        label="Foreign key relationships"
                        value={formatNumber(
                            schemaSummary?.relationship_count
                        )}
                    />

                </SettingsSection>


                {/* AI CONFIGURATION */}

                <SettingsSection
                    icon={BrainCircuit}
                    title="AI configuration"
                    description="Language and embedding model information"
                >

                    <SettingRow
                        label="LLM provider"
                        value={configuration?.llm_provider}
                    />

                    <SettingRow
                        label="Language model"
                        value={configuration?.llm_model}
                    />

                    <SettingRow
                        label="Embedding model"
                        value={configuration?.embedding_model}
                    />

                    <div className="settings-notice">

                        <CircleAlert size={16} />

                        <span>
                            Model configuration is managed
                            by the backend. Unavailable values
                            are displayed as a dash.
                        </span>

                    </div>

                </SettingsSection>


                {/* RAG CONFIGURATION */}

                <SettingsSection
                    icon={Layers}
                    title="Retrieval intelligence"
                    description="Hybrid RAG index information"
                >

                    <SettingRow
                        label="Retrieval indexes"
                        value={
                            <StatusIndicator
                                status={
                                    systemStatus
                                        ?.indexes_initialized
                                }
                                positiveLabel="Initialized"
                                negativeLabel="Not initialized"
                            />
                        }
                    />

                    <SettingRow
                        label="Keyword documents"
                        value={formatNumber(
                            systemStatus?.keyword_documents
                        )}
                    />

                    <SettingRow
                        label="Indexed vectors"
                        value={formatNumber(
                            systemStatus?.indexed_vectors
                        )}
                    />

                </SettingsSection>


                {/* SECURITY CONFIGURATION */}

                <SettingsSection
                    icon={ShieldCheck}
                    title="Security and access"
                    description="Database and application safeguards"
                >

                    <SettingRow
                        label="Query execution policy"
                        value="Read-only"
                    />

                    <SettingRow
                        label="Database permissions"
                        value="Restricted reader role"
                    />

                    <SettingRow
                        label="User authentication"
                        value="Demo only"
                    />

                    <SettingRow
                        label="Production access controls"
                        value="Pending implementation"
                    />

                    <div className="settings-notice">

                        <LockKeyhole size={16} />

                        <span>
                            Database restrictions are enforced
                            by the backend. Demo login is not
                            production authentication.
                        </span>

                    </div>

                </SettingsSection>


                {/* HISTORY AND DATA STORAGE */}

                <SettingsSection
                    icon={History}
                    title="History and data storage"
                    description="Query history retention information"
                >

                    <SettingRow
                        label="Current storage"
                        value="Session memory"
                    />

                    <SettingRow
                        label="Persistent query history"
                        value="Pending implementation"
                    />

                    <SettingRow
                        label="Cross-device history"
                        value="Pending implementation"
                    />

                    <div className="settings-notice">

                        <CircleAlert size={16} />

                        <span>
                            Persistent account-specific history
                            will be supported after real user
                            authentication is integrated.
                        </span>

                    </div>

                </SettingsSection>

            </div>

        </div>
    );
}
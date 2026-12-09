import React from "react";

import {
    Bookmark,
    BookmarkCheck,
    Trash2,
    RefreshCw,
    History,
    CircleAlert
} from "lucide-react";


export function HistoryToolbar({
    savedOnly,
    setSavedOnly,
    savedCount,
    loading,
    onRefresh
}) {

    return (

        <section
            className="history-panel"
            style={{ marginBottom: "18px" }}
        >

            <div
                className="panel-heading"
                style={{ flexWrap: "wrap", gap: "12px" }}
            >

                <div>

                    <h3>Personal query library</h3>

                    <p>
                        Results persist across devices.
                        Retains 50 unsaved queries
                        and 20 saved results.
                    </p>

                </div>

                <div style={{
                    display: "flex",
                    flexWrap: "wrap",
                    gap: "8px"
                }}>

                    <button
                        type="button"
                        className="secondary-button"
                        onClick={() => setSavedOnly(false)}
                        aria-pressed={!savedOnly}
                        style={{
                            color: !savedOnly
                                ? "#2dd4bf"
                                : undefined
                        }}
                    >

                        <History size={16} />

                        All history

                    </button>

                    <button
                        type="button"
                        className="secondary-button"
                        onClick={() => setSavedOnly(true)}
                        aria-pressed={savedOnly}
                        style={{
                            color: savedOnly
                                ? "#2dd4bf"
                                : undefined
                        }}
                    >

                        <Bookmark size={16} />

                        Saved ({savedCount}/20)

                    </button>

                    <button
                        type="button"
                        className="secondary-button"
                        onClick={onRefresh}
                        disabled={loading}
                    >

                        <RefreshCw size={16} />

                        {loading ? "Loading..." : "Refresh"}

                    </button>

                </div>

            </div>

        </section>

    );

}


export function ResultHistoryControls({
    response,
    loading,
    onAction
}) {

    if (!response) {
        return null;
    }

    return (

        <section
            className="history-panel"
            style={{ marginBottom: "16px" }}
        >

            <div
                className="panel-heading"
                style={{ flexWrap: "wrap", gap: "12px" }}
            >

                <div>

                    <h3>

                        {response.saved
                            ? "Saved result"
                            : "Result management"}

                    </h3>

                    <p>

                        {response.history_warning ||

                            (
                                response.id
                                    ? "Stored in your personal query history."
                                    : "This result is not stored in history."
                            )

                        }

                    </p>

                </div>

                {response.id && (

                    <div style={{
                        display: "flex",
                        flexWrap: "wrap",
                        gap: "10px"
                    }}>

                        <button
                            type="button"
                            className="secondary-button"
                            disabled={loading}
                            onClick={() => onAction("save")}
                            style={{
                                color: response.saved
                                    ? "#2dd4bf"
                                    : undefined
                            }}
                        >

                            {response.saved

                                ? <BookmarkCheck size={16} />

                                : <Bookmark size={16} />

                            }

                            {response.saved
                                ? "Unsave result"
                                : "Save result"}

                        </button>

                        <button
                            type="button"
                            className="secondary-button"
                            disabled={loading}
                            onClick={() => onAction("delete")}
                            style={{ color: "#f87171" }}
                        >

                            <Trash2 size={16} />

                            Delete from history

                        </button>

                    </div>

                )}

            </div>

        </section>

    );

}


export function HistoryNotice({
    error,
    onRetry,
    loading
}) {

    if (!error) {
        return null;
    }

    return (

        <div
            role="alert"
            style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                flexWrap: "wrap",
                gap: "12px",
                padding: "14px",
                marginBottom: "16px",
                border: "1px solid rgba(248,113,113,.3)",
                borderRadius: "10px",
                color: "#fca5a5",
                background: "rgba(248,113,113,.06)"
            }}
        >

            <span style={{
                display: "flex",
                alignItems: "center",
                gap: "8px"
            }}>

                <CircleAlert size={18} />

                {error}

            </span>

            <button
                type="button"
                className="secondary-button"
                disabled={loading}
                onClick={onRetry}
            >

                Retry

            </button>

        </div>

    );

}
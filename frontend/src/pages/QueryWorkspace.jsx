import React, { useEffect, useRef } from "react";

import {
    Sparkles,
    Send,
    LoaderCircle,
    Database,
    ShieldCheck,
    ArrowUpRight,
    MessageSquare,
    RotateCcw,
    Lightbulb,
    CircleAlert
} from "lucide-react";

import Results from "../components/Results.jsx";


// =========================================
// CONFIGURATION
// =========================================

const MAX_QUESTION_LENGTH = 1000;


const suggestedQuestions = [

    {
        category: "Customer analytics",
        question: "Count customers"
    },

    {
        category: "Revenue analytics",
        question: "Show me the top 5 cities by revenue in 2025"
    },

    {
        category: "Product analytics",
        question: "Show products with price above 500"
    },

    {
        category: "Customer insights",
        question: "Show customers from Lucknow"
    }

];


// =========================================
// MAIN QUERY WORKSPACE
// =========================================

export default function QueryWorkspace({

    question = "",

    onQuestionChange,

    onExecute,

    onClear,

    response = null,

    loading = false,

    error = ""

}) {


    const resultRef = useRef(null);

    const showResults = Boolean(response) && !loading;

    useEffect(() => {

        if (!showResults) {
            return;
        }

        const frame = window.requestAnimationFrame(() => {

            const reduceMotion = window.matchMedia(
                "(prefers-reduced-motion: reduce)"
            ).matches;

            resultRef.current?.scrollIntoView({
                behavior: reduceMotion ? "auto" : "smooth",
                block: "start",
                inline: "nearest"
            });

        });

        return () => window.cancelAnimationFrame(frame);

    }, [showResults]);


    const remainingCharacters =
        MAX_QUESTION_LENGTH - question.length;


    const canSubmit =
        question.trim().length > 0 &&
        question.length <= MAX_QUESTION_LENGTH &&
        !loading;


    // =====================================
    // FORM SUBMISSION
    // =====================================

    function handleSubmit(event) {

        event.preventDefault();

        if (!canSubmit) {

            return;

        }

        onExecute(question.trim());

    }


    // =====================================
    // KEYBOARD SHORTCUT
    // =====================================

    function handleKeyDown(event) {

        if (
            event.key === "Enter" &&
            (event.ctrlKey || event.metaKey)
        ) {

            event.preventDefault();

            if (canSubmit) {

                onExecute(question.trim());

            }

        }

    }


    return (

        <div className="query-workspace">


            {/* PAGE HEADER */}

            <div className="page-heading">

                <div>

                    <div className="page-eyebrow">

                        NATURAL LANGUAGE INTELLIGENCE

                    </div>

                    <h1>Query Workspace</h1>

                    <p>
                        Ask business questions and explore
                        intelligent database insights.
                    </p>

                </div>


                <div className="query-security-badge">

                    <ShieldCheck size={16} />

                    Read-only execution

                </div>

            </div>


            {/* NATURAL LANGUAGE QUERY INPUT */}

            <section className="query-input-panel">

                <div className="query-panel-heading">

                    <div className="query-assistant-icon">

                        <Sparkles size={25} />

                    </div>


                    <div>

                        <h2>Ask QueryMind AI</h2>

                        <p>
                            Describe the information you want
                            to retrieve from your database.
                        </p>

                    </div>

                </div>


                <form
                    className="query-form"
                    onSubmit={handleSubmit}
                >

                    <div className="query-textarea-container">

                        <label
                            htmlFor="query-question"
                            className="query-input-label"
                        >

                            Your question

                        </label>


                        <textarea
                            id="query-question"
                            className="query-textarea"
                            value={question}
                            placeholder={
                                "Ask a question about your data..."
                            }
                            maxLength={MAX_QUESTION_LENGTH}
                            disabled={loading}
                            onChange={(event) => {

                                onQuestionChange(
                                    event.target.value
                                );

                            }}
                            onKeyDown={handleKeyDown}
                            rows={5}
                            required
                        />


                        <div className="query-input-footer">

                            <span>

                                Ctrl + Enter to execute

                            </span>

                            <span>

                                {remainingCharacters}
                                {" characters remaining"}

                            </span>

                        </div>

                    </div>


                    <div className="query-actions">

                        <button
                            type="button"
                            className="secondary-button"
                            disabled={loading}
                            onClick={onClear}
                        >

                            <RotateCcw size={16} />

                            Clear

                        </button>


                        <button
                            type="submit"
                            className="primary-button query-submit"
                            disabled={!canSubmit}
                        >

                            {loading

                                ? (
                                    <LoaderCircle
                                        size={18}
                                        className="rotating"
                                    />
                                )

                                : <Send size={18} />

                            }

                            {loading
                                ? "Processing query..."
                                : "Execute query"
                            }

                        </button>

                    </div>

                </form>


                {/* FRONTEND ERROR MESSAGE */}

                {error && (

                    <div
                        className="query-error"
                        role="alert"
                    >

                        <CircleAlert size={19} />

                        <span>{error}</span>

                    </div>

                )}


                {/* QUERY EXECUTION LOADING STATE */}

                {loading && (

                    <div
                        className="query-processing"
                        role="status"
                        aria-live="polite"
                    >

                        <div className="processing-icon">

                            <LoaderCircle
                                size={24}
                                className="rotating"
                            />

                        </div>


                        <div>

                            <h3>
                                QueryMind AI is processing
                                your question
                            </h3>

                            <p>
                                Understanding your request,
                                preparing SQL and evaluating
                                safe execution.
                            </p>

                        </div>

                    </div>

                )}

            </section>


            {/* ACTUAL DATABASE RESULTS */}

            {showResults && (

                <div
                    ref={resultRef}
                    style={{ scrollMarginTop: "16px" }}
                >

                    <Results

                        key={
                            response.id ??
                            response.timestamp ??
                            response.question
                        }

                        response={response}

                    />

                </div>

            )}


            {/* SUGGESTED QUESTIONS */}

            <section className="suggestions-panel">

                <div className="panel-heading">

                    <div>

                        <h3>Suggested questions</h3>

                        <p>
                            Select an example to explore
                            your database.
                        </p>

                    </div>

                    <Lightbulb size={20} />

                </div>


                <div className="suggestions-grid">

                    {suggestedQuestions.map((item) => (

                        <button
                            type="button"
                            className="suggestion-card"
                            key={item.question}
                            disabled={loading}
                            onClick={() => {

                                onQuestionChange(
                                    item.question
                                );

                            }}
                        >

                            <div className="suggestion-top">

                                <span>

                                    {item.category}

                                </span>

                                <ArrowUpRight size={16} />

                            </div>


                            <p>{item.question}</p>

                        </button>

                    ))}

                </div>

            </section>





            {/* INITIAL EMPTY STATE */}

            {!response && !loading && (

                <section className="query-empty-state">

                    <div className="query-empty-icon">

                        <MessageSquare size={32} />

                    </div>


                    <h3>

                        Your insights start with a question

                    </h3>

                    <p>

                        Execute a natural-language query
                        to view database records, generated
                        SQL and intelligent visualizations.

                    </p>


                    <div className="query-empty-features">

                        <span>

                            <Database size={15} />

                            Database results

                        </span>


                        <span>

                            <Sparkles size={15} />

                            Intelligent analysis

                        </span>


                        <span>

                            <ShieldCheck size={15} />

                            Validated execution

                        </span>

                    </div>

                </section>

            )}

        </div>

    );

}
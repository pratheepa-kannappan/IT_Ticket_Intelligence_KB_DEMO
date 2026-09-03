import React, { useState } from "react";
import { searchKB } from "../services/kbService";
import Loading from "../components/Loading";
import ReactMarkdown from "react-markdown";
import "../app.css";

// ============================================================
// KNOWLEDGE BASE PAGE
// ============================================================

const KnowledgeBase = () => {

    // --------------------------------------------------------
    // Search input
    // --------------------------------------------------------

    const [query, setQuery] = useState("");


    // --------------------------------------------------------
    // Search result
    // --------------------------------------------------------

    const [result, setResult] = useState(null);


    // --------------------------------------------------------
    // Loading
    // --------------------------------------------------------

    const [loading, setLoading] = useState(false);


    // --------------------------------------------------------
    // Error
    // --------------------------------------------------------

    const [error, setError] = useState("");


    // ========================================================
    // HANDLE SEARCH
    // ========================================================

    const handleSearch = async (event) => {

        event.preventDefault();


        // ----------------------------------------------------
        // Validate
        // ----------------------------------------------------

        if (!query.trim()) {

            setError(
                "Please enter a question."
            );

            setResult(null);

            return;
        }


        // ----------------------------------------------------
        // Reset state
        // ----------------------------------------------------

        setLoading(true);

        setError("");

        setResult(null);


        try {

            // ------------------------------------------------
            // Call Python AI server
            // ------------------------------------------------

            const data = await searchKB(
                query
            );


            // ------------------------------------------------
            // Handle no result
            // ------------------------------------------------

            if (
                data.success === false
            ) {

                setError(
                    data.message ||
                    "No valid KB result found."
                );

                setResult(data);

                return;
            }


            // ------------------------------------------------
            // Store result
            // ------------------------------------------------

            setResult(data);

        }

        catch (err) {

            console.error(
                "KB Search Error:",
                err
            );

            setError(
                err.message ||
                "Unable to connect to the AI server."
            );

        }

        finally {

            setLoading(false);
        }
    };


    // ========================================================
    // CLEAR SEARCH
    // ========================================================

    const handleClear = () => {

        setQuery("");

        setResult(null);

        setError("");
    };


    // ========================================================
    // EXAMPLE QUERY
    // ========================================================

    const handleExampleQuery = (value) => {

        setQuery(value);

        setError("");

    };


    // ========================================================
    // RENDER
    // ========================================================

    return (

        <div className="knowledge-base-page">

            {/* =================================================
                PAGE HEADER
            ================================================= */}

            <div className="kb-header">

                <div className="kb-badge">
                    Knowledge Base
                </div>

                <h1>
                    Search <span>Knowledge Base</span>
                </h1>

                <p>
                    Search historical IT Helpdesk solutions
                    and retrieve relevant knowledge articles.
                </p>

            </div>


            {/* =================================================
                SEARCH SECTION
            ================================================= */}

            <div className="kb-search-section">

                <label className="kb-search-label">
                    Search historical solutions
                </label>


                <form
                    onSubmit={handleSearch}
                    className="kb-search-form"
                >

                    <input
                        type="text"
                        value={query}
                        onChange={(event) =>
                            setQuery(
                                event.target.value
                            )
                        }
                        placeholder="Ask about an IT issue..."
                        className="kb-search-input"
                        disabled={loading}
                    />


                    <button
                        type="submit"
                        disabled={loading}
                        className="kb-search-button"
                    >

                        {loading
                            ? "Searching..."
                            : "Search"
                        }

                    </button>


                    {query && !loading && (

                        <button
                            type="button"
                            onClick={handleClear}
                            className="kb-clear-button"
                        >
                            Clear
                        </button>

                    )}

                </form>


                {/* =================================================
                    SEARCH HINT
                ================================================= */}

                <div className="kb-search-hint">

                    Search using an IT issue, location, account,
                    project, department, or other context.

                </div>


                {/* =================================================
                    EXAMPLE QUERIES
                ================================================= */}

                <div className="kb-examples">

                    <span className="kb-examples-label">
                        Try:
                    </span>


                    <button
                        type="button"
                        onClick={() =>
                            handleExampleQuery(
                                "Password reset problem"
                            )
                        }
                        disabled={loading}
                    >
                        Password reset problem
                    </button>


                    <button
                        type="button"
                        onClick={() =>
                            handleExampleQuery(
                                "VPN issue in EMEA"
                            )
                        }
                        disabled={loading}
                    >
                        VPN issue in EMEA
                    </button>


                    <button
                        type="button"
                        onClick={() =>
                            handleExampleQuery(
                                "Application access for Finance users in Project X"
                            )
                        }
                        disabled={loading}
                    >
                        Application access for Finance users
                    </button>

                </div>

            </div>


            {/* =================================================
                ERROR
            ================================================= */}

            {error && (

                <div className="kb-error">

                    <div className="kb-error-title">
                        Search Error
                    </div>

                    <p>
                        {error}
                    </p>

                </div>

            )}


            {/* =================================================
                LOADING
            ================================================= */}

            {loading && (

                <div className="kb-loading">

                    <Loading
                        message="Searching the Knowledge Base..."
                    />

                </div>

            )}


            {/* =================================================
                SEARCH RESULT
            ================================================= */}

            {result &&
             result.success !== false && (

                <div className="kb-result">


                    {/* =========================================
                        RESULT HEADER
                    ========================================= */}

                    <div className="kb-result-header">

                        <div className="kb-result-heading">

                            <div className="kb-section-badge">
                                AI Retrieval Result
                            </div>

                            <h2>
                                Knowledge Base Result
                            </h2>

                            <p>

                                Query:{" "}

                                <strong>
                                    {result.query || query}
                                </strong>

                            </p>

                        </div>


                        {/* =====================================
                            QUERY TYPE
                        ===================================== */}

                        <div className="kb-query-type">

                            <span>
                                Query Type
                            </span>

                            <strong>
                                {result.query_type ||
                                    "N/A"
                                }
                            </strong>

                        </div>

                    </div>


                    {/* =========================================
                        QUERY METADATA
                    ========================================= */}

                    {result.query_metadata &&
                     Object.keys(
                         result.query_metadata
                     ).length > 0 && (

                        <div className="kb-metadata">

                            <div className="kb-card-title-row">

                                <div className="kb-card-icon">
                                    #
                                </div>

                                <div>

                                    <h3>
                                        Detected Context
                                    </h3>

                                    <p>
                                        Context identified from
                                        the user query
                                    </p>

                                </div>

                            </div>


                            <div className="kb-metadata-list">

                                {Object.entries(
                                    result.query_metadata
                                ).map(
                                    (
                                        [
                                            field,
                                            values
                                        ]
                                    ) => (

                                        <div
                                            key={field}
                                            className="kb-metadata-item"
                                        >

                                            <span>
                                                {field}
                                            </span>

                                            <strong>

                                                {Array.isArray(
                                                    values
                                                )
                                                    ? values.join(
                                                        ", "
                                                    )
                                                    : String(values)
                                                }

                                            </strong>

                                        </div>

                                    )
                                )}

                            </div>

                        </div>

                    )}


                    {/* =========================================
                        ARCHITECTURE
                    ========================================= */}

                    <div className="kb-architecture">

                        <div>

                            <span>
                                Retrieval Architecture
                            </span>

                            <strong>
                                {result.architecture ||
                                    "N/A"
                                }
                            </strong>

                        </div>

                    </div>


                    {/* =========================================
                        SELECTED KB
                    ========================================= */}

                    {result.selected_kb && (

                        <div className="kb-selected-card">

                            {/* =================================
                                KB HEADER
                            ================================= */}

                            <div className="kb-card-header">

                                <div className="kb-card-title">

                                    <span className="kb-level">

                                        {result.selected_kb.KB_Level}

                                    </span>

                                    <h2>

                                        {result.selected_kb.Title}

                                    </h2>

                                </div>


                                <div className="kb-id">

                                    {result.selected_kb.KB_ID}

                                </div>

                            </div>


                            {/* =================================
                                SCORES
                            ================================= */}

                            <div className="kb-scores">

                                <div className="kb-score">

                                    <span>
                                        Semantic Score
                                    </span>

                                    <strong>
                                        {formatScore(
                                            result.selected_kb
                                                .semantic_score
                                        )}
                                    </strong>

                                </div>


                                <div className="kb-score">

                                    <span>
                                        Metadata Score
                                    </span>

                                    <strong>
                                        {formatScore(
                                            result.selected_kb
                                                .metadata_score
                                        )}
                                    </strong>

                                </div>


                                <div className="kb-score kb-score-primary">

                                    <span>
                                        Final Score
                                    </span>

                                    <strong>
                                        {formatScore(
                                            result.selected_kb
                                                .final_score
                                        )}
                                    </strong>

                                </div>

                            </div>


                            {/* =================================
                                MATCHED METADATA
                            ================================= */}

                            {result.selected_kb
                                .matched_metadata &&
                             result.selected_kb
                                .matched_metadata.length > 0 && (

                                <div className="kb-matched">

                                    <h3>
                                        Matched Context
                                    </h3>

                                    <div>

                                        {result.selected_kb
                                            .matched_metadata
                                            .map(
                                                (field) => (

                                                    <span
                                                        key={field}
                                                        className="kb-tag"
                                                    >
                                                        {field}
                                                    </span>

                                                )
                                            )}

                                    </div>

                                </div>

                            )}


                            {/* =================================
                                EXTRA CONTEXT
                            ================================= */}

                            {result.selected_kb
                                .extra_context && (

                                <div className="kb-extra-context">

                                    <h3>
                                        Context
                                    </h3>

                                    <p>

                                        {
                                            result.selected_kb
                                                .extra_context
                                        }

                                    </p>

                                </div>

                            )}

                        </div>

                    )}


                    {/* =========================================
                        EVIDENCE
                    ========================================= */}

                    {result.evidence && (

                        <div className="kb-evidence">

                            <div className="kb-section-heading">

                                <div>

                                    <h2>
                                        Evidence
                                    </h2>

                                    <p>
                                        Historical information
                                        used to support the result.
                                    </p>

                                </div>

                            </div>


                            <EvidenceSection
                                evidence={result.evidence}
                            />

                        </div>

                    )}


                    {/* =========================================
                        AI ANSWER
                    ========================================= */}

                    {result.answer && (

                        <div className="kb-answer">

                            {/* =================================
                                ANSWER HEADER
                            ================================= */}

                            <div className="kb-answer-header">

                                <div className="kb-answer-heading">

                                    <div className="kb-answer-icon">
                                        ✦
                                    </div>

                                    <div>

                                        <h2>
                                            AI Resolution
                                        </h2>

                                        <p>
                                            Based on historical IT
                                            Helpdesk knowledge
                                        </p>

                                    </div>

                                </div>


                                <span className="kb-model-badge">

                                    Llama 3.1

                                </span>

                            </div>


                            {/* =================================
                                ANSWER CONTENT
                            ================================= */}

                            <div className="kb-answer-content">

                                <ReactMarkdown>

                                    {result.answer}

                                </ReactMarkdown>

                            </div>

                        </div>

                    )}


                    {/* =========================================
                        CLEAR RESULT
                    ========================================= */}

                    <div className="kb-result-actions">

                        <button
                            type="button"
                            onClick={handleClear}
                            className="kb-result-clear-button"
                        >
                            Clear Search
                        </button>

                    </div>

                </div>

            )}

        </div>
    );
};


// ============================================================
// SCORE FORMATTER
// ============================================================

const formatScore = (score) => {

    if (
        score === null ||
        score === undefined ||
        Number.isNaN(
            Number(score)
        )
    ) {

        return "N/A";
    }

    return Number(score).toFixed(4);
};


// ============================================================
// EVIDENCE COMPONENT
// ============================================================

const EvidenceSection = ({
    evidence
}) => {

    // --------------------------------------------------------
    // Evidence can be an array
    // --------------------------------------------------------

    if (Array.isArray(evidence)) {

        return (

            <div className="kb-evidence-list">

                {evidence.map(
                    (item, index) => (

                        <div
                            key={index}
                            className="kb-evidence-item"
                        >

                            {typeof item === "object" &&
                             item !== null ? (

                                Object.entries(
                                    item
                                ).map(
                                    (
                                        [
                                            key,
                                            value
                                        ]
                                    ) => (

                                        <div
                                            key={key}
                                            className="kb-evidence-field"
                                        >

                                            <span>
                                                {key}
                                            </span>

                                            <strong>

                                                {typeof value === "object"
                                                    ? JSON.stringify(
                                                        value,
                                                        null,
                                                        2
                                                    )
                                                    : String(value)
                                                }

                                            </strong>

                                        </div>

                                    )
                                )

                            ) : (

                                <p>
                                    {String(item)}
                                </p>

                            )}

                        </div>

                    )
                )}

            </div>

        );
    }


    // --------------------------------------------------------
    // Evidence can be an object
    // --------------------------------------------------------

    if (
        typeof evidence === "object" &&
        evidence !== null
    ) {

        return (

            <div className="kb-evidence-list">

                {Object.entries(
                    evidence
                ).map(
                    (
                        [
                            key,
                            value
                        ]
                    ) => (

                        <div
                            key={key}
                            className="kb-evidence-item"
                        >

                            <span>
                                {key}
                            </span>

                            <strong>

                                {typeof value === "object"
                                    ? JSON.stringify(
                                        value,
                                        null,
                                        2
                                    )
                                    : String(value)
                                }

                            </strong>

                        </div>

                    )
                )}

            </div>

        );
    }


    // --------------------------------------------------------
    // Evidence is plain text
    // --------------------------------------------------------

    return (

        <div className="kb-evidence-text">

            <p>
                {String(evidence)}
            </p>

        </div>

    );
};


export default KnowledgeBase;

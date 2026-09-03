/**
 * ============================================================
 * IT HELPDESK TICKET INTELLIGENCE
 * AI QUERY PAGE
 * ============================================================
 *
 * Purpose:
 * ----------
 * Allows the user to ask natural-language questions about
 * historical IT helpdesk ticket data.
 *
 * React
 *   |
 *   v
 * AIQuery.jsx
 *   |
 *   v
 * aiService.js
 *   |
 *   | POST
 *   v
 * FastAPI
 *   |
 *   v
 * /api/ai/query
 *   |
 *   v
 * query_agent.py
 *
 * ============================================================
 */

import { useState } from "react";
import "../app.css";
import MetricCard from "../components/MetricCard";
import ReactMarkdown from "react-markdown";

import { askAI } from "../services/aiService";


// ============================================================
// AI QUERY COMPONENT
// ============================================================

function AIQuery() {

    // --------------------------------------------------------
    // QUESTION
    // --------------------------------------------------------

    const [question, setQuestion] = useState("");


    // --------------------------------------------------------
    // AI ANSWER
    // --------------------------------------------------------

    const [answer, setAnswer] = useState("");


    // --------------------------------------------------------
    // LOADING
    // --------------------------------------------------------

    const [loading, setLoading] = useState(false);


    // --------------------------------------------------------
    // ERROR
    // --------------------------------------------------------

    const [error, setError] = useState("");


    // ========================================================
    // ASK AI
    // ========================================================

    async function handleAskAI() {

        // ----------------------------------------------------
        // Validate question
        // ----------------------------------------------------

        if (!question.trim()) {

            setError("Please enter a question.");

            setAnswer("");

            return;
        }


        // ----------------------------------------------------
        // Start loading
        // ----------------------------------------------------

        setLoading(true);

        setError("");

        setAnswer("");


        try {

            console.log(
                "Sending question to AI..."
            );

            console.log(
                question
            );


            // ------------------------------------------------
            // Call aiService.js
            // ------------------------------------------------

            const result =
                await askAI(
                    question
                );


            console.log(
                "AI response received:"
            );

            console.log(
                result
            );


            // ------------------------------------------------
            // Display answer
            // ------------------------------------------------

            if (
                result &&
                result.answer
            ) {

                setAnswer(
                    result.answer
                );

            } else {

                setAnswer(
                    JSON.stringify(
                        result,
                        null,
                        2
                    )
                );

            }

        }


        // ----------------------------------------------------
        // ERROR
        // ----------------------------------------------------

        catch (err) {

            console.error(
                "AI Query Error:",
                err
            );


            setError(
                err.message ||
                "Failed to communicate with the AI service."
            );

        }


        // ----------------------------------------------------
        // FINALLY
        // ----------------------------------------------------

        finally {

            setLoading(false);

        }

    }


    // ========================================================
    // CLEAR
    // ========================================================

    function handleClear() {

        setQuestion("");

        setAnswer("");

        setError("");

    }


    // ========================================================
    // HANDLE ENTER
    // ========================================================

    function handleKeyDown(event) {

        // Ctrl + Enter
        if (
            event.key === "Enter" &&
            event.ctrlKey
        ) {

            event.preventDefault();

            handleAskAI();

        }

    }


    // ========================================================
    // EXAMPLE QUESTION
    // ========================================================

    function handleExampleQuestion(example) {

        setQuestion(example);

        setError("");

    }


    // ========================================================
    // UI
    // ========================================================

    return (

        <div className="ai-query-page">


            {/* ==================================================
                HERO SECTION
            ================================================== */}

            <section className="ai-query-hero">


                {/* ------------------------------------------------
                    AI BADGE
                ------------------------------------------------ */}

                <div className="ai-query-badge">

                    ✦ AI-POWERED IT HELPDESK

                </div>


                {/* ------------------------------------------------
                    MAIN TITLE
                ------------------------------------------------ */}

                <h1 className="ai-query-title">

                    Ask your IT data.

                    <br />

                    <span>

                        Get intelligent answers.

                    </span>

                </h1>


                {/* ------------------------------------------------
                    DESCRIPTION
                ------------------------------------------------ */}

                <p className="ai-query-subtitle">

                    Ask questions about historical IT helpdesk
                    tickets and get data-driven insights,
                    trends, resolutions, and recommendations.

                </p>


                {/* ==================================================
                    QUESTION SECTION
                ================================================== */}

                <div className="ai-question-section">


                    {/* ------------------------------------------------
                        QUESTION LABEL
                    ------------------------------------------------ */}

                    <label className="ai-question-label">

                        Ask your question

                    </label>


                    {/* ==================================================
                        QUESTION INPUT BOX
                    ================================================== */}

                    <div className="ai-query-input-wrapper">


                        {/* ------------------------------------------------
                            TEXTAREA
                        ------------------------------------------------ */}

                        <textarea
                            className="ai-query-input"

                            value={question}

                            onChange={(event) =>
                                setQuestion(
                                    event.target.value
                                )
                            }

                            onKeyDown={
                                handleKeyDown
                            }

                            placeholder={
                                "Example: Tell me about the IT issues in Project B."
                            }

                            rows={5}

                            disabled={loading}
                        />


                        {/* ------------------------------------------------
                            ASK AI BUTTON
                        ------------------------------------------------ */}

                        <button
                            className="ask-ai-button"

                            onClick={
                                handleAskAI
                            }

                            disabled={
                                loading ||
                                !question.trim()
                            }
                        >

                            {loading
                                ? "Processing..."
                                : "Ask AI"
                            }

                        </button>


                    </div>


                    {/* ------------------------------------------------
                        KEYBOARD HINT
                    ------------------------------------------------ */}

                    <div className="ai-query-hint">

                        Press{" "}

                        <strong>
                            Ctrl + Enter
                        </strong>

                        {" "}to ask

                    </div>


                    {/* ==================================================
                        EXAMPLE QUESTIONS
                    ================================================== */}

                    <div className="example-questions">


                        {/* ------------------------------------------------
                            EXAMPLE 1
                        ------------------------------------------------ */}

                        <button
                            type="button"

                            className="example-question"

                            onClick={() =>
                                handleExampleQuestion(
                                    "How many total tickets are there?"
                                )
                            }
                        >

                            How many total tickets are there?

                        </button>


                        {/* ------------------------------------------------
                            EXAMPLE 2
                        ------------------------------------------------ */}

                        <button
                            type="button"

                            className="example-question"

                            onClick={() =>
                                handleExampleQuestion(
                                    "What are the most common Network issues in APAC?"
                                )
                            }
                        >

                            Common Network issues in APAC

                        </button>


                        {/* ------------------------------------------------
                            EXAMPLE 3
                        ------------------------------------------------ */}

                        <button
                            type="button"

                            className="example-question"

                            onClick={() =>
                                handleExampleQuestion(
                                    "What is the SLA breach rate for P1-Critical tickets in APAC?"
                                )
                            }
                        >

                            SLA breach rate for P1-Critical

                        </button>


                        {/* ------------------------------------------------
                            EXAMPLE 4
                        ------------------------------------------------ */}

                        <button
                            type="button"

                            className="example-question"

                            onClick={() =>
                                handleExampleQuestion(
                                    "What are the recurring issues in Project A?"
                                )
                            }
                        >

                            Recurring issues in Project A

                        </button>


                    </div>


                </div>


            </section>


            {/* ==================================================
                OVERALL METRICS
            ================================================== */}

            <div className="metrics-grid">


                <MetricCard
                    title="Total Tickets"
                    value="10,000"
                    subtitle="Historical tickets"
                    icon="◉"
                />


                <MetricCard
                    title="Closed Tickets"
                    value="10,000"
                    subtitle="100% closed"
                    icon="✓"
                />


                <MetricCard
                    title="Avg Resolution"
                    value="5.46 hrs"
                    subtitle="Average resolution time"
                    icon="◷"
                />


                <MetricCard
                    title="SLA Compliance"
                    value="96.65%"
                    subtitle="Tickets within SLA"
                    icon="◆"
                />


            </div>


            {/* ==================================================
                LOADING
            ================================================== */}

            {loading && (

                <div className="ai-response-card loading-card">


                    <div className="response-header">


                        <div className="response-icon">

                            ✦

                        </div>


                        <div>

                            <div className="response-title">

                                AI is analyzing your question

                            </div>

                            <div className="response-subtitle">

                                Please wait while historical data
                                is being analyzed.

                            </div>

                        </div>


                    </div>


                    <div className="loading-content">


                        <div className="loading-spinner"></div>


                        <span>

                            Analyzing historical helpdesk data...

                        </span>


                    </div>


                </div>

            )}


            {/* ==================================================
                ERROR
            ================================================== */}

            {error && (

                <div className="ai-error">


                    <div className="error-header">

                        <span className="error-icon">

                            !

                        </span>


                        <strong>

                            Unable to process your question

                        </strong>

                    </div>


                    <p>

                        {error}

                    </p>


                </div>

            )}


            {/* ==================================================
                AI ANSWER
            ================================================== */}

            {answer && (

                <div className="ai-response-section">


                    {/* ------------------------------------------------
                        RESPONSE CARD
                    ------------------------------------------------ */}

                    <div className="ai-response-card">


                        {/* ------------------------------------------------
                            RESPONSE HEADER
                        ------------------------------------------------ */}

                        <div className="response-header">


                            <div
                                style={{
                                    display: "flex",
                                    alignItems: "center",
                                    gap: "12px"
                                }}
                            >

                                <div className="response-icon">

                                    ✦

                                </div>


                                <div>

                                    <div className="response-title">

                                        AI Answer

                                    </div>


                                    <div className="response-subtitle">

                                        Based on historical IT helpdesk data

                                    </div>

                                </div>

                            </div>


                        </div>


                        {/* ------------------------------------------------
                            AI RESPONSE CONTENT
                        ------------------------------------------------ */}

                        <div className="ai-response-box">

                            <ReactMarkdown>

                                {answer}

                            </ReactMarkdown>

                        </div>


                        {/* ------------------------------------------------
                            QUESTION SHOWN
                        ------------------------------------------------ */}

                        <div className="asked-question">


                            <span className="asked-question-label">

                                Your question

                            </span>


                            <span className="asked-question-text">

                                {question}

                            </span>


                        </div>


                        {/* ------------------------------------------------
                            CLEAR BUTTON
                        ------------------------------------------------ */}

                        <div className="answer-actions">


                            <button
                                className="clear-button"

                                onClick={
                                    handleClear
                                }

                                disabled={loading}
                            >

                                Clear conversation

                            </button>


                        </div>


                    </div>


                </div>

            )}


            {/* ==================================================
                EMPTY STATE / INFORMATION
            ================================================== */}

            {!answer &&
                !loading &&
                !error && (

                    <div className="ai-information-section">


                        <div className="information-icon">

                            ✦

                        </div>


                        <div>

                            <h3>

                                Your IT Helpdesk Intelligence Assistant

                            </h3>


                            <p>

                                Ask about ticket volumes, common issues,
                                resolution times, SLA performance,
                                recurring problems, departments,
                                regions, accounts, projects, and more.

                            </p>

                        </div>


                    </div>

                )}


        </div>

    );

}


// ============================================================
// EXPORT
// ============================================================

export default AIQuery;

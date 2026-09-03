import { useState } from "react";
import { summarizeTickets } from "../services/summaryService";
import "../app.css";

function TicketSummary() {

    // ============================================================
    // STATE
    // ============================================================

    const [ticketInput, setTicketInput] = useState("");

    const [summaries, setSummaries] = useState([]);

    const [missingTickets, setMissingTickets] = useState([]);

    const [ticketsFound, setTicketsFound] = useState(0);

    const [loading, setLoading] = useState(false);

    const [error, setError] = useState("");

    const [searched, setSearched] = useState(false);


    // ============================================================
    // SUMMARIZE
    // ============================================================

    const handleSummarize = async () => {

        setError("");

        const ticketIds = ticketInput
            .split(/[\n,]+/)
            .map((id) => id.trim())
            .filter((id) => id.length > 0);

        if (ticketIds.length === 0) {

            setError(
                "Please enter at least one Ticket ID."
            );

            return;
        }

        setLoading(true);
        setSearched(true);

        setSummaries([]);
        setMissingTickets([]);
        setTicketsFound(0);

        try {

            const data = await summarizeTickets(
                ticketIds
            );

            // ----------------------------------------------------
            // API returned no matching tickets
            // ----------------------------------------------------

            if (!data.found) {

                setError(
                    data.message ||
                    "No matching tickets were found."
                );

                return;
            }

            // ----------------------------------------------------
            // Store API response
            // ----------------------------------------------------

            setSummaries(
                data.summaries || []
            );

            setMissingTickets(
                data.missing_ticket_ids || []
            );

            setTicketsFound(
                data.tickets_found || 0
            );

        } catch (err) {

            console.error(
                "Ticket summarization failed:",
                err
            );

            setError(
                err.message ||
                "Unable to connect to the AI service."
            );

        } finally {

            setLoading(false);

        }
    };


    // ============================================================
    // CLEAR
    // ============================================================

    const handleClear = () => {

        setTicketInput("");

        setSummaries([]);

        setMissingTickets([]);

        setTicketsFound(0);

        setError("");

        setSearched(false);
    };


    // ============================================================
    // ENTER KEY
    // ============================================================

    const handleKeyDown = (event) => {

        if (
            event.key === "Enter" &&
            !event.shiftKey
        ) {

            event.preventDefault();

            handleSummarize();

        }
    };


    // ============================================================
    // RENDER
    // ============================================================

    return (

        <div className="ticket-summary-page">

            {/* ==================================================
                HEADER
            ================================================== */}

            <div className="page-header">

                <h1>
                    Ticket Summary
                </h1>

                <p>
                    Generate AI-powered summaries of historical
                    IT helpdesk tickets.
                </p>

            </div>


            {/* ==================================================
                SEARCH CARD
            ================================================== */}

            <div className="search-card">

                <label htmlFor="ticket-summary-input">

                    Ticket ID

                </label>

                <p className="input-help">

                    Enter one or more Ticket IDs.
                    Separate multiple IDs using commas
                    or new lines.

                </p>


                <textarea
                    id="ticket-summary-input"
                    value={ticketInput}
                    onChange={(event) =>
                        setTicketInput(
                            event.target.value
                        )
                    }
                    onKeyDown={handleKeyDown}
                    placeholder={
                        "Example:\n" +
                        "TICKET001\n" +
                        "TICKET002"
                    }
                    disabled={loading}
                    rows={5}
                />


                <div className="search-input-row">

                    <button
                        type="button"
                        onClick={handleSummarize}
                        disabled={loading}
                    >

                        {loading
                            ? "Generating Summary..."
                            : "Generate Summary"
                        }

                    </button>


                    <button
                        type="button"
                        onClick={handleClear}
                        disabled={loading}
                        className="clear-button"
                    >

                        Clear

                    </button>

                </div>

            </div>


            {/* ==================================================
                ERROR
            ================================================== */}

            {error && (

                <div className="error-message">

                    {error}

                </div>

            )}


            {/* ==================================================
                SUMMARY INFORMATION
            ================================================== */}

            {searched &&
                !loading &&
                !error &&
                summaries.length > 0 && (

                    <div className="search-info">

                        <div className="info-box">

                            <span className="info-label">
                                Tickets Found
                            </span>

                            <span className="info-value">
                                {ticketsFound}
                            </span>

                        </div>


                        <div className="info-box">

                            <span className="info-label">
                                Summaries Generated
                            </span>

                            <span className="info-value">
                                {summaries.length}
                            </span>

                        </div>


                        <div className="info-box">

                            <span className="info-label">
                                Missing Tickets
                            </span>

                            <span className="info-value">
                                {missingTickets.length}
                            </span>

                        </div>

                    </div>

                )
            }


            {/* ==================================================
                MISSING TICKETS
            ================================================== */}

            {missingTickets.length > 0 && (

                <div className="metadata-card">

                    <h2>
                        Tickets Not Found
                    </h2>

                    <p>
                        The following Ticket IDs were not
                        found in the historical ticket database:
                    </p>


                    <div className="metadata-tags">

                        {missingTickets.map(
                            (ticketId) => (

                                <span
                                    className="metadata-tag"
                                    key={ticketId}
                                >
                                    {ticketId}
                                </span>

                            )
                        )}

                    </div>

                </div>

            )}


            {/* ==================================================
                RESULTS
            ================================================== */}

            {searched &&
                !loading &&
                summaries.length > 0 && (

                    <div className="results-section">

                        <div className="results-header">

                            <h2>
                                AI Ticket Summaries
                            </h2>

                            <span>

                                {summaries.length} summary
                                {summaries.length !== 1
                                    ? "ies"
                                    : ""
                                }

                            </span>

                        </div>


                        <div className="results-list">

                            {summaries.map(
                                (item, index) => (

                                    <div
                                        className="result-card"
                                        key={
                                            item.ticket_id ||
                                            index
                                        }
                                    >

                                        {/* ==========================
                                            TICKET HEADER
                                        ========================== */}

                                        <div className="result-header">

                                            <div className="result-rank">

                                                #{index + 1}

                                            </div>


                                            <div className="result-title">

                                                <h3>
                                                    Ticket Summary
                                                </h3>

                                                <span>

                                                    Ticket ID:{" "}

                                                    {item.ticket_id ||
                                                        "N/A"
                                                    }

                                                </span>

                                            </div>

                                        </div>


                                        {/* ==========================
                                            SUMMARY
                                        ========================== */}

                                        <div className="kb-details">

                                            <div className="detail-block">

                                                <h4>
                                                    AI Summary
                                                </h4>

                                                <p className="summary-text">

                                                    {item.summary ||
                                                        "No summary available."
                                                    }

                                                </p>

                                            </div>

                                        </div>

                                    </div>

                                )
                            )}

                        </div>

                    </div>

                )
            }


            {/* ==================================================
                NO RESULTS
            ================================================== */}

            {searched &&
                !loading &&
                !error &&
                summaries.length === 0 &&
                missingTickets.length === 0 && (

                    <div className="no-results">

                        <h3>
                            No summaries available
                        </h3>

                        <p>
                            No matching historical tickets
                            were found.
                        </p>

                    </div>

                )
            }

        </div>

    );

}

export default TicketSummary;

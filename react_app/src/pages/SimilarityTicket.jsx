import { useState } from "react";
import "../app.css";
import { findSimilarTickets } from "../services/similarTicketService";


function SimilarTickets() {

    const [formData, setFormData] = useState({

        issue_description: "",
        region: "",
        department: "",
        category: "",
        sub_category: ""

    });


    const [result, setResult] = useState(null);

    const [loading, setLoading] = useState(false);

    const [error, setError] = useState("");


    // ============================================================
    // HANDLE INPUT
    // ============================================================

    function handleChange(event) {

        const {
            name,
            value
        } = event.target;


        setFormData(
            previous => ({
                ...previous,
                [name]: value
            })
        );

    }


    // ============================================================
    // SEARCH
    // ============================================================

    async function handleSearch(event) {

        event.preventDefault();


        setError("");

        setResult(null);


        if (
            !formData.issue_description.trim()
        ) {

            setError(
                "Please enter an issue description."
            );

            return;

        }


        try {

            setLoading(true);


            const data =
                await findSimilarTickets(
                    formData
                );


            setResult(data);

        }

        catch (err) {

            setError(
                err.message ||
                "Unable to find similar tickets."
            );

        }

        finally {

            setLoading(false);

        }

    }


    // ============================================================
    // CLEAR
    // ============================================================

    function handleClear() {

        setFormData({

            issue_description: "",
            region: "",
            department: "",
            category: "",
            sub_category: ""

        });


        setResult(null);

        setError("");

    }


    // ============================================================
    // RENDER
    // ============================================================

    return (

        <div className="similar-tickets-page">


            {/* ==================================================
                HEADER
            ================================================== */}

            <div className="page-header">

                <h1>
                    Similar Tickets
                </h1>

                <p>
                    Find historically similar IT helpdesk
                    tickets using semantic similarity.
                </p>

            </div>


            {/* ==================================================
                SEARCH FORM
            ================================================== */}

            <form
                className="similar-ticket-form"
                onSubmit={handleSearch}
            >


                {/* ISSUE DESCRIPTION */}

                <div className="form-group">

                    <label>
                        Issue Description
                    </label>

                    <textarea
                        name="issue_description"
                        value={
                            formData.issue_description
                        }
                        onChange={handleChange}
                        placeholder="Describe the IT issue..."
                        rows="5"
                    />

                </div>


                {/* REGION */}

                <div className="form-group">

                    <label>
                        Region
                    </label>

                    <input
                        type="text"
                        name="region"
                        value={
                            formData.region
                        }
                        onChange={handleChange}
                        placeholder="Example: EMEA"
                    />

                </div>


                {/* DEPARTMENT */}

                <div className="form-group">

                    <label>
                        Department
                    </label>

                    <input
                        type="text"
                        name="department"
                        value={
                            formData.department
                        }
                        onChange={handleChange}
                        placeholder="Example: Finance"
                    />

                </div>


                {/* CATEGORY */}

                <div className="form-group">

                    <label>
                        Category
                    </label>

                    <input
                        type="text"
                        name="category"
                        value={
                            formData.category
                        }
                        onChange={handleChange}
                        placeholder="Example: Access Management"
                    />

                </div>


                {/* SUB CATEGORY */}

                <div className="form-group">

                    <label>
                        Sub Category
                    </label>

                    <input
                        type="text"
                        name="sub_category"
                        value={
                            formData.sub_category
                        }
                        onChange={handleChange}
                        placeholder="Example: Application Access"
                    />

                </div>


                {/* BUTTONS */}

                <div className="form-actions">

                    <button
                        type="submit"
                        disabled={loading}
                    >

                        {loading
                            ? "Searching..."
                            : "Find Similar Tickets"
                        }

                    </button>


                    <button
                        type="button"
                        onClick={handleClear}
                    >
                        Clear
                    </button>

                </div>

            </form>


            {/* ==================================================
                ERROR
            ================================================== */}

            {error && (

                <div className="error-message">

                    {error}

                </div>

            )}


            {/* ==================================================
                RESULTS
            ================================================== */}

            {result && (

                <div className="similar-ticket-results">


                    {/* ==================================================
                        SEARCH SUMMARY
                    ================================================== */}

                    <div className="result-summary">

                        <h2>
                            Search Results
                        </h2>


                        <p>

                            <strong>
                                Issue:
                            </strong>{" "}

                            {result.query?.issue_description ||
                                formData.issue_description}

                        </p>


                        <p>

                            <strong>
                                Tickets Found:
                            </strong>{" "}

                            {result.similarity?.tickets_found ||
                                0}

                        </p>


                        {result.similarity && (

                            <p>

                                <strong>
                                    Confidence:
                                </strong>{" "}

                                {formatNumber(
                                    result.similarity.confidence
                                )}

                            </p>

                        )}

                    </div>


                    {/* ==================================================
                        HISTORICAL ANALYSIS
                    ================================================== */}

                    {result.historical_analysis && (

                        <div className="historical-analysis">

                            <h2>
                                Historical Analysis
                            </h2>


                            <div className="analysis-grid">


                                <div className="analysis-card">

                                    <h3>
                                        Most Likely Root Cause
                                    </h3>

                                    <p>
                                        {
                                            result
                                                .historical_analysis
                                                .most_likely_root_cause
                                            || "N/A"
                                        }
                                    </p>

                                </div>


                                <div className="analysis-card">

                                    <h3>
                                        Most Common Resolution
                                    </h3>

                                    <p>
                                        {
                                            result
                                                .historical_analysis
                                                .most_common_resolution
                                            || "N/A"
                                        }
                                    </p>

                                </div>


                                <div className="analysis-card">

                                    <h3>
                                        Root Cause Evidence
                                    </h3>

                                    <p>
                                        {
                                            result
                                                .historical_analysis
                                                .root_cause_evidence
                                            ?? 0
                                        }
                                    </p>

                                </div>


                                <div className="analysis-card">

                                    <h3>
                                        Resolution Evidence
                                    </h3>

                                    <p>
                                        {
                                            result
                                                .historical_analysis
                                                .resolution_evidence
                                            ?? 0
                                        }
                                    </p>

                                </div>

                            </div>

                        </div>

                    )}


                    {/* ==================================================
                        TICKET LIST
                    ================================================== */}

                    {result.tickets &&
                     result.tickets.length > 0 && (

                        <div className="ticket-results">

                            <h2>
                                Similar Historical Tickets
                            </h2>


                            <div className="ticket-list">


                                {result.tickets.map(
                                    (ticket, index) => (
                                        <div
                                            className="ticket-card"
                                            key={
                                                ticket.Ticket_ID ||
                                                index
                                            }
                                        >


                                            {/* HEADER */}

                                            <div className="ticket-card-header">

                                                <div>

                                                    <h3>

                                                        Ticket{" "}

                                                        {
                                                            ticket.Ticket_ID ||
                                                            "N/A"
                                                        }

                                                    </h3>

                                                </div>


                                                <div className="ticket-rank">

                                                    #{ticket.rank}

                                                </div>

                                            </div>


                                            {/* SIMILARITY */}

                                            <div className="ticket-score">

                                                <span>
                                                    Similarity
                                                </span>

                                                <strong>

                                                    {
                                                        formatNumber(
                                                            ticket.similarity
                                                        )
                                                    }

                                                </strong>

                                            </div>


                                            {/* DETAILS */}

                                            <div className="ticket-details">


                                                <div>

                                                    <strong>
                                                        Region
                                                    </strong>

                                                    <span>
                                                        {
                                                            ticket.Region ||
                                                            "N/A"
                                                        }
                                                    </span>

                                                </div>


                                                <div>

                                                    <strong>
                                                        Department
                                                    </strong>

                                                    <span>
                                                        {
                                                            ticket.Department ||
                                                            "N/A"
                                                        }
                                                    </span>

                                                </div>


                                                <div>

                                                    <strong>
                                                        Category
                                                    </strong>

                                                    <span>
                                                        {
                                                            ticket.Category ||
                                                            "N/A"
                                                        }
                                                    </span>

                                                </div>


                                                <div>

                                                    <strong>
                                                        Sub Category
                                                    </strong>

                                                    <span>
                                                        {
                                                            ticket.Sub_Category ||
                                                            "N/A"
                                                        }
                                                    </span>

                                                </div>


                                                <div>

                                                    <strong>
                                                        Issue Type
                                                    </strong>

                                                    <span>
                                                        {
                                                            ticket.Issue_Type ||
                                                            "N/A"
                                                        }
                                                    </span>

                                                </div>


                                                <div>

                                                    <strong>
                                                        Priority
                                                    </strong>

                                                    <span>
                                                        {
                                                            ticket.Priority ||
                                                            "N/A"
                                                        }
                                                    </span>

                                                </div>

                                            </div>


                                            {/* ISSUE */}

                                            <div className="ticket-section">

                                                <h4>
                                                    Issue Description
                                                </h4>

                                                <p>
                                                    {
                                                        ticket.Issue_Description ||
                                                        "N/A"
                                                    }
                                                </p>

                                            </div>


                                            {/* ROOT CAUSE */}

                                            <div className="ticket-section">

                                                <h4>
                                                    Root Cause
                                                </h4>

                                                <p>
                                                    {
                                                        ticket.Root_Cause ||
                                                        "N/A"
                                                    }
                                                </p>

                                            </div>


                                            {/* RESOLUTION */}

                                            <div className="ticket-section">

                                                <h4>
                                                    Resolution
                                                </h4>

                                                <p>
                                                    {
                                                        ticket.Resolution_Description ||
                                                        ticket.Resolution ||
                                                        "N/A"
                                                    }
                                                </p>

                                            </div>


                                        </div>
                                    )
                                )}

                            </div>

                        </div>

                    )}


                    {/* ==================================================
                        NO RESULTS
                    ================================================== */}

                    {result.tickets &&
                     result.tickets.length === 0 && (

                        <div className="no-results">

                            <h2>
                                No Similar Tickets Found
                            </h2>

                            <p>
                                No sufficiently similar
                                historical tickets were found
                                for this issue.
                            </p>

                        </div>

                    )}

                </div>

            )}

        </div>

    );

}


// ============================================================
// HELPER
// ============================================================

function formatNumber(value) {

    if (
        value === null ||
        value === undefined ||
        value === ""
    ) {

        return "N/A";

    }


    const number = Number(value);


    if (
        Number.isNaN(number)
    ) {

        return value;

    }


    return number.toFixed(4);

}


export default SimilarTickets;

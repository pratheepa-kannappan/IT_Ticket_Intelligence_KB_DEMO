import { useState } from "react";
import "../app.css";
import {
    recommendResolution
} from "../services/resolutionService";


function ResolutionRecommendation() {

    // ============================================================
    // STATE
    // ============================================================

    const [issueDescription, setIssueDescription] =
        useState("");

    const [region, setRegion] =
        useState("");

    const [department, setDepartment] =
        useState("");

    const [category, setCategory] =
        useState("");

    const [subCategory, setSubCategory] =
        useState("");


    const [result, setResult] =
        useState(null);

    const [loading, setLoading] =
        useState(false);

    const [error, setError] =
        useState("");

    const [searched, setSearched] =
        useState(false);


    // ============================================================
    // RECOMMEND RESOLUTION
    // ============================================================

    const handleRecommend = async () => {

        const trimmedIssue =
            issueDescription.trim();


        if (!trimmedIssue) {

            setError(
                "Please enter the issue description."
            );

            return;
        }


        setLoading(true);

        setError("");

        setResult(null);

        setSearched(true);


        try {

            const data =
                await recommendResolution({

                    issue_description:
                        trimmedIssue,

                    region:
                        region.trim(),

                    department:
                        department.trim(),

                    category:
                        category.trim(),

                    sub_category:
                        subCategory.trim()

                });


            setResult(data);


        } catch (err) {

            console.error(
                "Resolution recommendation failed:",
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

        setIssueDescription("");

        setRegion("");

        setDepartment("");

        setCategory("");

        setSubCategory("");

        setResult(null);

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

            handleRecommend();

        }

    };


    // ============================================================
    // RENDER
    // ============================================================

    return (

        <div className="resolution-recommendation-page">


            {/* ==================================================
                HEADER
            ================================================== */}

            <div className="page-header">

                <h1>
                    Resolution Recommendation
                </h1>

                <p>
                    Get a recommended IT ticket resolution
                    based on historical tickets and AI analysis.
                </p>

            </div>


            {/* ==================================================
                INPUT CARD
            ================================================== */}

            <div className="search-card">

                <h2>
                    New Ticket Details
                </h2>


                {/* ISSUE DESCRIPTION */}

                <div className="form-group">

                    <label htmlFor="issue-description">
                        Issue Description
                    </label>

                    <textarea
                        id="issue-description"
                        value={issueDescription}
                        onChange={(event) =>
                            setIssueDescription(
                                event.target.value
                            )
                        }
                        onKeyDown={handleKeyDown}
                        placeholder="Example: User cannot reset password"
                        rows="4"
                        disabled={loading}
                    />

                </div>


                {/* REGION */}

                <div className="form-group">

                    <label htmlFor="region">
                        Region
                    </label>

                    <input
                        id="region"
                        type="text"
                        value={region}
                        onChange={(event) =>
                            setRegion(
                                event.target.value
                            )
                        }
                        placeholder="Example: APAC"
                        disabled={loading}
                    />

                </div>


                {/* DEPARTMENT */}

                <div className="form-group">

                    <label htmlFor="department">
                        Department
                    </label>

                    <input
                        id="department"
                        type="text"
                        value={department}
                        onChange={(event) =>
                            setDepartment(
                                event.target.value
                            )
                        }
                        placeholder="Example: IT"
                        disabled={loading}
                    />

                </div>


                {/* CATEGORY */}

                <div className="form-group">

                    <label htmlFor="category">
                        Category
                    </label>

                    <input
                        id="category"
                        type="text"
                        value={category}
                        onChange={(event) =>
                            setCategory(
                                event.target.value
                            )
                        }
                        placeholder="Example: Access Management"
                        disabled={loading}
                    />

                </div>


                {/* SUB CATEGORY */}

                <div className="form-group">

                    <label htmlFor="sub-category">
                        Sub Category
                    </label>

                    <input
                        id="sub-category"
                        type="text"
                        value={subCategory}
                        onChange={(event) =>
                            setSubCategory(
                                event.target.value
                            )
                        }
                        placeholder="Example: Password"
                        disabled={loading}
                    />

                </div>


                {/* BUTTONS */}

                <div className="button-row">

                    <button
                        type="button"
                        onClick={handleRecommend}
                        disabled={loading}
                    >

                        {loading
                            ? "Analyzing..."
                            : "Recommend Resolution"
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
                RESULT
            ================================================== */}

            {searched &&
                !loading &&
                !error &&
                result && (

                    <div className="recommendation-results">


                        {/* ==================================================
                            STATUS
                        ================================================== */}

                        <div className="result-status">

                            {result.found ? (
                                <span className="status-success">
                                    Historical matches found
                                </span>
                            ) : (
                                <span className="status-warning">
                                    No historical match found
                                </span>
                            )}

                        </div>


                        {/* ==================================================
                            MESSAGE
                        ================================================== */}

                        {result.message && (

                            <div className="message-card">

                                <p>
                                    {result.message}
                                </p>

                            </div>

                        )}


                        {/* ==================================================
                            NEW TICKET
                        ================================================== */}

                        {result.new_ticket && (

                            <div className="result-card">

                                <h2>
                                    New Ticket
                                </h2>


                                <div className="ticket-details">

                                    <div>
                                        <strong>
                                            Issue Description
                                        </strong>

                                        <p>
                                            {
                                                result
                                                    .new_ticket
                                                    .issue_description
                                            }
                                        </p>
                                    </div>


                                    <div>
                                        <strong>
                                            Region
                                        </strong>

                                        <p>
                                            {
                                                result
                                                    .new_ticket
                                                    .region ||
                                                "N/A"
                                            }
                                        </p>
                                    </div>


                                    <div>
                                        <strong>
                                            Department
                                        </strong>

                                        <p>
                                            {
                                                result
                                                    .new_ticket
                                                    .department ||
                                                "N/A"
                                            }
                                        </p>
                                    </div>


                                    <div>
                                        <strong>
                                            Category
                                        </strong>

                                        <p>
                                            {
                                                result
                                                    .new_ticket
                                                    .category ||
                                                "N/A"
                                            }
                                        </p>
                                    </div>


                                    <div>
                                        <strong>
                                            Sub Category
                                        </strong>

                                        <p>
                                            {
                                                result
                                                    .new_ticket
                                                    .sub_category ||
                                                "N/A"
                                            }
                                        </p>
                                    </div>

                                </div>

                            </div>

                        )}


                        {/* ==================================================
                            HISTORICAL RECOMMENDATION
                        ================================================== */}

                        {result.historical_recommendation && (

                            <div className="result-card">

                                <h2>
                                    Historical Recommendation
                                </h2>


                                <div className="recommendation-content">

                                    {typeof result
                                        .historical_recommendation ===
                                        "object" ? (

                                        Object.entries(
                                            result
                                                .historical_recommendation
                                        ).map(
                                            ([key, value]) => (

                                                <div
                                                    className="recommendation-item"
                                                    key={key}
                                                >

                                                    <strong>
                                                        {key
                                                            .replace(
                                                                /_/g,
                                                                " "
                                                            )
                                                            .replace(
                                                                /\b\w/g,
                                                                char =>
                                                                    char.toUpperCase()
                                                            )}
                                                    </strong>

                                                    <p>
                                                        {
                                                            Array.isArray(
                                                                value
                                                            )
                                                                ? value.join(
                                                                    ", "
                                                                )
                                                                : String(
                                                                    value
                                                                )
                                                        }
                                                    </p>

                                                </div>

                                            )
                                        )

                                    ) : (

                                        <p>
                                            {
                                                String(
                                                    result
                                                        .historical_recommendation
                                                )
                                            }
                                        </p>

                                    )}

                                </div>

                            </div>

                        )}


                        {/* ==================================================
                            AI RECOMMENDATION
                        ================================================== */}

                        {result.ai_recommendation && (

                            <div className="ai-recommendation-card">

                                <h2>
                                    AI Recommended Resolution
                                </h2>

                                <div className="ai-answer">

                                    <p>
                                        {
                                            result
                                                .ai_recommendation
                                        }
                                    </p>

                                </div>

                            </div>

                        )}


                        {/* ==================================================
                            NO RECOMMENDATION
                        ================================================== */}

                        {result.found &&
                            !result.historical_recommendation &&
                            !result.ai_recommendation && (

                                <div className="no-results">

                                    <h3>
                                        No resolution recommendation available
                                    </h3>

                                    <p>
                                        Similar historical tickets were found,
                                        but a resolution could not be determined.
                                    </p>

                                </div>

                            )}

                    </div>

                )}

        </div>

    );

}


export default ResolutionRecommendation;

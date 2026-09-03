import { useState } from "react";
import { searchKB } from "../services/similaritySearchService";
import Loading from "../components/Loading";
import "../app.css";


function SimilaritySearch() {

  // ============================================================
  // STATE
  // ============================================================

  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]);
  const [queryType, setQueryType] = useState("");
  const [queryMetadata, setQueryMetadata] = useState({});
  const [architecture, setArchitecture] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [searched, setSearched] = useState(false);


  // ============================================================
  // SEARCH
  // ============================================================

  const handleSearch = async () => {
    const trimmedQuery = query.trim();
    if (!trimmedQuery) {
      setError("Please enter a search query.");
      return;
    }
    setLoading(true);
    setError("");
    setResults([]);
    setQueryType("");
    setQueryMetadata({});
    setArchitecture("");
    setSearched(true);
    try {
      const data = await searchKB(trimmedQuery);
      console.log(
        "Similarity Search API Response:",
        data
      );
      // --------------------------------------------------------
      // API FAILURE
      // --------------------------------------------------------
      if (!data || data.success !== true) {
        setError(
          data?.error ||
          data?.message ||
          "No results found."
        );
        return;
      }

      // --------------------------------------------------------
      // STORE RESPONSE
      // --------------------------------------------------------

      setQueryType(
        data.query_type || ""
      );
      setQueryMetadata(
        data.query_metadata || {}
      );
      setArchitecture(
        data.architecture || ""
      );
      setResults(
        Array.isArray(data.results)
          ? data.results
          : []
      );
    } catch (err) {
      console.error(
        "Similarity search failed:",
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
    setQuery("");
    setResults([]);
    setQueryType("");
    setQueryMetadata({});
    setArchitecture("");
    setError("");
    setSearched(false);
  };


  // ============================================================
  // ENTER KEY
  // ============================================================

  const handleKeyDown = (event) => {
    if (event.key === "Enter") {
      handleSearch();
    }
  };


  // ============================================================
  // FORMAT SCORE
  // ============================================================

  const formatScore = (score) => {
    if (
      score === null ||
      score === undefined ||
      Number.isNaN(Number(score))
    ) {
      return "N/A";
    }

    return Number(score).toFixed(4);

  };


  // ============================================================
  // SCORE PERCENTAGE
  // ============================================================

  const scorePercentage = (score) => {

    if (
      score === null ||
      score === undefined ||
      Number.isNaN(Number(score))
    ) {

      return 0;

    }

    return Math.max(
      0,
      Math.min(
        Number(score) * 100,
        100
      )
    );

  };


  // ============================================================
  // GET ROW
  // ============================================================

  const getRow = (item) => {

    // Your FastAPI response returns:
    //
    // {
    //     ...
    //     "results": [
    //         {
    //             "vector_id": 0,
    //             "KB_ID": "...",
    //             "Title": "...",
    //             ...
    //         }
    //     ]
    // }
    //
    // If the service wraps it in "row", support that too.

    if (
      item &&
      item.row &&
      typeof item.row === "object"
    ) {

      return item.row;

    }

    return item || {};

  };


  // ============================================================
  // RENDER
  // ============================================================

  return (

    <div className="similarity-search-page">


      {/* ======================================================
          HEADER
      ====================================================== */}

      <div className="page-header">

        <h1>
          KB Similarity Search
        </h1>

        <p>
          Search the Knowledge Base using semantic similarity.
        </p>

      </div>


      {/* ======================================================
          SEARCH SECTION
      ====================================================== */}

      <div className="search-card">

        <label htmlFor="kb-search-query">
          Search Query
        </label>


        <div className="search-input-row">

          <input
            id="kb-search-query"
            type="text"
            value={query}
            onChange={(event) =>
              setQuery(event.target.value)
            }
            onKeyDown={handleKeyDown}
            placeholder="Example: Password reset problem"
            disabled={loading}
          />


          <button
            type="button"
            onClick={handleSearch}
            disabled={loading}
          >

            {loading
              ? "Searching..."
              : "Search KB"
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


      {/* ======================================================
          ERROR
      ====================================================== */}

      {error && (

        <div className="error-message">

          {error}

        </div>

      )}


      {/* ======================================================
          SEARCH INFORMATION
      ====================================================== */}

      {searched && !loading && !error && (

        <>

          {/* ==================================================
              SEARCH SUMMARY
          ================================================== */}

          <div className="search-info">


            <div className="info-box">

              <span className="info-label">
                Query Type
              </span>

              <span className="info-value">
                {queryType || "N/A"}
              </span>

            </div>


            <div className="info-box">

              <span className="info-label">
                Architecture
              </span>

              <span className="info-value">
                {architecture || "N/A"}
              </span>

            </div>


            <div className="info-box">

              <span className="info-label">
                Results Found
              </span>

              <span className="info-value">
                {results.length}
              </span>

            </div>


          </div>


          {/* ==================================================
              DETECTED METADATA
          ================================================== */}

          <div className="metadata-card">

            <h2>
              Detected Query Metadata
            </h2>


            {Object.keys(queryMetadata).length === 0 ? (

              <p className="no-metadata">
                No metadata detected.
              </p>

            ) : (

              <div className="metadata-list">

                {Object.entries(
                  queryMetadata
                ).map(
                  ([field, values]) => (

                    <div
                      className="metadata-item"
                      key={field}
                    >

                      <span className="metadata-field">
                        {field}
                      </span>


                      <span className="metadata-value">

                        {Array.isArray(values)
                          ? values.join(", ")
                          : String(values)
                        }

                      </span>

                    </div>

                  )
                )}

              </div>

            )}

          </div>


          {/* ==================================================
              RESULTS
          ================================================== */}

          <div className="results-section">


            <div className="results-header">

              <h2>
                Retrieved KB Articles
              </h2>

              <span>

                {results.length} result
                {results.length !== 1
                  ? "s"
                  : ""
                }

              </span>

            </div>


            {results.length === 0 ? (

              <div className="no-results">

                <h3>
                  No matching KB articles found
                </h3>

                <p>
                  Try using different keywords
                  or describe the IT issue in
                  more detail.
                </p>

              </div>

            ) : (

              <div className="results-list">


                {results.map(
                  (item, index) => {

                    const row = getRow(item);


                    return (

                      <div
                        className="result-card"
                        key={
                          item.vector_id ??
                          row.KB_ID ??
                          index
                        }
                      >


                        {/* ====================================
                            RESULT HEADER
                        ==================================== */}

                        <div className="result-header">


                          <div className="result-rank">

                            #{index + 1}

                          </div>


                          <div className="result-title">

                            <h3>

                              {row.Title ||
                                item.Title ||
                                "Untitled KB Article"
                              }

                            </h3>


                            <span>

                              {row.KB_ID ||
                                item.KB_ID ||
                                "N/A"
                              }

                            </span>

                          </div>


                          <div className="kb-level">

                            {row.KB_Level ||
                              item.KB_Level ||
                              "N/A"
                            }

                          </div>


                        </div>


                        {/* ====================================
                            SCORES
                        ==================================== */}

                        <div className="score-section">


                          {/* SEMANTIC SCORE */}

                          <div className="score-item">

                            <div className="score-label">

                              <span>
                                Semantic Similarity
                              </span>

                              <strong>

                                {formatScore(
                                  item.semantic_score
                                )}

                              </strong>

                            </div>


                            <div className="score-bar">

                              <div
                                className="score-fill"
                                style={{
                                  width:
                                    `${scorePercentage(
                                      item.semantic_score
                                    )}%`
                                }}
                              />

                            </div>

                          </div>


                          {/* METADATA SCORE */}

                          <div className="score-item">

                            <div className="score-label">

                              <span>
                                Metadata Score
                              </span>

                              <strong>

                                {formatScore(
                                  item.metadata_score
                                )}

                              </strong>

                            </div>


                            <div className="score-bar">

                              <div
                                className="score-fill"
                                style={{
                                  width:
                                    `${scorePercentage(
                                      item.metadata_score
                                    )}%`
                                }}
                              />

                            </div>

                          </div>


                          {/* FINAL SCORE */}

                          <div className="score-item">

                            <div className="score-label">

                              <span>
                                Final Score
                              </span>

                              <strong>

                                {formatScore(
                                  item.final_score
                                )}

                              </strong>

                            </div>


                            <div className="score-bar">

                              <div
                                className="score-fill final-score"
                                style={{
                                  width:
                                    `${scorePercentage(
                                      item.final_score
                                    )}%`
                                }}
                              />

                            </div>

                          </div>


                        </div>


                        {/* ====================================
                            MATCHED METADATA
                        ==================================== */}

                        {Array.isArray(
                          item.matched_fields
                        ) &&
                        item.matched_fields.length > 0 && (

                          <div className="matched-metadata">

                            <strong>
                              Matched Metadata:
                            </strong>


                            <div className="metadata-tags">

                              {item.matched_fields.map(
                                (field) => (

                                  <span
                                    className="metadata-tag"
                                    key={field}
                                  >

                                    {field}

                                  </span>

                                )
                              )}

                            </div>

                          </div>

                        )}


                        {/* ====================================
                            KB DETAILS
                        ==================================== */}

                        <div className="kb-details">


                          {/* PROBLEM */}

                          {(row.Problem ||
                            item.Problem) && (

                            <div className="detail-block">

                              <h4>
                                Problem
                              </h4>

                              <p>

                                {row.Problem ||
                                  item.Problem}

                              </p>

                            </div>

                          )}


                          {/* SYMPTOMS */}

                          {(row.Symptoms ||
                            item.Symptoms) && (

                            <div className="detail-block">

                              <h4>
                                Symptoms
                              </h4>

                              <p>

                                {row.Symptoms ||
                                  item.Symptoms}

                              </p>

                            </div>

                          )}


                          {/* ROOT CAUSE */}

                          {(row.Root_Cause ||
                            item.Root_Cause) && (

                            <div className="detail-block">

                              <h4>
                                Root Cause
                              </h4>

                              <p>

                                {row.Root_Cause ||
                                  item.Root_Cause}

                              </p>

                            </div>

                          )}


                          {/* RESOLUTION */}

                          {(row.Resolution ||
                            item.Resolution) && (

                            <div className="detail-block">

                              <h4>
                                Resolution
                              </h4>

                              <p>

                                {row.Resolution ||
                                  item.Resolution}

                              </p>

                            </div>

                          )}


                        </div>


                        {/* ====================================
                            CONTEXT
                        ==================================== */}

                        <div className="result-context">


                          {(row.Category ||
                            item.Category) && (

                            <span>

                              <strong>
                                Category:
                              </strong>{" "}

                              {row.Category ||
                                item.Category}

                            </span>

                          )}


                          {(row.Sub_Category ||
                            item.Sub_Category) && (

                            <span>

                              <strong>
                                Sub Category:
                              </strong>{" "}

                              {row.Sub_Category ||
                                item.Sub_Category}

                            </span>

                          )}


                          {(row.Issue_Type ||
                            item.Issue_Type) && (

                            <span>

                              <strong>
                                Issue Type:
                              </strong>{" "}

                              {row.Issue_Type ||
                                item.Issue_Type}

                            </span>

                          )}


                          {(row.Region ||
                            item.Region) && (

                            <span>

                              <strong>
                                Region:
                              </strong>{" "}

                              {row.Region ||
                                item.Region}

                            </span>

                          )}


                          {(row.Account ||
                            item.Account) && (

                            <span>

                              <strong>
                                Account:
                              </strong>{" "}

                              {row.Account ||
                                item.Account}

                            </span>

                          )}


                          {(row.Project ||
                            item.Project) && (

                            <span>

                              <strong>
                                Project:
                              </strong>{" "}

                              {row.Project ||
                                item.Project}

                            </span>

                          )}


                          {(row.Department ||
                            item.Department) && (

                            <span>

                              <strong>
                                Department:
                              </strong>{" "}

                              {row.Department ||
                                item.Department}

                            </span>

                          )}


                        </div>


                      </div>

                    );

                  }

                )}

              </div>

            )}

          </div>

        </>

      )}

    </div>

  );

}

export default SimilaritySearch;

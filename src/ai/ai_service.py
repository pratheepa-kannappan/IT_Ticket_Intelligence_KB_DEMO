"""
IT Helpdesk Ticket Intelligence
AI SERVICE API

Purpose
-------
Expose the AI capabilities through REST APIs so that the
Node.js application can communicate with the Python AI layer.

Project Structure
-----------------
src/
│
├── ai/
│   └── ai_service.py
│
└── kb/
    ├── kb_search.py
    └── similarity_search.py


API
---
GET  /api/ai/health

POST /api/similarity-search
POST /api/kb-search

POST /api/ai/similar-tickets
POST /api/ai/summarize
POST /api/ai/recommend-resolution
POST /api/ai/generate-embeddings
POST /api/ai/query
"""

# ============================================================
# IMPORTS
# ============================================================

from pathlib import Path
import sys
import pandas as pd

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field


# ============================================================
# PROJECT ROOT
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

# ============================================================
# ADD PROJECT ROOT TO PYTHON PATH
# ============================================================

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# ============================================================
# IMPORT KB MODULES
# ============================================================

from src.kb import similarity_search
from src.kb import kb_search

# ============================================================
# IMPORT AI MODULES
# ============================================================

from src.ai import similar_tickets
from src.ai import ticket_summarizer
from src.ai import resolution_recommender
from src.ai import ticket_embeddings
from src.ai import query_agent


# ============================================================
# FASTAPI APPLICATION
# ============================================================

app = FastAPI(
    title="IT Helpdesk AI Service",
    description=(
        "AI service layer for the IT Helpdesk "
        "Ticket Intelligence system."
    ),
    version="1.0.0"
)


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,

    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],

    allow_credentials=True,

    allow_methods=["*"],

    allow_headers=["*"]
)


# ============================================================
# CONSTANTS
# ============================================================

LINE = "=" * 70


# ============================================================
# GLOBAL KB SYSTEM
# ============================================================

kb_model = None
kb_index = None
kb_metadata_df = None
kb_df = None


# ============================================================
# REQUEST MODELS
# ============================================================


class RAGQueryRequest(BaseModel):
    """
    Request model for KB and similarity search.
    """

    query: str = Field(
        ...,
        min_length=1,
        description="Natural language IT Helpdesk query."
    )


class SimilarTicketRequest(BaseModel):
    """
    Request body for similar-ticket search.
    """

    issue_description: str = Field(
        ...,
        min_length=1,
        description="New helpdesk ticket issue description."
    )

    region: str = Field(
        default="",
        description="Ticket region."
    )

    department: str = Field(
        default="",
        description="Ticket department."
    )

    category: str = Field(
        default="",
        description="Ticket category."
    )

    sub_category: str = Field(
        default="",
        description="Ticket sub-category."
    )


class TicketSummaryRequest(BaseModel):
    """
    Request body for ticket summarization.
    """

    ticket_ids: list[str] = Field(
        ...,
        min_length=1,
        description="One or more Ticket IDs."
    )


class ResolutionRecommendationRequest(BaseModel):
    """
    Request body for resolution recommendation.
    """

    issue_description: str = Field(
        ...,
        min_length=1,
        description="New helpdesk ticket issue description."
    )

    region: str = Field(
        default="",
        description="Ticket region."
    )

    department: str = Field(
        default="",
        description="Ticket department."
    )

    category: str = Field(
        default="",
        description="Ticket category."
    )

    sub_category: str = Field(
        default="",
        description="Ticket sub-category."
    )


class EmbeddingGenerationRequest(BaseModel):
    """
    Request body for ticket embedding generation.
    """

    regenerate: bool = Field(
        default=True,
        description=(
            "Regenerate the ticket FAISS index "
            "from closed tickets."
        )
    )


class QueryAIRequest(BaseModel):
    """
    Request body for Query AI.
    """

    question: str = Field(
        ...,
        min_length=1,
        description=(
            "Natural language question about "
            "IT Helpdesk historical data."
        )
    )


# ============================================================
# HELPER
# ============================================================

def clean_value(value):
    """
    Convert pandas/database values into JSON-safe strings.
    """

    if value is None:
        return ""

    try:
        if pd.isna(value):
            return ""
    except Exception:
        pass

    return str(value).strip()


# ============================================================
# KB SYSTEM INITIALIZATION
# ============================================================

def get_kb_search_system():

    global kb_model
    global kb_index
    global kb_metadata_df
    global kb_df

    if (
        kb_model is None
        or kb_index is None
        or kb_metadata_df is None
        or kb_df is None
    ):

        (
            kb_model,
            kb_index,
            kb_metadata_df,
            kb_df
        ) = kb_search.initialize_rag()

    return (
        kb_model,
        kb_index,
        kb_metadata_df,
        kb_df
    )


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/api/ai/health")
def health_check():

    return {
        "status": "success",
        "service": "IT Helpdesk AI Service",
        "message": "AI service is running."
    }


# ============================================================
# 1. GENERAL / CONTEXT SIMILARITY SEARCH
# ============================================================

@app.post("/api/similarity-search")
def similarity_search_endpoint(
    request: RAGQueryRequest
):

    try:

        query = request.query.strip()

        if not query:

            raise HTTPException(
                status_code=400,
                detail="Query cannot be empty."
            )

        # ----------------------------------------------------
        # Call similarity_search.py
        # ----------------------------------------------------

        result = similarity_search.search(
            query,
            top_k=similarity_search.TOP_K
        )

        # ----------------------------------------------------
        # Convert results
        # ----------------------------------------------------

        formatted_results = []

        for item in result.get("results", []):

            row = item.get("row")

            formatted_results.append(
                {
                    "vector_id": item.get(
                        "vector_id"
                    ),

                    "KB_ID": clean_value(
                        row.get("KB_ID", "")
                    ),

                    "KB_Level": clean_value(
                        row.get("KB_Level", "")
                    ),

                    "Title": clean_value(
                        row.get("Title", "")
                    ),

                    "Problem": clean_value(
                        row.get("Problem", "")
                    ),

                    "Symptoms": clean_value(
                        row.get("Symptoms", "")
                    ),

                    "Root_Cause": clean_value(
                        row.get("Root_Cause", "")
                    ),

                    "Resolution": clean_value(
                        row.get("Resolution", "")
                    ),

                    "Resolution_Type": clean_value(
                        row.get("Resolution_Type", "")
                    ),

                    "Category": clean_value(
                        row.get("Category", "")
                    ),

                    "Sub_Category": clean_value(
                        row.get("Sub_Category", "")
                    ),

                    "Issue_Type": clean_value(
                        row.get("Issue_Type", "")
                    ),

                    "Region": clean_value(
                        row.get("Region", "")
                    ),

                    "Account": clean_value(
                        row.get("Account", "")
                    ),

                    "Project": clean_value(
                        row.get("Project", "")
                    ),

                    "Department": clean_value(
                        row.get("Department", "")
                    ),

                    "semantic_score": item.get(
                        "semantic_score",
                        0
                    ),

                    "metadata_score": item.get(
                        "metadata_score",
                        0
                    ),

                    "final_score": item.get(
                        "final_score",
                        0
                    ),

                    "matched_fields": item.get(
                        "matched_fields",
                        []
                    )
                }
            )

        # ----------------------------------------------------
        # Response
        # ----------------------------------------------------

        return {
            "success": True,

            "endpoint": "similarity-search",

            "query": query,

            "query_type": result.get(
                "query_type"
            ),

            "query_metadata": result.get(
                "query_metadata"
            ),

            "architecture": result.get(
                "architecture"
            ),

            "results": formatted_results
        }

    except HTTPException:
        raise

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail=(
                f"Similarity search failed: "
                f"{str(exc)}"
            )
        )


# ============================================================
# 2. STRICT KB SEARCH
# ============================================================

@app.post("/api/kb-search")
def kb_search_endpoint(
    request: RAGQueryRequest
):

    try:

        query = request.query.strip()

        if not query:

            raise HTTPException(
                status_code=400,
                detail="Query cannot be empty."
            )

        # ----------------------------------------------------
        # Initialize KB Search
        # ----------------------------------------------------

        (
            model,
            index,
            metadata_df,
            kb_dataframe
        ) = get_kb_search_system()

        # ----------------------------------------------------
        # Perform KB search
        # ----------------------------------------------------

        (
            selected,
            query_type,
            query_metadata
        ) = kb_search.search_kb(
            query,
            model,
            index,
            metadata_df,
            kb_dataframe
        )

        # ----------------------------------------------------
        # No result
        # ----------------------------------------------------

        if selected is None:

            return {
                "success": False,

                "endpoint": "kb-search",

                "query": query,

                "query_type": query_type,

                "query_metadata": query_metadata,

                "architecture": (
                    "CONTEXT KB"
                    if query_type == "SPECIFIC"
                    else "GENERAL KB"
                ),

                "result": None,

                "message": (
                    "No valid KB result found."
                )
            }

        # ----------------------------------------------------
        # Selected KB row
        # ----------------------------------------------------

        row = selected["kb_row"]

        # ----------------------------------------------------
        # Build evidence
        # ----------------------------------------------------

        evidence = kb_search.build_evidence(
            selected,
            query_metadata
        )

        # ----------------------------------------------------
        # Generate LLM answer
        # ----------------------------------------------------

        answer = kb_search.generate_llm_answer(
            query,
            selected,
            query_metadata
        )

        # ----------------------------------------------------
        # Response
        # ----------------------------------------------------

        return {

            "success": True,

            "endpoint": "kb-search",

            "query": query,

            "query_type": query_type,

            "query_metadata": query_metadata,

            "architecture": (
                "CONTEXT KB"
                if query_type == "SPECIFIC"
                else "GENERAL KB"
            ),

            "selected_kb": {

                "KB_ID": clean_value(
                    selected.get("kb_id")
                ),

                "KB_Level": clean_value(
                    row.get("KB_Level")
                ),

                "Title": clean_value(
                    row.get("Title")
                ),

                "Problem": clean_value(
                    row.get("Problem")
                ),

                "Symptoms": clean_value(
                    row.get("Symptoms")
                ),

                "Root_Cause": clean_value(
                    row.get("Root_Cause")
                ),

                "Resolution": clean_value(
                    row.get("Resolution")
                ),

                "Resolution_Type": clean_value(
                    row.get("Resolution_Type")
                ),

                "Category": clean_value(
                    row.get("Category")
                ),

                "Sub_Category": clean_value(
                    row.get("Sub_Category")
                ),

                "Issue_Type": clean_value(
                    row.get("Issue_Type")
                ),

                "Region": clean_value(
                    row.get("Region")
                ),

                "Account": clean_value(
                    row.get("Account")
                ),

                "Project": clean_value(
                    row.get("Project")
                ),

                "Department": clean_value(
                    row.get("Department")
                ),

                "semantic_score": selected.get(
                    "semantic_score"
                ),

                "metadata_score": selected.get(
                    "metadata_score"
                ),

                "final_score": selected.get(
                    "final_score"
                ),

                "matched_metadata": selected.get(
                    "matched_metadata",
                    []
                ),

                "extra_context": selected.get(
                    "extra_context",
                    {}
                )
            },

            "evidence": evidence,

            "answer": answer
        }

    except HTTPException:
        raise

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail=(
                f"KB search failed: "
                f"{str(exc)}"
            )
        )


# ============================================================
# 3. SIMILAR TICKETS
# ============================================================

@app.post("/api/ai/similar-tickets")
def get_similar_tickets(
    request: SimilarTicketRequest
):

    try:

        model = (
            similar_tickets
            .load_embedding_model()
        )

        index = (
            similar_tickets
            .load_faiss_index()
        )

        metadata = (
            similar_tickets
            .load_metadata()
        )

        similar_tickets.verify_alignment(
            index,
            metadata
        )

        query_text = (
            similar_tickets
            .build_query_text(
                issue_description=(
                    request.issue_description
                ),
                region=request.region,
                department=request.department,
                category=request.category,
                sub_category=request.sub_category
            )
        )

        query_embedding = (
            similar_tickets
            .generate_query_embedding(
                model,
                query_text
            )
        )

        results = (
            similar_tickets
            .search_similar_tickets(
                index,
                metadata,
                query_embedding
            )
        )

        if not results:

            return {
                "status": "success",
                "found": False,
                "message": (
                    "No sufficiently similar "
                    "historical tickets found."
                ),
                "tickets": []
            }

        analysis = (
            similar_tickets
            .analyze_patterns(
                results
            )
        )

        similarities = [
            float(
                result["similarity"]
            )
            for result in results
        ]

        confidence = (
            similar_tickets
            .calculate_confidence(
                similarities
            )
        )

        tickets = []

        for rank, result in enumerate(
            results,
            start=1
        ):

            ticket = {}

            for key, value in result.items():

                if key == "similarity":

                    ticket[key] = float(value)

                elif key == "index_position":

                    ticket[key] = int(value)

                else:

                    ticket[key] = clean_value(
                        value
                    )

            ticket["rank"] = rank

            tickets.append(ticket)

        return {

            "status": "success",

            "found": True,

            "query": {

                "issue_description": (
                    request.issue_description
                ),

                "region": request.region,

                "department": request.department,

                "category": request.category,

                "sub_category": request.sub_category
            },

            "similarity": {

                "confidence": confidence,

                "best_score": max(
                    similarities
                ),

                "minimum_threshold": (
                    similar_tickets
                    .MIN_SIMILARITY
                ),

                "top_k": (
                    similar_tickets
                    .TOP_K
                ),

                "tickets_found": len(
                    tickets
                )
            },

            "historical_analysis": {

                "most_likely_root_cause": (
                    analysis["root_cause"]
                ),

                "root_cause_evidence": (
                    analysis["root_cause_count"]
                ),

                "most_common_resolution": (
                    analysis["resolution"]
                ),

                "resolution_evidence": (
                    analysis["resolution_count"]
                ),

                "total_tickets": (
                    analysis["total_tickets"]
                ),

                "root_cause_distribution": {
                    clean_value(k): int(v)
                    for k, v in (
                        analysis[
                            "root_cause_distribution"
                        ].items()
                    )
                },

                "resolution_distribution": {
                    clean_value(k): int(v)
                    for k, v in (
                        analysis[
                            "resolution_distribution"
                        ].items()
                    )
                }
            },

            "tickets": tickets
        }

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail=(
                f"Similar ticket search failed: "
                f"{str(exc)}"
            )
        )


# ============================================================
# 4. TICKET SUMMARIZATION
# ============================================================

@app.post("/api/ai/summarize")
def summarize_tickets(
    request: TicketSummaryRequest
):

    connection = None

    try:

        if not ticket_summarizer.check_ollama():

            raise HTTPException(
                status_code=503,
                detail=(
                    "Ollama is not running or "
                    "llama3.1 model is not available."
                )
            )

        connection = (
            ticket_summarizer
            .connect_database()
        )

        ticket_ids = []

        for ticket_id in request.ticket_ids:

            ticket_id = str(
                ticket_id
            ).strip()

            if (
                ticket_id
                and ticket_id not in ticket_ids
            ):

                ticket_ids.append(
                    ticket_id
                )

        tickets_df = (
            ticket_summarizer
            .fetch_tickets(
                connection,
                ticket_ids
            )
        )

        if tickets_df.empty:

            return {
                "status": "success",
                "found": False,
                "requested_ticket_ids": ticket_ids,
                "tickets": [],
                "message": (
                    "No matching tickets "
                    "were found."
                )
            }

        found_ids = set(
            tickets_df["Ticket_ID"]
            .astype(str)
            .str.strip()
        )

        missing_ids = [
            ticket_id
            for ticket_id in ticket_ids
            if ticket_id not in found_ids
        ]

        summaries = []

        for _, row in tickets_df.iterrows():

            ticket_id = (
                ticket_summarizer
                .safe_value(
                    row.get("Ticket_ID")
                )
            )

            prompt = (
                ticket_summarizer
                .build_ticket_prompt(
                    row
                )
            )

            summary = (
                ticket_summarizer
                .summarize_with_ollama(
                    prompt
                )
            )

            summaries.append(
                {
                    "ticket_id": ticket_id,
                    "summary": summary
                }
            )

        return {

            "status": "success",

            "found": True,

            "requested_ticket_ids": ticket_ids,

            "missing_ticket_ids": missing_ids,

            "tickets_found": len(
                summaries
            ),

            "summaries": summaries
        }

    except HTTPException:
        raise

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail=(
                f"Ticket summarization failed: "
                f"{str(exc)}"
            )
        )

    finally:

        if connection is not None:

            try:
                connection.close()
            except Exception:
                pass


# ============================================================
# 5. RESOLUTION RECOMMENDATION
# ============================================================

@app.post("/api/ai/recommend-resolution")
def recommend_resolution(
    request: ResolutionRecommendationRequest
):

    connection = None

    try:

        model = (
            resolution_recommender
            .load_embedding_model()
        )

        index = (
            resolution_recommender
            .load_faiss_index()
        )

        metadata = (
            resolution_recommender
            .load_metadata()
        )

        resolution_recommender.verify_index_metadata(
            index,
            metadata
        )

        connection = (
            resolution_recommender
            .connect_database()
        )

        query_text = (
            resolution_recommender
            .build_query_text(
                issue=request.issue_description,
                region=request.region,
                department=request.department,
                category=request.category,
                sub_category=request.sub_category
            )
        )

        similar = (
            resolution_recommender
            .search_similar_tickets(
                model=model,
                index=index,
                metadata=metadata,
                query_text=query_text
            )
        )

        if not similar:

            return {
                "status": "success",
                "found": False,
                "message": (
                    "No sufficiently similar "
                    "historical tickets were found."
                ),
                "similar_tickets": [],
                "recommendation": None
            }

        resolution_records = (
            resolution_recommender
            .collect_resolution_data(
                connection,
                similar
            )
        )

        if not resolution_records:

            return {
                "status": "success",
                "found": True,
                "message": (
                    "Similar tickets were found, "
                    "but no resolution information "
                    "was available."
                ),
                "similar_tickets": [],
                "recommendation": None
            }

        recommended = (
            resolution_recommender
            .find_best_resolution(
                resolution_records
            )
        )

        if recommended is None:

            return {
                "status": "success",
                "found": True,
                "message": (
                    "Unable to determine "
                    "recommended resolution."
                ),
                "recommendation": None
            }

        context_parts = []

        if request.region:
            context_parts.append(
                f"Region={request.region}"
            )

        if request.department:
            context_parts.append(
                f"Department={request.department}"
            )

        if request.category:
            context_parts.append(
                f"Category={request.category}"
            )

        if request.sub_category:
            context_parts.append(
                f"Sub_Category={request.sub_category}"
            )

        context = ", ".join(
            context_parts
        )

        prompt = (
            resolution_recommender
            .build_llm_prompt(
                issue=request.issue_description,
                context=context,
                resolution_records=resolution_records,
                recommended_resolution=recommended
            )
        )

        llm_answer = (
            resolution_recommender
            .ask_ollama(
                prompt
            )
        )

        return {

            "status": "success",

            "found": True,

            "new_ticket": {

                "issue_description": (
                    request.issue_description
                ),

                "region": request.region,

                "department": request.department,

                "category": request.category,

                "sub_category": request.sub_category
            },

            "historical_recommendation": recommended,

            "ai_recommendation": (
                llm_answer
                if llm_answer
                else None
            )
        }

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail=(
                f"Resolution recommendation "
                f"failed: {str(exc)}"
            )
        )

    finally:

        if connection is not None:

            try:
                connection.close()
            except Exception:
                pass


# ============================================================
# 6. GENERATE TICKET EMBEDDINGS
# ============================================================

@app.post("/api/ai/generate-embeddings")
def generate_ticket_embeddings(
    request: EmbeddingGenerationRequest
):

    connection = None

    try:

        connection = (
            ticket_embeddings
            .connect_database()
        )

        tickets_df = (
            ticket_embeddings
            .fetch_closed_tickets(
                connection
            )
        )

        original_count = len(
            tickets_df
        )

        model = (
            ticket_embeddings
            .load_embedding_model()
        )

        (
            documents,
            metadata_df
        ) = (
            ticket_embeddings
            .build_ticket_documents(
                tickets_df
            )
        )

        embeddings = (
            ticket_embeddings
            .generate_embeddings(
                model,
                documents
            )
        )

        index = (
            ticket_embeddings
            .build_faiss_index(
                embeddings
            )
        )

        ticket_embeddings.save_outputs(
            index,
            metadata_df
        )

        ticket_embeddings.verify_outputs(
            index,
            metadata_df
        )

        return {

            "status": "success",

            "message": (
                "Ticket embeddings generated "
                "successfully."
            ),

            "tickets_fetched": original_count,

            "tickets_embedded": len(
                metadata_df
            ),

            "faiss_vectors": index.ntotal,

            "embedding_dimension": int(
                embeddings.shape[1]
            ),

            "embedding_model": str(
                ticket_embeddings
                .EMBEDDING_MODEL_DIR
            ),

            "faiss_index": str(
                ticket_embeddings
                .FAISS_INDEX_PATH
            ),

            "metadata": str(
                ticket_embeddings
                .METADATA_PATH
            )
        }

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail=(
                f"Ticket embedding generation "
                f"failed: {str(exc)}"
            )
        )

    finally:

        if connection is not None:

            try:
                connection.close()
            except Exception:
                pass


# ============================================================
# 7. QUERY AI
# ============================================================

@app.post("/api/ai/query")
def query_ai(
    request: QueryAIRequest
):

    try:

        question = request.question.strip()

        if not question:

            raise HTTPException(
                status_code=400,
                detail="Question cannot be empty."
            )

        print()
        print(LINE)
        print("QUERY AI API REQUEST")
        print(LINE)
        print()
        print(
            f"Question: {question}"
        )

        answer = (
            query_agent
            .process_query(
                question
            )
        )

        if answer is None:

            raise HTTPException(
                status_code=500,
                detail=(
                    "Query AI returned no answer."
                )
            )

        if isinstance(answer, dict):

            return {
                "status": "success",
                "question": question,
                "result": answer
            }

        return {
            "status": "success",
            "question": question,
            "answer": str(answer)
        }

    except HTTPException:
        raise

    except Exception as exc:

        print(
            f"QUERY AI ERROR: {str(exc)}"
        )

        raise HTTPException(
            status_code=500,
            detail=(
                f"Query AI failed: "
                f"{str(exc)}"
            )
        )


# ============================================================
# ROOT
# ============================================================

@app.get("/")
def root():

    return {

        "service": "IT Helpdesk AI Service",

        "status": "running",

        "version": "1.0.0",

        "endpoints": {

            "health":
                "GET /api/ai/health",

            "similarity_search":
                "POST /api/similarity-search",

            "kb_search":
                "POST /api/kb-search",

            "similar_tickets":
                "POST /api/ai/similar-tickets",

            "summarize":
                "POST /api/ai/summarize",

            "recommend_resolution":
                "POST /api/ai/recommend-resolution",

            "generate_embeddings":
                "POST /api/ai/generate-embeddings",

            "query":
                "POST /api/ai/query"
        }
    }


# ============================================================
# RUN DIRECTLY
# ============================================================

if __name__ == "__main__":

    import uvicorn

    uvicorn.run(
        "src.ai.ai_service:app",
        host="127.0.0.1",
        port=8001,
        reload=False
    )

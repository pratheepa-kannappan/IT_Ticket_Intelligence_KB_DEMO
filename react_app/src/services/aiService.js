/**
 * ============================================================
 * IT HELPDESK TICKET INTELLIGENCE
 * REACT AI SERVICE
 * ============================================================
 *
 * Connects React frontend directly to the Python FastAPI
 * AI service.
 *
 * FastAPI:
 * http://127.0.0.1:8001
 *
 * ============================================================
 */

// ============================================================
// FASTAPI BASE URL
// ============================================================

const AI_BASE_URL =
    "http://127.0.0.1:8001";


// ============================================================
// 1. AI HEALTH CHECK
// ============================================================

export async function checkAIHealth() {

    const response =
        await fetch(
            `${AI_BASE_URL}/api/ai/health`
        );

    if (!response.ok) {

        throw new Error(
            "AI service health check failed."
        );
    }

    return await response.json();
}


// ============================================================
// 2. GET SIMILAR TICKETS
// ============================================================

export async function getSimilarTickets(data) {

    const response =
        await fetch(
            `${AI_BASE_URL}/api/ai/similar-tickets`,
            {
                method: "POST",

                headers: {
                    "Content-Type":
                        "application/json"
                },

                body:
                    JSON.stringify(data)
            }
        );

    if (!response.ok) {

        const error =
            await response.json()
                .catch(() => ({}));

        throw new Error(
            error.detail ||
            error.message ||
            "Failed to get similar tickets."
        );
    }

    return await response.json();
}


// ============================================================
// 3. SUMMARIZE TICKETS
// ============================================================

export async function summarizeTicket(data) {

    const response =
        await fetch(
            `${AI_BASE_URL}/api/ai/summarize`,
            {
                method: "POST",

                headers: {
                    "Content-Type":
                        "application/json"
                },

                body:
                    JSON.stringify(data)
            }
        );

    if (!response.ok) {

        const error =
            await response.json()
                .catch(() => ({}));

        throw new Error(
            error.detail ||
            error.message ||
            "Failed to summarize tickets."
        );
    }

    return await response.json();
}


// ============================================================
// 4. RECOMMEND RESOLUTION
// ============================================================

export async function recommendResolution(data) {

    const response =
        await fetch(
            `${AI_BASE_URL}/api/ai/recommend-resolution`,
            {
                method: "POST",

                headers: {
                    "Content-Type":
                        "application/json"
                },

                body:
                    JSON.stringify(data)
            }
        );

    if (!response.ok) {

        const error =
            await response.json()
                .catch(() => ({}));

        throw new Error(
            error.detail ||
            error.message ||
            "Failed to recommend resolution."
        );
    }

    return await response.json();
}


// ============================================================
// 5. GENERATE TICKET EMBEDDINGS
// ============================================================

export async function generateEmbeddings(data) {

    const response =
        await fetch(
            `${AI_BASE_URL}/api/ai/generate-embeddings`,
            {
                method: "POST",

                headers: {
                    "Content-Type":
                        "application/json"
                },

                body:
                    JSON.stringify(data)
            }
        );

    if (!response.ok) {

        const error =
            await response.json()
                .catch(() => ({}));

        throw new Error(
            error.detail ||
            error.message ||
            "Failed to generate ticket embeddings."
        );
    }

    return await response.json();
}


// ============================================================
// 6. QUERY AI
// ============================================================
//
// FastAPI:
//
// POST /api/ai/query
//
// Request:
//
// {
//     "question":
//         "Tell me about the IT issues in Project B."
// }
//
// ============================================================

export async function askAI(question) {

    // --------------------------------------------------------
    // Validate question
    // --------------------------------------------------------

    if (
        question === undefined ||
        question === null
    ) {

        throw new Error(
            "Question is required."
        );
    }


    const cleanQuestion =
        String(question).trim();


    if (!cleanQuestion) {

        throw new Error(
            "Question cannot be empty."
        );
    }


    // --------------------------------------------------------
    // Send request to FastAPI
    // --------------------------------------------------------

    const response =
        await fetch(
            `${AI_BASE_URL}/api/ai/query`,
            {
                method: "POST",

                headers: {
                    "Content-Type":
                        "application/json"
                },
                body:
                    JSON.stringify({
                        question:
                            cleanQuestion
                    })
            }
        );
    // --------------------------------------------------------
    // Handle error
    // --------------------------------------------------------
    if (!response.ok) {
        const error =
            await response.json()
                .catch(() => ({}));
        throw new Error(
            error.detail ||
            error.message ||
            "AI query failed."
        );
    }
    // --------------------------------------------------------
    // Return AI response
    // --------------------------------------------------------
    return await response.json();
}
// ============================================================
// DEFAULT EXPORT
// ============================================================
export default {
    checkAIHealth,
    askAI,
    getSimilarTickets,
    summarizeTicket,
    recommendResolution,
    generateEmbeddings
};

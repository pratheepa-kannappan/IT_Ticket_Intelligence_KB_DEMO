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
// First request:
//
// {
//     "question":
//         "Tell me about the IT issues in Project B."
// }
//
// Follow-up request:
//
// {
//     "question":
//         "What about February?",
//
//     "conversation_id":
//         "existing-conversation-id"
// }
//
// FastAPI response:
//
// {
//     "status": "success",
//     "question": "...",
//     "conversation_id": "...",
//     "conversation": {
//         "active": true,
//         "history_turns": 2
//     },
//     "answer": "..."
// }
//
// ============================================================

export async function askAI(
    question,
    conversationId = null
) {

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


    // --------------------------------------------------------
    // Clean question
    // --------------------------------------------------------

    const cleanQuestion =
        String(question).trim();


    // --------------------------------------------------------
    // Validate cleaned question
    // --------------------------------------------------------

    if (!cleanQuestion) {

        throw new Error(
            "Question cannot be empty."
        );
    }


    // --------------------------------------------------------
    // Build request body
    // --------------------------------------------------------

    const requestBody = {

        question:
            cleanQuestion

    };


    // --------------------------------------------------------
    // Add conversation ID when available
    // --------------------------------------------------------
    //
    // First question:
    //
    // {
    //     "question": "..."
    // }
    //
    // Follow-up question:
    //
    // {
    //     "question": "...",
    //     "conversation_id": "..."
    // }
    //
    // --------------------------------------------------------

    if (
        conversationId !== undefined &&
        conversationId !== null &&
        String(conversationId).trim()
    ) {

        requestBody.conversation_id =
            String(conversationId).trim();

    }


    // --------------------------------------------------------
    // Debug logging
    // --------------------------------------------------------

    console.log(
        "Sending question to AI..."
    );

    console.log(
        "Question:",
        cleanQuestion
    );

    console.log(
        "Conversation ID:",
        conversationId
    );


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
                    JSON.stringify(
                        requestBody
                    )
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
    // Read response
    // --------------------------------------------------------

    const result =
        await response.json();


    // --------------------------------------------------------
    // Debug response
    // --------------------------------------------------------

    console.log(
        "AI response received:"
    );

    console.log(
        result
    );


    // --------------------------------------------------------
    // Return response
    // --------------------------------------------------------

    return result;
}


// ============================================================
// 7. RESET QUERY AI CONVERSATION
// ============================================================
//
// FastAPI:
//
// POST /api/ai/query/reset
//
// Request:
//
// {
//     "question": "reset",
//     "conversation_id": "existing-id"
// }
//
// ============================================================

export async function resetAIConversation(
    conversationId
) {

    // --------------------------------------------------------
    // Validate conversation ID
    // --------------------------------------------------------

    if (
        conversationId === undefined ||
        conversationId === null ||
        !String(conversationId).trim()
    ) {

        throw new Error(
            "Conversation ID is required."
        );
    }


    // --------------------------------------------------------
    // Send reset request
    // --------------------------------------------------------

    const response =
        await fetch(
            `${AI_BASE_URL}/api/ai/query/reset`,
            {
                method: "POST",

                headers: {
                    "Content-Type":
                        "application/json"
                },

                body:
                    JSON.stringify({

                        question:
                            "reset",

                        conversation_id:
                            String(
                                conversationId
                            ).trim()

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
            "Failed to reset AI conversation."
        );
    }


    // --------------------------------------------------------
    // Return response
    // --------------------------------------------------------

    return await response.json();
}


// ============================================================
// DEFAULT EXPORT
// ============================================================

export default {

    checkAIHealth,

    askAI,

    resetAIConversation,

    getSimilarTickets,

    summarizeTicket,

    recommendResolution,

    generateEmbeddings

};

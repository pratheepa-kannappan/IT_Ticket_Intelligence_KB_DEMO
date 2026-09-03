/**
 * ============================================================
 * IT HELPDESK TICKET INTELLIGENCE
 * MAIN APPLICATION
 * ============================================================
 *
 * Layout:
 *
 * App
 *  |
 *  +-- Navbar
 *  |
 *  +-- app-layout
 *       |
 *       +-- Sidebar
 *       |
 *       +-- main-area
 *              |
 *              +-- Active Page
 *
 * Pages:
 *  - AI Query
 *  - Knowledge Base
 *  - Similar Tickets
 *  - Similarity Search
 *  - Ticket Summary
 *  - Resolution Recommendation
 *
 * Existing component and function names are preserved.
 * ============================================================
 */

import { useState } from "react";

import Navbar from "./components/Navbar";
import Sidebar from "./components/Sidebar";

import "./app.css";

import AIQuery from "./pages/AIQuery";
import KnowledgeBase from "./pages/KnowledgeBase";
import SimilarTickets from "./pages/SimilarTickets";
import SimilaritySearch from "./pages/SimilaritySearch";
import TicketSummary from "./pages/TicketSummary";
import ResolutionRecommendation from "./pages/ResolutionRecommendation";


function App() {

    const [activePage, setActivePage] =
        useState("ai-query");


    return (

        <div className="app">

            {/* ==================================================
                TOP NAVBAR
            ================================================== */}

            <Navbar
                activePage={activePage}
            />


            {/* ==================================================
                APPLICATION BODY
            ================================================== */}

            <div className="app-layout">

                {/* ==================================================
                    LEFT SIDEBAR
                ================================================== */}

                <Sidebar
                    activePage={activePage}
                    setActivePage={setActivePage}
                />


                {/* ==================================================
                    MAIN AREA
                ================================================== */}

                <div className="main-area">

                    <main className="app-content">

                        {/* ==================================================
                            AI QUERY
                        ================================================== */}

                        {activePage === "ai-query" && (
                            <AIQuery />
                        )}


                        {/* ==================================================
                            KNOWLEDGE BASE
                        ================================================== */}

                        {activePage === "knowledge-base" && (
                            <KnowledgeBase />
                        )}


                        {/* ==================================================
                            SIMILAR TICKETS
                        ================================================== */}

                        {activePage === "similar-tickets" && (
                            <SimilarTickets />
                        )}


                        {/* ==================================================
                            SIMILARITY SEARCH
                        ================================================== */}

                        {activePage === "similarity-search" && (
                            <SimilaritySearch />
                        )}


                        {/* ==================================================
                            TICKET SUMMARY
                        ================================================== */}

                        {activePage === "ticket-summary" && (
                            <TicketSummary />
                        )}


                        {/* ==================================================
                            RESOLUTION RECOMMENDATION
                        ================================================== */}

                        {activePage === "resolution-recommendation" && (
                            <ResolutionRecommendation />
                        )}

                    </main>

                </div>

            </div>

        </div>

    );
}


export default App;

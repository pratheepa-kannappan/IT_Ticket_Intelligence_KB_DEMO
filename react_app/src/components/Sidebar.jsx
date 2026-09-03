import React from "react";

function Sidebar({ activePage, setActivePage }) {

    const navigationItems = [
        {
            id: "ai-query",
            label: "AI Query",
            icon: "✦"
        },
        {
            id: "knowledge-base",
            label: "Knowledge Base",
            icon: "▤"
        },
        {
            id: "similar-tickets",
            label: "Similar Tickets",
            icon: "◉"
        },
        {
            id: "similarity-search",
            label: "Similarity Search",
            icon: "⌕"
        },
        {
            id: "ticket-summary",
            label: "Ticket Summary",
            icon: "≡"
        },
        {
            id: "resolution-recommendation",
            label: "Resolution Recommendation",
            icon: "✓"
        }
    ];

    return (
        <aside className="sidebar">

            {/* =====================================================
                PRODAPT BRAND
            ===================================================== */}

            <div className="sidebar-brand">

                <div className="prodapt-logo">
                    Prodapt<span>•</span>
                </div>

                <div className="brand-product">
                    <span className="brand-product-dot"></span>
                    IT Helpdesk AI
                </div>

            </div>


            {/* =====================================================
                NAVIGATION
            ===================================================== */}

            <div className="sidebar-navigation">

                <div className="navigation-section-title">
                    AI SERVICES
                </div>

                <nav className="navigation-menu">

                    {navigationItems.map((item) => (

                        <button
                            key={item.id}
                            className={`nav-button ${
                                activePage === item.id ? "active" : ""
                            }`}
                            onClick={() => setActivePage(item.id)}
                        >

                            <span className="nav-icon">
                                {item.icon}
                            </span>

                            <span className="nav-label">
                                {item.label}
                            </span>

                        </button>

                    ))}

                </nav>

            </div>


            {/* =====================================================
                SIDEBAR FOOTER
            ===================================================== */}

            <div className="sidebar-footer">

                <div className="service-status">

                    <span className="status-dot"></span>

                    <span>
                        AI Service Online
                    </span>

                </div>

                <div className="sidebar-footer-subtitle">
                    IT Helpdesk Intelligence
                </div>

            </div>

        </aside>
    );
}

export default Sidebar;

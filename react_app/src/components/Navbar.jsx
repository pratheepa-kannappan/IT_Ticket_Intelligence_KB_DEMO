function Navbar({ activePage }) {


    const getPageTitle = () => {

        switch (activePage) {

            case "ai-query":
                return "AI Query";

            case "knowledge-base":
                return "Knowledge Base";

            case "similar-tickets":
                return "Similar Tickets";

            case "similarity-search":
                return "Similarity Search";

            case "ticket-summary":
                return "Ticket Summary";

            case "resolution-recommendation":
                return "Resolution Recommendation";

            default:
                return "AI Query";
        }
    };


    return (

        <header className="top-bar">

            {/* ==================================================
                BREADCRUMB
            ================================================== */}

            <div>

                <span className="breadcrumb">
                    IT Helpdesk
                </span>

                <span className="breadcrumb-separator">
                    /
                </span>

                <span className="current-page">
                    {getPageTitle()}
                </span>

            </div>


            {/* ==================================================
                SERVICE STATUS
            ================================================== */}

            <div className="top-bar-status">

                <span className="status-dot"></span>

                <span>
                    AI Service Connected
                </span>

            </div>

        </header>

    );
}


export default Navbar;

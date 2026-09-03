function MetricCard({
    title,
    value,
    subtitle = "",
    icon = "",
    className = ""
}) {

    return (

        <div className={`metric-card ${className}`}>

            {/* ICON */}

            <div className="metric-card-icon">
                {icon}
            </div>


            {/* CONTENT */}

            <div className="metric-card-content">

                <div className="metric-card-title">
                    {title}
                </div>


                <div className="metric-card-value">
                    {value}
                </div>


                {subtitle && (
                    <div className="metric-card-subtitle">
                        {subtitle}
                    </div>
                )}

            </div>

        </div>

    );
}


export default MetricCard;

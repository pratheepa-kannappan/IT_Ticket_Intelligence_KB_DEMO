function Loading({
    message = "Loading..."
}) {

    return (

        <div className="loading-container">

            <div className="loading-spinner"></div>

            <div className="loading-message">
                {message}
            </div>

        </div>

    );
}


export default Loading;

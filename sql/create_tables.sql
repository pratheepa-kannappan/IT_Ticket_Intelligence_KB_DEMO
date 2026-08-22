-- ============================================================
-- IT HELPDESK TICKET INTELLIGENCE KB
-- CREATE TABLES
-- ============================================================

CREATE DATABASE IF NOT EXISTS IT_HELPDESK_DB
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE IT_HELPDESK_DB;


CREATE TABLE IF NOT EXISTS tickets (

    Ticket_ID VARCHAR(30) NOT NULL,

    Created_Date DATETIME NOT NULL,
    Closed_Date DATETIME NULL,

    Region VARCHAR(50),
    Country VARCHAR(100),
    Account VARCHAR(100),
    Project VARCHAR(100),
    Department VARCHAR(100),

    Employee_ID VARCHAR(50),

    Category VARCHAR(100),
    Sub_Category VARCHAR(100),
    Issue_Type VARCHAR(150),
    Request_Type VARCHAR(100),
    Priority VARCHAR(30),

    Assignment_Group VARCHAR(100),
    Assigned_Engineer VARCHAR(50),

    Issue_Description TEXT,
    Root_Cause TEXT,

    Resolution_Type VARCHAR(150),
    Resolution_Description TEXT,
    Closure_Code VARCHAR(100),

    Resolution_Time_Hours DECIMAL(10,2),

    SLA_Status VARCHAR(30),
    Original_SLA_Status VARCHAR(30),

    Status VARCHAR(30),

    Created_Year INT,
    Created_Month INT,
    Created_Month_Name VARCHAR(20),
    Created_Week INT,
    Created_Year_Month VARCHAR(7),

    Resolution_Time_Bucket VARCHAR(30),

    PRIMARY KEY (Ticket_ID)

);


-- Indexes for dashboard/search performance

CREATE INDEX idx_ticket_created
    ON tickets(Created_Date);

CREATE INDEX idx_ticket_region
    ON tickets(Region);

CREATE INDEX idx_ticket_account
    ON tickets(Account);

CREATE INDEX idx_ticket_project
    ON tickets(Project);

CREATE INDEX idx_ticket_department
    ON tickets(Department);

CREATE INDEX idx_ticket_category
    ON tickets(Category);

CREATE INDEX idx_ticket_priority
    ON tickets(Priority);

CREATE INDEX idx_ticket_sla
    ON tickets(SLA_Status);

CREATE INDEX idx_ticket_status
    ON tickets(Status);

CREATE INDEX idx_ticket_resolution
    ON tickets(Resolution_Type);

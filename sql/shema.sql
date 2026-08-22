-- IT HELPDESK TICKET INTELLIGENCE KB
-- DATABASE SCHEMA

CREATE DATABASE IF NOT EXISTS IT_HELPDESK_DB
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE IT_HELPDESK_DB;



-- MAIN TICKETS TABLE


CREATE TABLE IF NOT EXISTS tickets (

    -- Ticket Identification

    Ticket_ID VARCHAR(30) NOT NULL,

    -- Dates

    Created_Date DATETIME NOT NULL,
    Closed_Date DATETIME NULL,

    -- Organization / Location

    Region VARCHAR(50),
    Country VARCHAR(100),
    Account VARCHAR(100),
    Project VARCHAR(100),
    Department VARCHAR(100),

    Employee_ID VARCHAR(50),

    -- Classification

    Category VARCHAR(100),
    Sub_Category VARCHAR(100),
    Issue_Type VARCHAR(150),
    Request_Type VARCHAR(100),
    Priority VARCHAR(30),

    -- Assignment

    Assignment_Group VARCHAR(100),
    Assigned_Engineer VARCHAR(50),

    -- Problem Information

    Issue_Description TEXT,
    Root_Cause TEXT,

    -- Resolution Information

    Resolution_Type VARCHAR(150),
    Resolution_Description TEXT,
    Closure_Code VARCHAR(100),

    Resolution_Time_Hours DECIMAL(10,2),

    -- SLA

    SLA_Status VARCHAR(30),
    Original_SLA_Status VARCHAR(30),

    -- Ticket Status

    Status VARCHAR(30),

    -- Analytics Fields

    Created_Year INT,
    Created_Month INT,
    Created_Month_Name VARCHAR(20),
    Created_Week INT,
    Created_Year_Month VARCHAR(7),

    Resolution_Time_Bucket VARCHAR(30),

    -- Primary Key

    PRIMARY KEY (Ticket_ID)

);

-- INDEXES

CREATE INDEX idx_created_date
ON tickets (Created_Date);

CREATE INDEX idx_closed_date
ON tickets (Closed_Date);

CREATE INDEX idx_region
ON tickets (Region);

CREATE INDEX idx_country
ON tickets (Country);

CREATE INDEX idx_account
ON tickets (Account);

CREATE INDEX idx_project
ON tickets (Project);

CREATE INDEX idx_department
ON tickets (Department);

CREATE INDEX idx_category
ON tickets (Category);

CREATE INDEX idx_sub_category
ON tickets (Sub_Category);

CREATE INDEX idx_priority
ON tickets (Priority);

CREATE INDEX idx_assignment_group
ON tickets (Assignment_Group);

CREATE INDEX idx_sla_status
ON tickets (SLA_Status);

CREATE INDEX idx_status
ON tickets (Status);

CREATE INDEX idx_resolution_type
ON tickets (Resolution_Type);

CREATE INDEX idx_created_year_month
ON tickets (Created_Year_Month);

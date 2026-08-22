-- IT HELPDESK TICKET INTELLIGENCE KB
-- ANALYTICS QUERIES
USE IT_HELPDESK_DB;

-- 1. OVERALL METRICS
SELECT
    COUNT(*) AS Total_Tickets,
    SUM(
        CASE
            WHEN Status = 'Closed'
            THEN 1
            ELSE 0
        END
    ) AS Closed_Tickets,
    SUM(
        CASE
            WHEN Status <> 'Closed'
            THEN 1
            ELSE 0
        END
    ) AS Open_Tickets,
    ROUND(
        AVG(Resolution_Time_Hours),
        2
    ) AS Average_Resolution_Hours,
    ROUND(
        AVG(
            CASE
                WHEN Resolution_Time_Hours IS NOT NULL
                THEN Resolution_Time_Hours
            END
        ),
        2
    ) AS Avg_Resolution_Hours
FROM tickets;

-- 2. MEDIAN RESOLUTION TIME
-- MySQL 8+
SELECT
    ROUND(
        AVG(Resolution_Time_Hours),
        2
    ) AS Median_Resolution_Hours
FROM (
    SELECT
        Resolution_Time_Hours,
        ROW_NUMBER() OVER (
            ORDER BY Resolution_Time_Hours
        ) AS Row_Num,
        COUNT(*) OVER () AS Total_Rows
    FROM tickets
    WHERE Resolution_Time_Hours IS NOT NULL
) AS x
WHERE Row_Num IN (
    FLOOR((Total_Rows + 1) / 2),
    CEIL((Total_Rows + 1) / 2)
);

-- 3. SLA COMPLIANCE
SELECT
    COUNT(*) AS Total_Tickets,
    SUM(
        CASE
            WHEN SLA_Status = 'Met'
            THEN 1
            ELSE 0
        END
    ) AS SLA_Met,
    SUM(
        CASE
            WHEN SLA_Status = 'Breached'
            THEN 1
            ELSE 0
        END
    ) AS SLA_Breached,
    ROUND(
        100.0 *
        SUM(
            CASE
                WHEN SLA_Status = 'Met'
                THEN 1
                ELSE 0
            END
        )
        / NULLIF(
            COUNT(
                CASE
                    WHEN SLA_Status IN ('Met', 'Breached')
                    THEN 1
                END
            ),
            0
        ),
        2
    ) AS SLA_Compliance_Percentage
FROM tickets;

-- 4. TICKETS BY PRIORITY
SELECT
    Priority,
    COUNT(*) AS Ticket_Count,
    ROUND(
        AVG(Resolution_Time_Hours),
        2
    ) AS Avg_Resolution_Hours
FROM tickets
GROUP BY Priority
ORDER BY Ticket_Count DESC;

-- 5. TICKETS BY CATEGORY
SELECT
    Category,
    COUNT(*) AS Ticket_Count,
    ROUND(
        AVG(Resolution_Time_Hours),
        2
    ) AS Avg_Resolution_Hours,
    ROUND(
        AVG(
            CASE
                WHEN SLA_Status = 'Met'
                THEN 1
                ELSE 0
            END
        ) * 100,
        2
    ) AS SLA_Compliance_Percentage
FROM tickets
GROUP BY Category
ORDER BY Ticket_Count DESC;

-- 6. TICKETS BY SUB-CATEGORY
SELECT
    Category,
    Sub_Category,
    COUNT(*) AS Ticket_Count,
    ROUND(
        AVG(Resolution_Time_Hours),
        2
    ) AS Avg_Resolution_Hours
FROM tickets
GROUP BY
    Category,
    Sub_Category

ORDER BY Ticket_Count DESC;

-- 7. REGION ANALYSIS
SELECT
    Region,
    COUNT(*) AS Ticket_Count,
    ROUND(
        AVG(Resolution_Time_Hours),
        2
    ) AS Avg_Resolution_Hours,
    ROUND(
        100 *
        AVG(
            CASE
                WHEN SLA_Status = 'Met'
                THEN 1
                ELSE 0
            END
        ),
        2
    ) AS SLA_Compliance_Percentage
FROM tickets
GROUP BY Region
ORDER BY Ticket_Count DESC;

-- 8. COUNTRY ANALYSIS
SELECT
    Country,
    COUNT(*) AS Ticket_Count,
    ROUND(
        AVG(Resolution_Time_Hours),
        2
    ) AS Avg_Resolution_Hours,
    ROUND(
        100 *
        AVG(
            CASE
                WHEN SLA_Status = 'Met'
                THEN 1
                ELSE 0
            END
        ),
        2
    ) AS SLA_Compliance_Percentage
FROM tickets
GROUP BY Country
ORDER BY Ticket_Count DESC;

-- 9. ACCOUNT ANALYSIS
SELECT
    Account,
    COUNT(*) AS Ticket_Count,
    ROUND(
        AVG(Resolution_Time_Hours),
        2
    ) AS Avg_Resolution_Hours,
    ROUND(
        100 *
        AVG(
            CASE
                WHEN SLA_Status = 'Met'
                THEN 1
                ELSE 0
            END
        ),
        2
    ) AS SLA_Compliance_Percentage
FROM tickets
GROUP BY Account
ORDER BY Ticket_Count DESC;

-- 10. PROJECT ANALYSIS
SELECT
    Project,
    COUNT(*) AS Ticket_Count,
    ROUND(
        AVG(Resolution_Time_Hours),
        2
    ) AS Avg_Resolution_Hours,
    ROUND(
        100 *
        AVG(
            CASE
                WHEN SLA_Status = 'Met'
                THEN 1
                ELSE 0
            END
        ),
        2
    ) AS SLA_Compliance_Percentage
FROM tickets
GROUP BY Project
ORDER BY Ticket_Count DESC;

-- 11. DEPARTMENT ANALYSIS
SELECT
    Department,
    COUNT(*) AS Ticket_Count,
    ROUND(
        AVG(Resolution_Time_Hours),
        2
    ) AS Avg_Resolution_Hours,
    ROUND(
        100 *
        AVG(
            CASE
                WHEN SLA_Status = 'Met'
                THEN 1
                ELSE 0
            END
        ),
        2
    ) AS SLA_Compliance_Percentage
FROM tickets
GROUP BY Department
ORDER BY Ticket_Count DESC;

-- 12. MONTHLY TICKET TREND
SELECT
    Created_Year,
    Created_Month,
    Created_Year_Month,
    COUNT(*) AS Ticket_Count,
    ROUND(
        AVG(Resolution_Time_Hours),
        2
    ) AS Avg_Resolution_Hours
FROM tickets
GROUP BY
    Created_Year,
    Created_Month,
    Created_Year_Month
ORDER BY
    Created_Year,
    Created_Month;

-- 13. WEEKLY TICKET TREND
SELECT
    Created_Year,
    Created_Week,
    COUNT(*) AS Ticket_Count,
    ROUND(
        AVG(Resolution_Time_Hours),
        2
    ) AS Avg_Resolution_Hours
FROM tickets
GROUP BY
    Created_Year,
    Created_Week
ORDER BY
    Created_Year,
    Created_Week;

-- 14. MOST COMMON RESOLUTION TYPES
SELECT
    Resolution_Type,
    COUNT(*) AS Ticket_Count,
    ROUND(
        AVG(Resolution_Time_Hours),
        2
    ) AS Avg_Resolution_Hours
FROM tickets
GROUP BY Resolution_Type
ORDER BY Ticket_Count DESC;

-- 15. ROOT CAUSE ANALYSIS
SELECT
    Root_Cause,
    COUNT(*) AS Ticket_Count,
    ROUND(
        AVG(Resolution_Time_Hours),
        2
    ) AS Avg_Resolution_Hours
FROM tickets
WHERE Root_Cause IS NOT NULL
GROUP BY Root_Cause
ORDER BY Ticket_Count DESC;

-- 16. CLOSURE CODE ANALYSIS

SELECT
    Closure_Code,
    COUNT(*) AS Ticket_Count,
    ROUND(
        AVG(Resolution_Time_Hours),
        2
    ) AS Avg_Resolution_Hours
FROM tickets
GROUP BY Closure_Code
ORDER BY Ticket_Count DESC;

-- 17. ASSIGNMENT GROUP PERFORMANCE

SELECT
    Assignment_Group,
    COUNT(*) AS Ticket_Count,
    ROUND(
        AVG(Resolution_Time_Hours),
        2
    ) AS Avg_Resolution_Hours,
    ROUND(
        100 *
        AVG(
            CASE
                WHEN SLA_Status = 'Met'
                THEN 1
                ELSE 0
            END
        ),
        2
    ) AS SLA_Compliance_Percentage
FROM tickets
GROUP BY Assignment_Group
ORDER BY Ticket_Count DESC;

-- 18. ENGINEER PERFORMANCE

SELECT
    Assigned_Engineer,
    COUNT(*) AS Ticket_Count,
    ROUND(
        AVG(Resolution_Time_Hours),
        2
    ) AS Avg_Resolution_Hours,
    ROUND(
        100 *
        AVG(
            CASE
                WHEN SLA_Status = 'Met'
                THEN 1
                ELSE 0
            END
        ),
        2
    ) AS SLA_Compliance_Percentage
FROM tickets
GROUP BY Assigned_Engineer
ORDER BY Ticket_Count DESC;

-- 19. RESOLUTION TIME BUCKET

SELECT
    Resolution_Time_Bucket,
    COUNT(*) AS Ticket_Count,
    ROUND(
        100 * COUNT(*) /
        (SELECT COUNT(*) FROM tickets),
        2
    ) AS Percentage
FROM tickets
GROUP BY Resolution_Time_Bucket
ORDER BY Ticket_Count DESC;

-- 20. CATEGORY + PRIORITY

SELECT
    Category,
    Priority,
    COUNT(*) AS Ticket_Count,
    ROUND(
        AVG(Resolution_Time_Hours),
        2
    ) AS Avg_Resolution_Hours
FROM tickets
GROUP BY
    Category,
    Priority
ORDER BY
    Category,
    Ticket_Count DESC;

-- 21. REGION + CATEGORY

SELECT
    Region,
    Category,
    COUNT(*) AS Ticket_Count,
    ROUND(
        AVG(Resolution_Time_Hours),
        2
    ) AS Avg_Resolution_Hours
FROM tickets
GROUP BY
    Region,
    Category
ORDER BY
    Region,
    Ticket_Count DESC;

-- 22. ACCOUNT + CATEGORY
SELECT
    Account,
    Category,
    COUNT(*) AS Ticket_Count,
    ROUND(
        AVG(Resolution_Time_Hours),
        2
    ) AS Avg_Resolution_Hours
FROM tickets
GROUP BY
    Account,
    Category
ORDER BY
    Account,
    Ticket_Count DESC;

-- 23. PROJECT + CATEGORY

SELECT
    Project,
    Category,
    COUNT(*) AS Ticket_Count,
    ROUND(
        AVG(Resolution_Time_Hours),
        2
    ) AS Avg_Resolution_Hours
FROM tickets
GROUP BY
    Project,
    Category
ORDER BY
    Project,
    Ticket_Count DESC;

-- 24. RECURRING EXACT ISSUES

SELECT
    Issue_Description,
    COUNT(*) AS Occurrence_Count,
    ROUND(
        AVG(Resolution_Time_Hours),
        2
    ) AS Avg_Resolution_Hours
FROM tickets
GROUP BY Issue_Description
HAVING COUNT(*) > 1
ORDER BY Occurrence_Count DESC
LIMIT 100;

-- 25. RECURRING PROBLEM + ROOT CAUSE

SELECT
    Issue_Type,
    Root_Cause,
    COUNT(*) AS Occurrence_Count,
    ROUND(
        AVG(Resolution_Time_Hours),
        2
    ) AS Avg_Resolution_Hours
FROM tickets
GROUP BY
    Issue_Type,
    Root_Cause
HAVING COUNT(*) > 1
ORDER BY Occurrence_Count DESC;

-- 26. TOP AUTOMATION CANDIDATES
SELECT
    Issue_Type,
    Resolution_Type,
    COUNT(*) AS Ticket_Count,
    ROUND(
        AVG(Resolution_Time_Hours),
        2
    ) AS Avg_Resolution_Hours,
    ROUND(
        100 *
        AVG(
            CASE
                WHEN SLA_Status = 'Met'
                THEN 1
                ELSE 0
            END
        ),
        2
    ) AS SLA_Compliance_Percentage
FROM tickets
GROUP BY
    Issue_Type,
    Resolution_Type
HAVING COUNT(*) >= 20
ORDER BY Ticket_Count DESC;

-- 27. TICKETS BY STATUS

SELECT
    Status,
    COUNT(*) AS Ticket_Count
FROM tickets
GROUP BY Status
ORDER BY Ticket_Count DESC;

-- 28. TICKETS BY REQUEST TYPE

SELECT
    Request_Type,
    COUNT(*) AS Ticket_Count,
    ROUND(
        AVG(Resolution_Time_Hours),
        2
    ) AS Avg_Resolution_Hours
FROM tickets
GROUP BY Request_Type
ORDER BY Ticket_Count DESC;

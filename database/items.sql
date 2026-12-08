-- Item / Catalog Management

use campus_lending;

-- NOTE: the Items table itself is created in the schema file.
-- Run this file AFTER the schema (it uses Items, Loans and Reservations).


-- ===============================
-- Drop old versions
-- ===============================

DROP VIEW IF EXISTS AvailableItems;
DROP VIEW IF EXISTS ItemCatalog;

DROP TRIGGER IF EXISTS BeforeItemInsert;
DROP TRIGGER IF EXISTS BeforeItemUpdate;
DROP TRIGGER IF EXISTS BeforeItemDelete;


-- ===============================
-- View Item Catalog
-- ===============================

-- every item plus its current availability

CREATE VIEW ItemCatalog AS
SELECT
    i.ItemID,
    i.ItemName,
    i.Category,
    i.Description,
    i.ItemCondition,
    i.IsActive,
    CASE
        WHEN i.IsActive = FALSE THEN 'Inactive'
        WHEN EXISTS (
            SELECT 1 FROM Loans l
            WHERE l.ItemID = i.ItemID AND l.ReturnDate IS NULL
        ) THEN 'Checked Out'
        WHEN EXISTS (
            SELECT 1 FROM Reservations r
            WHERE r.ItemID = i.ItemID AND r.Status = 'Pending'
        ) THEN 'Reserved'
        ELSE 'Available'
    END AS Availability,
    (
        SELECT COUNT(*) FROM Reservations r
        WHERE r.ItemID = i.ItemID AND r.Status = 'Pending'
    ) AS PendingReservations
FROM Items i;


-- ===============================
-- View Available Items
-- ===============================

CREATE VIEW AvailableItems AS
SELECT * FROM ItemCatalog WHERE Availability = 'Available';


DELIMITER $$

-- ===============================
-- Before Insert Trigger
-- ===============================

-- check a new item before it is added

CREATE TRIGGER BeforeItemInsert
BEFORE INSERT ON Items
FOR EACH ROW
BEGIN
    -- remove extra spaces
    SET NEW.ItemName = TRIM(NEW.ItemName);
    SET NEW.Category = TRIM(NEW.Category);

    IF NEW.ItemName = '' THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Item name cannot be blank';
    END IF;

    IF NEW.Category = '' THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Category cannot be blank';
    END IF;
END$$


-- ===============================
-- Before Update Trigger
-- ===============================

-- check changes made to an item

CREATE TRIGGER BeforeItemUpdate
BEFORE UPDATE ON Items
FOR EACH ROW
BEGIN
    DECLARE active_loan_count INT;

    SET NEW.ItemName = TRIM(NEW.ItemName);
    SET NEW.Category = TRIM(NEW.Category);

    IF NEW.ItemName = '' THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Item name cannot be blank';
    END IF;

    IF NEW.Category = '' THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Category cannot be blank';
    END IF;

    -- don't allow deactivating an item that is checked out
    IF OLD.IsActive = TRUE AND NEW.IsActive = FALSE THEN
        SELECT COUNT(*) INTO active_loan_count
        FROM Loans
        WHERE ItemID = OLD.ItemID
        AND ReturnDate IS NULL;

        IF active_loan_count > 0 THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Cannot deactivate an item that is checked out';
        END IF;
    END IF;
END$$


-- ===============================
-- Before Delete Trigger
-- ===============================

-- items are never hard-deleted once they have history;
-- deactivate them instead (IsActive = FALSE)

CREATE TRIGGER BeforeItemDelete
BEFORE DELETE ON Items
FOR EACH ROW
BEGIN
    IF EXISTS (SELECT 1 FROM Loans WHERE ItemID = OLD.ItemID)
       OR EXISTS (SELECT 1 FROM Reservations WHERE ItemID = OLD.ItemID) THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Item has loan or reservation history; deactivate it instead';
    END IF;
END$$

DELIMITER ;
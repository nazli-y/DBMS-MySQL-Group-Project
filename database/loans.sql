-- Loan and Transaction Management

use campus_lending;


-- ===============================
-- View All Loans
-- ===============================

DROP VIEW IF EXISTS OverdueLoans;
DROP VIEW IF EXISTS ActiveLoans;
DROP VIEW IF EXISTS BorrowingHistory;
DROP VIEW IF EXISTS AllLoans;

CREATE VIEW AllLoans AS
SELECT
    l.LoanID,
    l.UserID,
    CONCAT(u.FirstName, '', u.LastName) AS BorrowerName,
    l.ItemID,
    i.ItemName,
    i.Category,
    l.CheckoutDate,
    l.DueDate,
    l.ReturnDate,
    CASE
        WHEN l.ReturnDate IS NOT NULL THEN 'Returned'
        WHEN l.DueDate < NOW() THEN 'Overdue'
        ELSE 'Active'
    END AS LoanStatus
FROM Loans l
JOIN Users u ON l.UserID = u.UserID
JOIN Items i ON l.ItemID = i.ItemID;


-- ===============================
-- View Active Loans
-- ===============================

CREATE VIEW ActiveLoans AS
SELECT * FROM AllLoans WHERE ReturnDate IS NULL;


-- ===============================
-- View Overdue Loans
-- ===============================

CREATE VIEW OverdueLoans AS
SELECT * FROM AllLoans WHERE ReturnDate IS NULL AND DueDate < NOW();


-- ===============================
-- View Borrowing History
-- ===============================

CREATE VIEW BorrowingHistory AS
SELECT * FROM AllLoans WHERE ReturnDate IS NOT NULL;


-- ===============================
-- Validate New Loans
-- ===============================

-- check an item can be checked out

DROP TRIGGER IF EXISTS BeforeLoanInsert;
DROP TRIGGER IF EXISTS BeforeLoanUpdate;

DROP PROCEDURE IF EXISTS CheckoutItem;
DROP PROCEDURE IF EXISTS ReturnItem;

DELIMITER $$

CREATE TRIGGER BeforeLoanInsert
BEFORE INSERT ON Loans
FOR EACH ROW

BEGIN
    DECLARE item_count INT;
    DECLARE active_loan_count INT;

    -- check that item exists and is active
    SELECT COUNT(*) INTO item_count
    FROM Items 
    WHERE ItemID = NEW.ItemID
    AND IsActive = TRUE;

    IF item_count = 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Item does not exist or is inactive';
    END IF;
    
    -- check that item is not already checked out
    SELECT COUNT(*) INTO active_loan_count
    FROM Loans
    WHERE ItemID = NEW.ItemID
    AND ReturnDate IS NULL;

    IF active_loan_count > 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Item is already checked out';
    END IF;

    -- check that the due date is after checkout
    IF NEW.DueDate <= NEW.CheckoutDate THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Due date must be after checkout date';
    END IF;

END$$


-- ===============================
-- Before Update Trigger
-- ===============================

-- check changes made to a loan

CREATE TRIGGER BeforeLoanUpdate
BEFORE UPDATE ON Loans
FOR EACH ROW
BEGIN

    -- don't allow changes to a loan that was already returned
    IF OLD.ReturnDate IS NOT NULL THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'This loan has already been returned';
    END IF;
    
    -- don't allow the user or item on a loan to be changed
    IF NEW.UserID <> OLD.UserID OR NEW.ItemID <> OLD.ItemID THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'User and item cannot be changed';
    END IF;

    -- check that the return date is not before checkout
    IF NEW.ReturnDate IS NOT NULL
       AND NEW.ReturnDate < NEW.CheckoutDate THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Return date cannot be before checkout date';
    END IF;

END$$


-- ===============================
-- Checkout Item
-- ===============================

-- check out item for a borrower

CREATE PROCEDURE CheckoutItem(
    IN p_UserID INT,
    IN p_ItemID INT,
    IN p_DueDate DATETIME
)

BEGIN
    DECLARE item_count INT;
    DECLARE user_count INT;
    DECLARE active_loan_count INT;
    DECLARE first_reservation INT;
    DECLARE user_reservation INT;

    -- if an error happens, cancel transaction
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    START TRANSACTION;

    -- check that item exists and is active
    SELECT COUNT(*) INTO item_count
    FROM Items
    WHERE ItemID = p_ItemID
    AND IsActive = TRUE;

    IF item_count = 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Item does not exist or is inactive';
    END IF;

    -- check that user exists and is a borrower
    SELECT COUNT(*) INTO user_count
    FROM Users
    WHERE UserID = p_UserID
    AND Role = 'Borrower';

    IF user_count = 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Borrower does not exist';
    END IF;

    -- check that due date is in the future
    IF p_DueDate <= NOW() THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Due date must be in the future';
    END IF;

    -- Check that item isn't already checked out
    SELECT COUNT(*) INTO active_loan_count
    FROM Loans
    WHERE ItemID = p_ItemID
    AND ReturnDate IS NULL;

    IF active_loan_count > 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Item is already checked out';
    END IF;

    -- find first pending reservation for this item
    SELECT MIN(ReservationID) INTO first_reservation
    FROM Reservations
    WHERE ItemID = p_ItemID
    AND Status = 'Pending';

    -- find the user's pending reservation for this item
    SELECT MIN(ReservationID) INTO user_reservation
    FROM Reservations
    WHERE ItemID = p_ItemID
    AND UserID = p_UserID
    AND Status = 'Pending';

    -- don't allow another user to skip the reservation queue
    IF first_reservation IS NOT NULL
       AND (user_reservation IS NULL
       OR user_reservation <> first_reservation) THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Another borrower has the first reservation';
    END IF;

    -- create loan
    INSERT INTO Loans (UserID, ItemID, DueDate)
    VALUES (p_UserID, p_ItemID, p_DueDate);

    -- mark user's reservation as fulfilled
    IF user_reservation IS NOT NULL THEN
        UPDATE Reservations
        SET Status = 'Fulfilled'
        WHERE ReservationID = user_reservation;
    END IF;

    COMMIT;

END$$



-- ===============================
-- Return Item
-- ===============================

-- records return date for a loan

CREATE PROCEDURE ReturnItem(
    IN p_LoanID INT
)

BEGIN
    DECLARE loan_count INT;
    DECLARE returned_count INT;

    -- if an error happens, cancel the transaction
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    START TRANSACTION;

    -- check that loan exists
    SELECT COUNT(*) INTO loan_count
    FROM Loans
    WHERE LoanID = p_LoanID;

    IF loan_count = 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Loan does not exist';
    END IF;

    -- check whether the loan was already returned
    SELECT COUNT(*) INTO returned_count
    FROM Loans
    WHERE LoanID = p_LoanID
    AND ReturnDate IS NOT NULL;

    IF returned_count > 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Item has already been returned';
    END IF;

    -- update the loan with the current return date
    UPDATE Loans
    SET ReturnDate = NOW()
    WHERE LoanID = p_LoanID;

    COMMIT;

END$$

DELIMITER ;



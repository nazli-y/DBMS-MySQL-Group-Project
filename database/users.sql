USE campus_lending;


-- ===============================
-- View All Users
-- ===============================

DROP VIEW IF EXISTS AllBorrowers;
DROP VIEW IF EXISTS AllAdmins;
DROP VIEW IF EXISTS AllUsers;

CREATE VIEW AllUsers AS
SELECT
    UserID,
    FirstName,
    LastName,
    Email,
    Role
FROM Users;


-- ===============================
-- View Borrowers
-- ===============================

CREATE VIEW AllBorrowers AS
SELECT * FROM AllUsers
WHERE Role = 'Borrower';


-- ===============================
-- View Admins
-- ===============================

CREATE VIEW AllAdmins AS
SELECT * FROM AllUsers
WHERE Role = 'Admin';


-- ===============================
-- User Management Operations
-- ===============================

DROP PROCEDURE IF EXISTS CreateUser;
DROP PROCEDURE IF EXISTS UpdateUser;
DROP PROCEDURE IF EXISTS DeleteUser;

DROP TRIGGER IF EXISTS BeforeUserInsert;
DROP TRIGGER IF EXISTS BeforeUserUpdate;

DELIMITER $$


-- ===============================
-- Validate New Users
-- ===============================

CREATE TRIGGER BeforeUserInsert
BEFORE INSERT ON Users
FOR EACH ROW
BEGIN

    -- check that names are not empty
    IF TRIM(NEW.FirstName) = ''
       OR TRIM(NEW.LastName) = '' THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Name cannot be empty';
    END IF;

    -- check that email is valid
    IF NEW.Email NOT LIKE '%_@_%._%' THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Invalid email address';
    END IF;

END$$


-- ===============================
-- Validate User Updates
-- ===============================

CREATE TRIGGER BeforeUserUpdate
BEFORE UPDATE ON Users
FOR EACH ROW
BEGIN

    -- check that names are not empty
    IF TRIM(NEW.FirstName) = ''
       OR TRIM(NEW.LastName) = '' THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Name cannot be empty';
    END IF;

    -- check that email is valid
    IF NEW.Email NOT LIKE '%_@_%._%' THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Invalid email address';
    END IF;

END$$


-- ===============================
-- Create User
-- ===============================

CREATE PROCEDURE CreateUser(
    IN p_FirstName VARCHAR(50),
    IN p_LastName VARCHAR(50),
    IN p_Email VARCHAR(150),
    IN p_PasswordHash VARCHAR(255),
    IN p_Role VARCHAR(20)
)
BEGIN

    -- check that email is not already registered
    IF EXISTS (
        SELECT 1
        FROM Users
        WHERE Email = p_Email
    ) THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Email already exists';
    END IF;

    -- check that role is valid
    IF p_Role IS NULL
       OR p_Role NOT IN ('Borrower', 'Admin') THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Invalid user role';
    END IF;

    -- create user
    INSERT INTO Users (
        FirstName,
        LastName,
        Email,
        PasswordHash,
        Role
    )
    VALUES (
        p_FirstName,
        p_LastName,
        p_Email,
        p_PasswordHash,
        p_Role
    );

END$$


-- ===============================
-- Update User
-- ===============================

CREATE PROCEDURE UpdateUser(
    IN p_UserID INT,
    IN p_FirstName VARCHAR(50),
    IN p_LastName VARCHAR(50),
    IN p_Email VARCHAR(150),
    IN p_Role VARCHAR(20)
)
BEGIN

    -- check that user exists
    IF NOT EXISTS (
        SELECT 1
        FROM Users
        WHERE UserID = p_UserID
    ) THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'User does not exist';
    END IF;

    -- check that email is not used by another user
    IF EXISTS (
        SELECT 1
        FROM Users
        WHERE Email = p_Email
        AND UserID <> p_UserID
    ) THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Email already exists';
    END IF;

    -- check that role is valid
    IF p_Role IS NULL
       OR p_Role NOT IN ('Borrower', 'Admin') THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Invalid user role';
    END IF;

    -- update user information
    UPDATE Users
    SET FirstName = p_FirstName,
        LastName = p_LastName,
        Email = p_Email,
        Role = p_Role
    WHERE UserID = p_UserID;

END$$


-- ===============================
-- Delete User
-- ===============================

CREATE PROCEDURE DeleteUser(
    IN p_UserID INT
)
BEGIN

    -- check that user exists
    IF NOT EXISTS (
        SELECT 1
        FROM Users
        WHERE UserID = p_UserID
    ) THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'User does not exist';
    END IF;

    -- prevent deletion of users with loan records
    IF EXISTS (
        SELECT 1
        FROM Loans
        WHERE UserID = p_UserID
    ) THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'User has existing loan records';
    END IF;

    -- prevent deletion of users with reservation records
    IF EXISTS (
        SELECT 1
        FROM Reservations
        WHERE UserID = p_UserID
    ) THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'User has existing reservations';
    END IF;

    -- delete user
    DELETE FROM Users
    WHERE UserID = p_UserID;

END$$

DELIMITER ;
USE campus_lending;

DELIMITER $$

CREATE TRIGGER reservations_audit_after_insert
AFTER INSERT ON Reservations
FOR EACH ROW
BEGIN
    INSERT INTO AuditLog (UserID, TableName, RecordID, ActionType, NewValue)
    VALUES (@audit_actor_user_id, 'Reservations', NEW.ReservationID, 'INSERT',
            JSON_OBJECT('UserID', NEW.UserID, 'ItemID', NEW.ItemID,
                        'ReservationDate', NEW.ReservationDate, 'Status', NEW.Status));
END$$

CREATE TRIGGER reservations_audit_after_update
AFTER UPDATE ON Reservations
FOR EACH ROW
BEGIN
    IF OLD.UserID <> NEW.UserID OR OLD.ItemID <> NEW.ItemID
       OR OLD.ReservationDate <> NEW.ReservationDate OR OLD.Status <> NEW.Status THEN
        INSERT INTO AuditLog (UserID, TableName, RecordID, ActionType, OldValue, NewValue)
        VALUES (@audit_actor_user_id, 'Reservations', NEW.ReservationID, 'UPDATE',
                JSON_OBJECT('UserID', OLD.UserID, 'ItemID', OLD.ItemID,
                            'ReservationDate', OLD.ReservationDate, 'Status', OLD.Status),
                JSON_OBJECT('UserID', NEW.UserID, 'ItemID', NEW.ItemID,
                            'ReservationDate', NEW.ReservationDate, 'Status', NEW.Status));
    END IF;
END$$

CREATE TRIGGER reservations_audit_after_delete
AFTER DELETE ON Reservations
FOR EACH ROW
BEGIN
    INSERT INTO AuditLog (UserID, TableName, RecordID, ActionType, OldValue)
    VALUES (@audit_actor_user_id, 'Reservations', OLD.ReservationID, 'DELETE',
            JSON_OBJECT('UserID', OLD.UserID, 'ItemID', OLD.ItemID,
                        'ReservationDate', OLD.ReservationDate, 'Status', OLD.Status));
END$$

CREATE TRIGGER loans_audit_checkout_after_insert
AFTER INSERT ON Loans
FOR EACH ROW
BEGIN
    INSERT INTO AuditLog (UserID, TableName, RecordID, ActionType, NewValue)
    VALUES (@audit_actor_user_id, 'Loans', NEW.LoanID, 'INSERT',
            JSON_OBJECT('UserID', NEW.UserID, 'ItemID', NEW.ItemID,
                        'CheckoutDate', NEW.CheckoutDate, 'DueDate', NEW.DueDate,
                        'ReturnDate', NEW.ReturnDate));
END$$

CREATE TRIGGER loans_audit_return_after_update
AFTER UPDATE ON Loans
FOR EACH ROW
BEGIN
    IF NOT (OLD.ReturnDate <=> NEW.ReturnDate) THEN
        INSERT INTO AuditLog (UserID, TableName, RecordID, ActionType, OldValue, NewValue)
        VALUES (@audit_actor_user_id, 'Loans', NEW.LoanID, 'UPDATE',
                JSON_OBJECT('ReturnDate', OLD.ReturnDate),
                JSON_OBJECT('ReturnDate', NEW.ReturnDate));
    END IF;
END$$

CREATE TRIGGER items_audit_after_update
AFTER UPDATE ON Items
FOR EACH ROW
BEGIN
    IF NOT (OLD.ItemName <=> NEW.ItemName)
       OR NOT (OLD.Category <=> NEW.Category)
       OR NOT (OLD.Description <=> NEW.Description)
       OR OLD.ItemCondition <> NEW.ItemCondition OR OLD.IsActive <> NEW.IsActive THEN
        INSERT INTO AuditLog (UserID, TableName, RecordID, ActionType, OldValue, NewValue)
        VALUES (@audit_actor_user_id, 'Items', NEW.ItemID, 'UPDATE',
                JSON_OBJECT('ItemName', OLD.ItemName, 'Category', OLD.Category,
                            'Description', OLD.Description, 'ItemCondition', OLD.ItemCondition,
                            'IsActive', OLD.IsActive),
                JSON_OBJECT('ItemName', NEW.ItemName, 'Category', NEW.Category,
                            'Description', NEW.Description, 'ItemCondition', NEW.ItemCondition,
                            'IsActive', NEW.IsActive));
    END IF;
END$$

DELIMITER ;

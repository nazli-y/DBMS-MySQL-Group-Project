USE campus_lending;

CREATE UNIQUE INDEX uq_reservations_pending_user_item
    ON Reservations (UserID, ItemID, ((CASE WHEN Status = 'Pending' THEN 1 END)));

CREATE INDEX ix_reservations_item_queue
    ON Reservations (ItemID, Status, ReservationDate, ReservationID);

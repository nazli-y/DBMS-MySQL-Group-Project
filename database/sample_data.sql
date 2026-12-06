USE campus_lending;

INSERT INTO Items
    (ItemName, Category, Description, ItemCondition)
VALUES
    ('Dell Laptop', 'Electronics',
     'Laptop with charger', 'Good'),

    ('MacBook Air', 'Electronics',
     'Apple laptop with charger', 'Excellent'),

    ('TI-84 Calculator', 'Calculator',
     'Graphing calculator', 'Good'),

    ('Canon Camera', 'Camera',
     'Digital camera with battery', 'Excellent'),

    ('Database Systems Textbook', 'Textbook',
     'Database management textbook', 'Good'),

    ('Calculus Textbook', 'Textbook',
     'Calculus course textbook', 'Fair'),

    ('HDMI Adapter', 'Accessories',
     'USB-C to HDMI adapter', 'Good'),

    ('Tripod', 'Camera Equipment',
     'Adjustable camera tripod', 'Good'),

    ('iPad', 'Electronics',
     'Apple tablet with charger', 'Excellent'),

    ('TI-84 Calculator', 'Calculator',
     'Graphing calculator', 'Good');

-- ===============================
-- Sample Users
-- ===============================

INSERT INTO Users
    (FirstName, LastName, Email, PasswordHash, Role)
VALUES
    ('Sarah', 'Johnson', 'sarah@example.com',
     'scrypt:32768:8:1$tZXVeThnAFICNwpw$97f44fef4b7e22ec33401b19243c0fa8af1a3fb7494116b7af11f7d1895d1a089916127b2cae6840a0772bb25b084531b4f924d42c65c4f0f48b121ee98a7fa1', 
     'Admin'),

    ('John', 'Smith', 'john@example.com',
     'scrypt:32768:8:1$tZXVeThnAFICNwpw$97f44fef4b7e22ec33401b19243c0fa8af1a3fb7494116b7af11f7d1895d1a089916127b2cae6840a0772bb25b084531b4f924d42c65c4f0f48b121ee98a7fa1', 
     'Borrower'),

    ('Emily', 'Brown', 'emily@example.com',
     'scrypt:32768:8:1$tZXVeThnAFICNwpw$97f44fef4b7e22ec33401b19243c0fa8af1a3fb7494116b7af11f7d1895d1a089916127b2cae6840a0772bb25b084531b4f924d42c65c4f0f48b121ee98a7fa1', 
     'Borrower'),

    ('Michael', 'Davis', 'michael@example.com',
     'scrypt:32768:8:1$tZXVeThnAFICNwpw$97f44fef4b7e22ec33401b19243c0fa8af1a3fb7494116b7af11f7d1895d1a089916127b2cae6840a0772bb25b084531b4f924d42c65c4f0f48b121ee98a7fa1', 
     'Borrower');
    
    

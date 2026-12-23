-- ============================================================================
-- Day 17: SQL Server Schema, Views, and Stored Procedures
-- ============================================================================

-- ----------------------------------------------------------------------------
-- Set 1: Order Service Tables, View, and Stored Procedure
-- ----------------------------------------------------------------------------
IF OBJECT_ID('dbo.Orders', 'U') IS NULL
CREATE TABLE dbo.Orders (
    order_id      INT IDENTITY(1,1) PRIMARY KEY,
    customer_id   INT NOT NULL,
    product_id    INT NOT NULL,
    quantity      INT NOT NULL CHECK (quantity > 0),
    total_amount  DECIMAL(12, 2) NOT NULL,
    status        NVARCHAR(30) NOT NULL DEFAULT 'PENDING',
    created_at    DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);

IF OBJECT_ID('dbo.Inventory', 'U') IS NULL
CREATE TABLE dbo.Inventory (
    product_id    INT PRIMARY KEY,
    product_name  NVARCHAR(100) NOT NULL,
    unit_price    DECIMAL(10, 2) NOT NULL,
    stock_qty     INT NOT NULL CHECK (stock_qty >= 0)
);
GO

CREATE OR ALTER VIEW dbo.vw_order_summary AS
SELECT
    o.order_id,
    o.customer_id,
    i.product_name,
    o.quantity,
    o.total_amount,
    o.status,
    o.created_at
FROM dbo.Orders o
INNER JOIN dbo.Inventory i ON o.product_id = i.product_id;
GO

CREATE OR ALTER PROCEDURE dbo.usp_PlaceOrder
    @customer_id INT,
    @product_id  INT,
    @quantity    INT,
    @order_id    INT OUTPUT
AS
BEGIN
    SET NOCOUNT ON;
    BEGIN TRY
        BEGIN TRANSACTION;

        DECLARE @stock INT, @price DECIMAL(10, 2);
        SELECT @stock = stock_qty, @price = unit_price
        FROM dbo.Inventory WITH (UPDLOCK, ROWLOCK)
        WHERE product_id = @product_id;

        IF @stock IS NULL
            THROW 50001, 'Product not found.', 1;

        IF @stock < @quantity
            THROW 50002, 'Insufficient stock for product.', 1;

        UPDATE dbo.Inventory
        SET stock_qty = stock_qty - @quantity
        WHERE product_id = @product_id;

        INSERT INTO dbo.Orders (customer_id, product_id, quantity, total_amount, status)
        VALUES (@customer_id, @product_id, @quantity, @price * @quantity, 'CONFIRMED');

        SET @order_id = SCOPE_IDENTITY();
        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0
            ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO

-- ----------------------------------------------------------------------------
-- Set 2: Bank Transfer Accounts Table and Stored Procedure
-- ----------------------------------------------------------------------------
IF OBJECT_ID('dbo.BankAccounts', 'U') IS NULL
CREATE TABLE dbo.BankAccounts (
    account_id    INT PRIMARY KEY,
    holder_name   NVARCHAR(100) NOT NULL,
    balance       DECIMAL(14, 2) NOT NULL CHECK (balance >= 0)
);

IF OBJECT_ID('dbo.TransferLedger', 'U') IS NULL
CREATE TABLE dbo.TransferLedger (
    transfer_id   INT IDENTITY(1,1) PRIMARY KEY,
    from_account  INT NOT NULL,
    to_account    INT NOT NULL,
    amount        DECIMAL(14, 2) NOT NULL,
    status        NVARCHAR(30) NOT NULL,
    created_at    DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

CREATE OR ALTER PROCEDURE dbo.usp_TransferFunds
    @from_account INT,
    @to_account   INT,
    @amount       DECIMAL(14, 2),
    @status_msg   NVARCHAR(100) OUTPUT
AS
BEGIN
    SET NOCOUNT ON;
    BEGIN TRY
        IF @amount <= 0
        BEGIN
            SET @status_msg = 'FAILED: Transfer amount must be positive';
            RETURN;
        END

        BEGIN TRANSACTION;

        DECLARE @src_balance DECIMAL(14, 2);
        SELECT @src_balance = balance
        FROM dbo.BankAccounts WITH (UPDLOCK, ROWLOCK)
        WHERE account_id = @from_account;

        IF @src_balance IS NULL
        BEGIN
            ROLLBACK TRANSACTION;
            SET @status_msg = 'FAILED: Source account not found';
            RETURN;
        END

        IF @src_balance < @amount
        BEGIN
            ROLLBACK TRANSACTION;
            SET @status_msg = 'FAILED: Insufficient funds';
            RETURN;
        END

        UPDATE dbo.BankAccounts
        SET balance = balance - @amount
        WHERE account_id = @from_account;

        UPDATE dbo.BankAccounts
        SET balance = balance + @amount
        WHERE account_id = @to_account;

        IF @@ROWCOUNT = 0
        BEGIN
            ROLLBACK TRANSACTION;
            SET @status_msg = 'FAILED: Destination account not found';
            RETURN;
        END

        INSERT INTO dbo.TransferLedger (from_account, to_account, amount, status)
        VALUES (@from_account, @to_account, @amount, 'COMPLETED');

        COMMIT TRANSACTION;
        SET @status_msg = 'SUCCESS';
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0
            ROLLBACK TRANSACTION;
        SET @status_msg = CONCAT('FAILED: ', ERROR_MESSAGE());
    END CATCH
END;
GO

-- ----------------------------------------------------------------------------
-- Set 3: Learner Progress View
-- ----------------------------------------------------------------------------
IF OBJECT_ID('dbo.Learners', 'U') IS NULL
CREATE TABLE dbo.Learners (
    learner_id    INT PRIMARY KEY,
    full_name     NVARCHAR(100) NOT NULL,
    email         NVARCHAR(150) NOT NULL UNIQUE
);

IF OBJECT_ID('dbo.Enrolments', 'U') IS NULL
CREATE TABLE dbo.Enrolments (
    enrolment_id  INT IDENTITY(1,1) PRIMARY KEY,
    learner_id    INT NOT NULL REFERENCES dbo.Learners(learner_id),
    course_code   NVARCHAR(30) NOT NULL,
    progress_pct  DECIMAL(5, 2) NOT NULL CHECK (progress_pct BETWEEN 0 AND 100),
    status        NVARCHAR(20) NOT NULL
);
GO

CREATE OR ALTER VIEW dbo.vw_learner_progress AS
SELECT
    l.learner_id,
    l.full_name,
    e.course_code,
    e.progress_pct,
    e.status
FROM dbo.Learners l
INNER JOIN dbo.Enrolments e ON l.learner_id = e.learner_id;
GO

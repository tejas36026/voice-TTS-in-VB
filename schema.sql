CREATE TABLE dbo.TtsLog (
    Id         INT IDENTITY(1,1) PRIMARY KEY,
    CreatedAt  DATETIME      NOT NULL DEFAULT GETDATE(),
    Client     VARCHAR(45)   NULL,
    Chars      INT           NOT NULL,
    DurationMs INT           NOT NULL,
    Error      NVARCHAR(500) NULL
);

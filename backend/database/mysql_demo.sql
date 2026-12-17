INSERT INTO leads (name, company, email, status, value, created_at)
SELECT sample.name, sample.company, sample.email, sample.status, sample.value, UTC_TIMESTAMP()
FROM (SELECT 'Demo - Maya Patel' AS name, 'Demo - Northstar Retail' AS company, 'maya@example.com' AS email, 'New' AS status, 18000 AS value UNION ALL SELECT 'Demo - Alex Morgan','Demo - Cedar Labs','alex@example.com','Contacted',32000 UNION ALL SELECT 'Demo - Priya Shah','Demo - Brightwave','priya@example.com','Qualified',45000 UNION ALL SELECT 'Demo - Jordan Lee','Demo - Horizon Co','jordan@example.com','Qualified',27000 UNION ALL SELECT 'Demo - Sam Rivera','Demo - Atlas Works','sam@example.com','Won',38000 UNION ALL SELECT 'Demo - Aisha Khan','Demo - Willow Group','aisha@example.com','Won',24000 UNION ALL SELECT 'Demo - Chris Chen','Demo - Bluebird Studio','chris@example.com','Lost',12000 UNION ALL SELECT 'Demo - Elena Ross','Demo - Summit Goods','elena@example.com','New',15000) AS sample
WHERE NOT EXISTS (SELECT 1 FROM leads WHERE email=sample.email);
INSERT INTO transactions (kind, description, amount, transaction_date)
SELECT sample.kind, sample.description, sample.amount, sample.transaction_date
FROM (SELECT 'Sale' AS kind, 'Demo - Atlas Works project' AS description, 38000 AS amount, DATE_FORMAT(UTC_DATE() - INTERVAL 65 DAY,'%Y-%m-%d') AS transaction_date UNION ALL SELECT 'Sale','Demo - Willow Group project',24000,DATE_FORMAT(UTC_DATE() - INTERVAL 30 DAY,'%Y-%m-%d') UNION ALL SELECT 'Expense','Demo - Marketing campaign',6500,DATE_FORMAT(UTC_DATE() - INTERVAL 25 DAY,'%Y-%m-%d') UNION ALL SELECT 'Expense','Demo - Sales tools',1800,DATE_FORMAT(UTC_DATE() - INTERVAL 10 DAY,'%Y-%m-%d')) AS sample
WHERE NOT EXISTS (SELECT 1 FROM transactions WHERE description=sample.description);
INSERT INTO knowledge_documents (title, content, created_at, updated_at)
SELECT 'Demo - About this sample workspace', 'These companies and amounts are fictional examples.', UTC_TIMESTAMP(), UTC_TIMESTAMP()
WHERE NOT EXISTS (SELECT 1 FROM knowledge_documents WHERE title='Demo - About this sample workspace');

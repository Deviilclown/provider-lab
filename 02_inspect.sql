-- Ограничения целостности основных таблиц
SELECT
    c.conrelid::regclass AS table_name,
    c.conname,
    c.contype
FROM pg_constraint AS c
WHERE c.conrelid IN (
    'isp.customer'::regclass,
    'isp.plan'::regclass,
    'isp.agreement'::regclass,
    'isp.ledger'::regclass
)
ORDER BY table_name, c.conname;

-- Итоговое представление по договорам и платежам
SELECT *
FROM isp.report
ORDER BY code;

-- Наличие представления, процедуры и триггера в схеме isp
SELECT
    table_name AS object_name,
    'VIEW' AS object_type
FROM information_schema.views
WHERE table_schema = 'isp'
UNION ALL
SELECT
    routine_name,
    routine_type
FROM information_schema.routines
WHERE routine_schema = 'isp'
UNION ALL
SELECT
    trigger_name,
    'TRIGGER'
FROM information_schema.triggers
WHERE trigger_schema = 'isp'
ORDER BY object_type, object_name;

-- Последние события аудита
SELECT id, table_name, row_id, action, detail, changed_at
FROM isp.audit
ORDER BY changed_at DESC, id DESC
LIMIT 20;

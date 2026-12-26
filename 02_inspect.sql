SELECT conname, contype
FROM pg_constraint
WHERE conrelid IN (
    'isp.customer'::regclass,
    'isp.plan'::regclass,
    'isp.agreement'::regclass,
    'isp.ledger'::regclass
);

SELECT * FROM isp.report ORDER BY code;

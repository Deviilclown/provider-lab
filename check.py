import smtplib
import subprocess


def run_psql(sql):
    result = subprocess.run(
        [
            "docker", "compose", "exec", "-T", "db",
            "psql", "-U", "postgres", "-d", "provider_lab", "-c", sql
        ],
        capture_output=True,
        text=True,
    )

    if result.stdout:
        print(result.stdout)

    if result.stderr:
        print("STDERR:", result.stderr)

    return result.returncode


print("=== Проверка отчёта ===")
run_psql("SELECT * FROM isp.report ORDER BY code;")

print("\n=== Проверка отказа внешнего ключа ===")
fk_result = run_psql(
    "INSERT INTO isp.ledger(agreement_id, amount, reference) "
    "VALUES (999, 100, 'FAIL-001');"
)

if fk_result != 0:
    print("Ожидаемо: вставка отклонена ограничением внешнего ключа.")
else:
    print("ВНИМАНИЕ: тестовая вставка неожиданно прошла.")

print("\n=== Проверка почты ===")
try:
    with smtplib.SMTP("127.0.0.1", 1025) as smtp:
        smtp.sendmail(
            "test@local",
            ["admin@local"],
            "Subject: Test\n\nHello from provider-lab",
        )
    print("Письмо отправлено в Mailpit (проверь http://127.0.0.1:8025).")
except Exception as error:
    print("Ошибка почты:", error)

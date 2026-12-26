import smtplib
import subprocess
import sys
import time


def run_command(command, *, expect_success=True, timeout=30):
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    output = (result.stdout or "") + (result.stderr or "")

    if expect_success and result.returncode != 0:
        raise RuntimeError(output.strip() or "Command failed")

    if not expect_success and result.returncode == 0:
        raise RuntimeError("The command unexpectedly succeeded")

    return output


def run_psql(sql, *, expect_success=True):
    return run_command(
        [
            "docker", "compose", "exec", "-T", "db",
            "psql", "-X", "-v", "ON_ERROR_STOP=1",
            "-U", "postgres", "-d", "provider_lab",
            "-c", sql,
        ],
        expect_success=expect_success,
    )


def wait_for_database():
    print("Ожидание готовности PostgreSQL...")
    for attempt in range(30):
        result = subprocess.run(
            [
                "docker", "compose", "exec", "-T", "db",
                "pg_isready", "-U", "postgres", "-d", "provider_lab",
            ],
            capture_output=True,
            text=True,
        )
        if result.returncode == 0:
            print("OK: PostgreSQL готов.")
            return
        time.sleep(2)

    raise RuntimeError("PostgreSQL не стал доступен за 60 секунд.")


def check_report():
    print("\\n=== Проверка представления isp.report ===")
    output = run_psql(
        "SELECT code, plan_name, monthly_fee, paid "
        "FROM isp.report ORDER BY code;"
    )
    for expected in ("D-001", "D-002", "D-003"):
        if expected not in output:
            raise RuntimeError("В отчёте отсутствует договор " + expected)
    print("OK: отчёт содержит все три тестовых договора.")


def check_constraints():
    print("\\n=== Проверка ограничений базы данных ===")

    run_psql(
        "INSERT INTO isp.ledger(agreement_id, amount, reference) "
        "VALUES (999999, 100, 'CHECK-FK-FAIL');",
        expect_success=False,
    )
    print("OK: внешний ключ отклонил несуществующий договор.")

    run_psql(
        "INSERT INTO isp.ledger(agreement_id, amount, reference) "
        "VALUES (1, 0, 'CHECK-AMOUNT-FAIL');",
        expect_success=False,
    )
    print("OK: CHECK отклонил нулевую сумму.")

    run_psql(
        "INSERT INTO isp.ledger(agreement_id, amount, reference) "
        "VALUES (1, 100, 'PAY-001');",
        expect_success=False,
    )
    print("OK: UNIQUE отклонил повторный номер платежа.")


def check_payment_procedure():
    print("\\n=== Проверка процедуры isp.post_payment ===")

    run_psql(
        "BEGIN; "
        "CALL isp.post_payment('D-001', 125, 'CHECK-PROC-OK'); "
        "DO $$ BEGIN "
        "IF NOT EXISTS (SELECT 1 FROM isp.ledger "
        "WHERE reference = 'CHECK-PROC-OK' AND amount = 125) "
        "THEN RAISE EXCEPTION 'Payment procedure did not insert payment'; "
        "END IF; END $$; "
        "ROLLBACK;"
    )
    print("OK: процедура принимает платёж по активному договору.")

    suspended_error = run_psql(
        "CALL isp.post_payment('D-003', 100, 'CHECK-PROC-SUSPENDED');",
        expect_success=False,
    )
    if "not active" not in suspended_error:
        raise RuntimeError("Процедура отказала по неожиданной причине.")
    print("OK: процедура отклоняет приостановленный договор.")

    missing_error = run_psql(
        "CALL isp.post_payment('NO-SUCH-CODE', 100, 'CHECK-PROC-MISSING');",
        expect_success=False,
    )
    if "Agreement not found" not in missing_error:
        raise RuntimeError("Не найденный договор обработан неожиданным образом.")
    print("OK: процедура отклоняет неизвестный договор.")


def check_audit_trigger():
    print("\\n=== Проверка триггера аудита ===")
    run_psql(
        "BEGIN; "
        "INSERT INTO isp.ledger(agreement_id, amount, reference) "
        "VALUES (1, 111, 'CHECK-AUDIT-ROW'); "
        "UPDATE isp.ledger SET amount = 222 "
        "WHERE reference = 'CHECK-AUDIT-ROW'; "
        "DELETE FROM isp.ledger WHERE reference = 'CHECK-AUDIT-ROW'; "
        "DO $$ DECLARE event_count integer; BEGIN "
        "SELECT count(*) INTO event_count FROM isp.audit "
        "WHERE table_name = 'ledger' "
        "AND detail->>'reference' = 'CHECK-AUDIT-ROW' "
        "AND action IN ('INSERT', 'UPDATE', 'DELETE'); "
        "IF event_count <> 3 THEN "
        "RAISE EXCEPTION 'Expected 3 audit events, got %', event_count; "
        "END IF; END $$; "
        "ROLLBACK;"
    )
    print("OK: INSERT, UPDATE и DELETE записываются в isp.audit.")


def check_mailpit():
    print("\\n=== Проверка отправки тестового письма ===")
    try:
        with smtplib.SMTP("127.0.0.1", 1025, timeout=10) as smtp:
            smtp.sendmail(
                "test@local",
                ["admin@local"],
                "Subject: provider-lab test\\r\\n"
                "From: test@local\\r\\n"
                "To: admin@local\\r\\n"
                "\\r\\n"
                "Hello from provider-lab",
            )
    except (OSError, smtplib.SMTPException) as error:
        raise RuntimeError("Не удалось отправить письмо в Mailpit: " + str(error))

    print("OK: тестовое письмо отправлено. Просмотр: http://127.0.0.1:8025")


def main():
    checks = [
        ("PostgreSQL", wait_for_database),
        ("Отчёт", check_report),
        ("Ограничения", check_constraints),
        ("Процедура оплаты", check_payment_procedure),
        ("Аудит", check_audit_trigger),
        ("Mailpit", check_mailpit),
    ]

    print("Проверка лабораторного стенда provider-lab")
    failures = []

    for name, check in checks:
        try:
            check()
        except Exception as error:
            failures.append((name, str(error)))
            print("ОШИБКА [" + name + "]: " + str(error))

    print("\\n=== Итог проверки ===")
    if failures:
        for name, error in failures:
            print("- " + name + ": " + error)
        print("Проверка завершилась с ошибками.")
        return 1

    print("УСПЕХ: все проверки пройдены.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\\nПроверка прервана пользователем.")
        sys.exit(130)

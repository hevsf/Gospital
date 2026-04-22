# test_db.py
import sys
import os

# Добавляем путь к проекту
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from database.DBcm import DBContextManager

    # Тестовая конфигурация БД
    db_config = {
        'host': 'localhost',
        'port': 3306,
        'database': 'hospital',  # замените на имя вашей БД
        'user': 'root',  # замените на вашего пользователя
        'password': '',  # замените на ваш пароль
        'charset': 'utf8mb4',
        'use_unicode': True,
        'autocommit': True
    }

    print("=== ТЕСТ ПОДКЛЮЧЕНИЯ К БД ===")

    # Тест 1: Простое подключение
    print("\n1. Тест подключения к БД...")
    try:
        with DBContextManager(db_config) as cursor:
            if cursor:
                print("   ✓ Подключение успешно")

                # Тест 2: Проверка таблицы analyses
                cursor.execute("SHOW TABLES LIKE 'analyses'")
                result = cursor.fetchone()
                if result:
                    print("   ✓ Таблица 'analyses' существует")

                    # Тест 3: Количество записей
                    cursor.execute("SELECT COUNT(*) as cnt FROM analyses")
                    count = cursor.fetchone()[0]
                    print(f"   ✓ В таблице 'analyses': {count} записей")

                    # Тест 4: Активные анализы
                    cursor.execute("SELECT COUNT(*) as cnt FROM analyses WHERE is_active = 1")
                    active = cursor.fetchone()[0]
                    print(f"   ✓ Активных анализов: {active}")

                    # Тест 5: Показать первые 5 анализов
                    cursor.execute(
                        "SELECT id_analysis, analysis_name, analysis_code, category FROM analyses WHERE is_active = 1 LIMIT 5")
                    columns = [desc[0] for desc in cursor.description]
                    analyses = cursor.fetchall()

                    print("   ✓ Примеры анализов:")
                    for i, row in enumerate(analyses):
                        analysis = dict(zip(columns, row))
                        print(
                            f"     {i + 1}. {analysis['analysis_name']} ({analysis['analysis_code']}) - Категория: '{analysis['category']}'")

                    # Тест 6: Проверка таблицы patient
                    cursor.execute("SHOW TABLES LIKE 'patient'")
                    if cursor.fetchone():
                        cursor.execute("SELECT COUNT(*) as cnt FROM patient")
                        patient_count = cursor.fetchone()[0]
                        print(f"   ✓ В таблице 'patient': {patient_count} записей")

                        # Показать первых 3 пациентов
                        cursor.execute("SELECT pasportnie_dannie_pac, adres_pac FROM patient LIMIT 3")
                        patients = cursor.fetchall()
                        print("   ✓ Примеры пациентов:")
                        for i, (passport, address) in enumerate(patients):
                            print(f"     {i + 1}. Паспорт: {passport}, Адрес: {address}")
                    else:
                        print("   ✗ Таблица 'patient' не найдена")
                else:
                    print("   ✗ Таблица 'analyses' не найдена")
            else:
                print("   ✗ Не удалось получить курсор")
    except Exception as e:
        print(f"   ✗ Ошибка: {e}")
        import traceback

        traceback.print_exc()

except ImportError as e:
    print(f"Ошибка импорта: {e}")
    print("Убедитесь, что вы запускаете скрипт из корня проекта")
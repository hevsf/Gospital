-- =============================================
-- ВСЕ ХРАНИМЫЕ ПРОЦЕДУРЫ ДЛЯ СИСТЕМЫ НАЗНАЧЕНИЙ АНАЛИЗОВ
-- =============================================

-- Удаляем старые процедуры если существуют
DROP PROCEDURE IF EXISTS `get_all_analyses`;
DROP PROCEDURE IF EXISTS `get_doctor_patients`;
DROP PROCEDURE IF EXISTS `get_patients_for_head_doctor`;
DROP PROCEDURE IF EXISTS `get_all_patients_for_admin`;
DROP PROCEDURE IF EXISTS `get_patient_info_by_passport`;
DROP PROCEDURE IF EXISTS `get_doctor_info_by_id`;
DROP PROCEDURE IF EXISTS `get_doctor_id_by_login`;
DROP PROCEDURE IF EXISTS `check_doctor_patient`;
DROP PROCEDURE IF EXISTS `create_appointment_proc`;
DROP PROCEDURE IF EXISTS `add_appointment_item_proc`;
DROP PROCEDURE IF EXISTS `get_doctor_appointments_by_period`;
DROP PROCEDURE IF EXISTS `get_appointment_details_by_id`;
DROP PROCEDURE IF EXISTS `get_appointment_items_by_id`;
DROP PROCEDURE IF EXISTS `update_appointment_status_proc`;
DROP PROCEDURE IF EXISTS `get_doctor_statistics_by_period`;
DROP PROCEDURE IF EXISTS `get_recent_appointments_by_doctor`;
DROP PROCEDURE IF EXISTS `get_analysis_by_id`;
DROP PROCEDURE IF EXISTS `cancel_appointment_admin`;
DROP PROCEDURE IF EXISTS `cancel_appointment_head_doctor`;
DROP PROCEDURE IF EXISTS `cancel_appointment_doctor`;
DROP PROCEDURE IF EXISTS `cancel_appointment_proc`;
DROP PROCEDURE IF EXISTS `get_all_appointments_for_admin`;
DROP PROCEDURE IF EXISTS `get_admin_statistics`;
DROP PROCEDURE IF EXISTS `get_recent_appointments_for_admin`;
DROP PROCEDURE IF EXISTS `check_patient_exists`;
DROP PROCEDURE IF EXISTS `check_head_doctor_patient`;
DROP PROCEDURE IF EXISTS `check_appointment_access`;
DROP PROCEDURE IF EXISTS `create_appointment_with_items`;

DELIMITER $$

-- 1. Получение всех активных анализов
CREATE PROCEDURE `get_all_analyses`()
BEGIN
    SELECT 
        id_analysis, 
        analysis_name, 
        analysis_code, 
        category,
        is_active
    FROM analyses 
    WHERE is_active = 1
    ORDER BY category, analysis_name;
END$$

-- 2. Получение пациентов врача
CREATE PROCEDURE `get_doctor_patients`(IN p_doctor_id INT UNSIGNED)
BEGIN
    SELECT 
        p.pasportnie_dannie_pac as passport,
        p.adres_pac as address,
        YEAR(CURRENT_DATE) - YEAR(p.data_rojdenia) as age,
        p.data_rojdenia as birth_date,
        COALESCE(ib.main_diagnoz, 'Не указан') as diagnosis,
        o.name_otd as department_name,
        pa.nomer_palati as room_number
    FROM patient p
    LEFT JOIN istoria_bolezni ib ON p.pasportnie_dannie_pac = ib.pasportnie_dannie_pacienta
    LEFT JOIN otdelenie o ON p.id_otdelenia = o.id_otdelenie
    LEFT JOIN palata pa ON p.id_palati = pa.id_palati
    WHERE p.id_doctor = p_doctor_id
    ORDER BY p.adres_pac;
END$$

-- 3. Получение пациентов для главного врача
CREATE PROCEDURE `get_patients_for_head_doctor`(IN p_doctor_id INT UNSIGNED)
BEGIN
    SELECT 
        p.pasportnie_dannie_pac as passport,
        p.adres_pac as address,
        YEAR(CURRENT_DATE) - YEAR(p.data_rojdenia) as age,
        p.data_rojdenia as birth_date,
        COALESCE(ib.main_diagnoz, 'Не указан') as diagnosis,
        o.name_otd as department_name,
        pa.nomer_palati as room_number,
        d.FIO as doctor_name,
        d.id_doctor as doctor_id
    FROM patient p
    LEFT JOIN istoria_bolezni ib ON p.pasportnie_dannie_pac = ib.pasportnie_dannie_pacienta
    LEFT JOIN otdelenie o ON p.id_otdelenia = o.id_otdelenie
    LEFT JOIN palata pa ON p.id_palati = pa.id_palati
    LEFT JOIN doctor d ON p.id_doctor = d.id_doctor
    INNER JOIN glav_doctor gd ON p.id_otdelenia = gd.id_otdelenie
    WHERE gd.id_doctor = p_doctor_id 
        AND gd.is_head = 1
    ORDER BY o.name_otd, p.adres_pac;
END$$

-- 4. Получение всех пациентов для администратора
CREATE PROCEDURE `get_all_patients_for_admin`()
BEGIN
    SELECT 
        p.pasportnie_dannie_pac as passport,
        p.adres_pac as address,
        YEAR(CURRENT_DATE) - YEAR(p.data_rojdenia) as age,
        p.data_rojdenia as birth_date,
        COALESCE(ib.main_diagnoz, 'Не указан') as diagnosis,
        o.name_otd as department_name,
        pa.nomer_palati as room_number,
        d.FIO as doctor_name,
        d.id_doctor as doctor_id
    FROM patient p
    LEFT JOIN istoria_bolezni ib ON p.pasportnie_dannie_pac = ib.pasportnie_dannie_pacienta
    LEFT JOIN otdelenie o ON p.id_otdelenia = o.id_otdelenie
    LEFT JOIN palata pa ON p.id_palati = pa.id_palati
    LEFT JOIN doctor d ON p.id_doctor = d.id_doctor
    ORDER BY o.name_otd, p.adres_pac;
END$$

-- 5. Получение информации о пациенте по паспорту
CREATE PROCEDURE `get_patient_info_by_passport`(IN p_passport INT UNSIGNED)
BEGIN
    SELECT 
        p.pasportnie_dannie_pac as passport,
        p.adres_pac as address,
        p.data_rojdenia as birth_date,
        YEAR(CURRENT_DATE) - YEAR(p.data_rojdenia) as age,
        o.name_otd as department_name,
        COALESCE(ib.main_diagnoz, 'Не указан') as diagnosis,
        ib.data_postuplenia as admission_date,
        d.FIO as doctor_name
    FROM patient p
    LEFT JOIN otdelenie o ON p.id_otdelenia = o.id_otdelenie
    LEFT JOIN istoria_bolezni ib ON p.pasportnie_dannie_pac = ib.pasportnie_dannie_pacienta
    LEFT JOIN doctor d ON p.id_doctor = d.id_doctor
    WHERE p.pasportnie_dannie_pac = p_passport;
END$$

-- 6. Получение информации о враче по ID
CREATE PROCEDURE `get_doctor_info_by_id`(IN p_doctor_id INT UNSIGNED)
BEGIN
    SELECT 
        id_doctor, 
        FIO as name, 
        specializacia as specialization,
        adres as address,
        god_rojdenia as birth_year
    FROM doctor 
    WHERE id_doctor = p_doctor_id;
END$$

-- 7. Получение ID врача по логину
CREATE PROCEDURE `get_doctor_id_by_login`(IN p_login VARCHAR(50))
BEGIN
    SELECT doctor_id 
    FROM internal_users 
    WHERE login = p_login;
END$$

-- 8. Проверка, что пациент принадлежит врачу
CREATE PROCEDURE `check_doctor_patient`(IN p_doctor_id INT UNSIGNED, IN p_passport INT UNSIGNED)
BEGIN
    SELECT COUNT(*) as patient_count
    FROM patient 
    WHERE pasportnie_dannie_pac = p_passport 
        AND id_doctor = p_doctor_id;
END$$

-- 9. Проверка существования пациента
CREATE PROCEDURE `check_patient_exists`(IN p_passport INT UNSIGNED)
BEGIN
    SELECT COUNT(*) > 0 as exists_flag
    FROM patient 
    WHERE pasportnie_dannie_pac = p_passport;
END$$

-- 10. Проверка пациента для главного врача
CREATE PROCEDURE `check_head_doctor_patient`(
    IN p_doctor_id INT UNSIGNED,
    IN p_passport INT UNSIGNED
)
BEGIN
    SELECT COUNT(*) as patient_count
    FROM patient p
    INNER JOIN glav_doctor gd ON p.id_otdelenia = gd.id_otdelenie
    WHERE p.pasportnie_dannie_pac = p_passport 
        AND gd.id_doctor = p_doctor_id 
        AND gd.is_head = 1;
END$$

-- 11. Проверка доступа к назначению
CREATE PROCEDURE `check_appointment_access`(
    IN p_appointment_id INT UNSIGNED,
    IN p_doctor_id INT UNSIGNED
)
BEGIN
    SELECT 1 as has_access
    FROM appointments 
    WHERE id_appointment = p_appointment_id 
        AND doctor_id = p_doctor_id;
END$$

-- 12. Создание назначения (исправленная версия)
CREATE PROCEDURE `create_appointment_proc`(
    IN p_patient_passport INT UNSIGNED,
    IN p_doctor_id INT UNSIGNED,
    IN p_notes TEXT,
    IN p_urgency ENUM('обычная','срочная','очень_срочная')
)
BEGIN
    DECLARE v_appointment_id INT UNSIGNED;
    DECLARE v_doctor_id INT UNSIGNED;
    
    -- Если doctor_id = 0, устанавливаем NULL (для администратора)
    IF p_doctor_id = 0 THEN
        SET v_doctor_id = NULL;
    ELSE
        SET v_doctor_id = p_doctor_id;
    END IF;
    
    START TRANSACTION;
    
    INSERT INTO appointments 
        (patient_passport, doctor_id, notes, urgency, status, appointment_date)
    VALUES 
        (p_patient_passport, v_doctor_id, p_notes, p_urgency, 'назначено', NOW());
    
    SET v_appointment_id = LAST_INSERT_ID();
    
    COMMIT;
    
    SELECT v_appointment_id as appointment_id;
END$$

-- 13. Добавление элемента в назначение
CREATE PROCEDURE `add_appointment_item_proc`(
    IN p_appointment_id INT UNSIGNED,
    IN p_analysis_id INT UNSIGNED,
    IN p_quantity INT
)
BEGIN
    INSERT INTO appointment_items 
        (appointment_id, analysis_id, quantity)
    VALUES 
        (p_appointment_id, p_analysis_id, p_quantity);
    
    SELECT LAST_INSERT_ID() as item_id;
END$$

-- 14. Получение назначений врача за период
CREATE PROCEDURE `get_doctor_appointments_by_period`(
    IN p_doctor_id INT UNSIGNED,
    IN p_start_date DATE,
    IN p_end_date DATE,
    IN p_status VARCHAR(20)
)
BEGIN
    IF p_status IS NULL OR p_status = '' OR p_status = 'все' THEN
        SELECT 
            a.id_appointment,
            a.appointment_date,
            a.status,
            a.urgency,
            a.notes,
            p.pasportnie_dannie_pac as patient_passport,
            p.adres_pac as patient_address,
            YEAR(CURRENT_DATE) - YEAR(p.data_rojdenia) as patient_age,
            d.FIO as doctor_name
        FROM appointments a
        JOIN patient p ON a.patient_passport = p.pasportnie_dannie_pac
        JOIN doctor d ON a.doctor_id = d.id_doctor
        WHERE a.doctor_id = p_doctor_id
            AND DATE(a.appointment_date) BETWEEN p_start_date AND p_end_date
        ORDER BY a.appointment_date DESC;
    ELSE
        SELECT 
            a.id_appointment,
            a.appointment_date,
            a.status,
            a.urgency,
            a.notes,
            p.pasportnie_dannie_pac as patient_passport,
            p.adres_pac as patient_address,
            YEAR(CURRENT_DATE) - YEAR(p.data_rojdenia) as patient_age,
            d.FIO as doctor_name
        FROM appointments a
        JOIN patient p ON a.patient_passport = p.pasportnie_dannie_pac
        JOIN doctor d ON a.doctor_id = d.id_doctor
        WHERE a.doctor_id = p_doctor_id
            AND a.status = p_status
            AND DATE(a.appointment_date) BETWEEN p_start_date AND p_end_date
        ORDER BY a.appointment_date DESC;
    END IF;
END$$

-- 15. Получение деталей назначения по ID
CREATE PROCEDURE `get_appointment_details_by_id`(IN p_appointment_id INT UNSIGNED)
BEGIN
    SELECT 
        a.*,
        p.pasportnie_dannie_pac as patient_passport,
        p.adres_pac as patient_address,
        p.data_rojdenia as patient_birth_date,
        YEAR(CURRENT_DATE) - YEAR(p.data_rojdenia) as patient_age,
        d.FIO as doctor_name,
        o.name_otd as department_name
    FROM appointments a
    JOIN patient p ON a.patient_passport = p.pasportnie_dannie_pac
    JOIN doctor d ON a.doctor_id = d.id_doctor
    JOIN otdelenie o ON p.id_otdelenia = o.id_otdelenie
    WHERE a.id_appointment = p_appointment_id;
END$$

-- 16. Получение элементов назначения по ID
CREATE PROCEDURE `get_appointment_items_by_id`(IN p_appointment_id INT UNSIGNED)
BEGIN
    SELECT 
        ai.*,
        an.analysis_name,
        an.analysis_code,
        an.category
    FROM appointment_items ai
    JOIN analyses an ON ai.analysis_id = an.id_analysis
    WHERE ai.appointment_id = p_appointment_id
    ORDER BY an.analysis_name;
END$$

-- 17. Обновление статуса назначения
CREATE PROCEDURE `update_appointment_status_proc`(
    IN p_appointment_id INT UNSIGNED,
    IN p_doctor_id INT UNSIGNED,
    IN p_status VARCHAR(20)
)
BEGIN
    UPDATE appointments 
    SET status = p_status 
    WHERE id_appointment = p_appointment_id 
        AND doctor_id = p_doctor_id;
    
    SELECT ROW_COUNT() as rows_affected;
END$$

-- 18. Получение статистики врача за период
CREATE PROCEDURE `get_doctor_statistics_by_period`(
    IN p_doctor_id INT UNSIGNED,
    IN p_start_date DATE,
    IN p_end_date DATE
)
BEGIN
    SELECT 
        COUNT(*) as total_appointments,
        SUM(CASE WHEN status = 'назначено' THEN 1 ELSE 0 END) as scheduled,
        SUM(CASE WHEN status = 'выполнено' THEN 1 ELSE 0 END) as completed,
        SUM(CASE WHEN status = 'черновик' THEN 1 ELSE 0 END) as draft,
        SUM(CASE WHEN status = 'отменено' THEN 1 ELSE 0 END) as cancelled
    FROM appointments 
    WHERE doctor_id = p_doctor_id
        AND DATE(appointment_date) BETWEEN p_start_date AND p_end_date;
END$$

-- 19. Получение последних назначений врача
CREATE PROCEDURE `get_recent_appointments_by_doctor`(
    IN p_doctor_id INT UNSIGNED,
    IN p_limit INT
)
BEGIN
    SELECT 
        a.id_appointment, 
        a.appointment_date, 
        a.status,
        p.adres_pac as patient_address,
        a.urgency
    FROM appointments a
    JOIN patient p ON a.patient_passport = p.pasportnie_dannie_pac
    WHERE a.doctor_id = p_doctor_id
    ORDER BY a.appointment_date DESC
    LIMIT p_limit;
END$$

-- 20. Получение анализа по ID
CREATE PROCEDURE `get_analysis_by_id`(IN p_analysis_id INT UNSIGNED)
BEGIN
    SELECT 
        id_analysis, 
        analysis_name, 
        analysis_code, 
        category
    FROM analyses 
    WHERE id_analysis = p_analysis_id 
        AND is_active = 1;
END$$

-- 21. Получение всех назначений для администратора
CREATE PROCEDURE `get_all_appointments_for_admin`()
BEGIN
    SELECT 
        a.id_appointment,
        a.appointment_date,
        a.status,
        a.urgency,
        a.notes,
        p.pasportnie_dannie_pac as patient_passport,
        p.adres_pac as patient_address,
        YEAR(CURRENT_DATE) - YEAR(p.data_rojdenia) as patient_age,
        d.FIO as doctor_name,
        o.name_otd as department_name
    FROM appointments a
    JOIN patient p ON a.patient_passport = p.pasportnie_dannie_pac
    LEFT JOIN doctor d ON a.doctor_id = d.id_doctor
    LEFT JOIN otdelenie o ON p.id_otdelenia = o.id_otdelenie
    ORDER BY a.appointment_date DESC;
END$$

-- 22. Получение статистики для администратора
CREATE PROCEDURE `get_admin_statistics`()
BEGIN
    SELECT 
        COUNT(*) as total_appointments,
        SUM(CASE WHEN status = 'назначено' THEN 1 ELSE 0 END) as scheduled,
        SUM(CASE WHEN status = 'выполнено' THEN 1 ELSE 0 END) as completed,
        SUM(CASE WHEN status = 'черновик' THEN 1 ELSE 0 END) as draft,
        SUM(CASE WHEN status = 'отменено' THEN 1 ELSE 0 END) as cancelled
    FROM appointments;
END$$

-- 23. Получение последних назначений для администратора
CREATE PROCEDURE `get_recent_appointments_for_admin`(IN p_limit INT)
BEGIN
    SELECT 
        a.id_appointment,
        a.appointment_date,
        a.status,
        a.urgency,
        p.adres_pac as patient_address,
        d.FIO as doctor_name
    FROM appointments a
    LEFT JOIN patient p ON a.patient_passport = p.pasportnie_dannie_pac
    LEFT JOIN doctor d ON a.doctor_id = d.id_doctor
    ORDER BY a.appointment_date DESC
    LIMIT p_limit;
END$$

-- 24. Отмена назначения администратором 
CREATE PROCEDURE `cancel_appointment_admin`(
    IN p_appointment_id INT UNSIGNED,
    IN p_admin_id INT UNSIGNED
)
BEGIN
    DECLARE v_current_status VARCHAR(20);
    DECLARE v_rows_affected INT;

    -- Проверяем текущий статус назначения
    SELECT status INTO v_current_status
    FROM appointments
    WHERE id_appointment = p_appointment_id;

    -- Если назначение не найдено
    IF v_current_status IS NULL THEN
        SELECT 0 as success, 'Назначение не найдено' as message;
    -- Если назначение уже отменено
    ELSEIF v_current_status = 'отменено' THEN
        SELECT 0 as success, 'Назначение уже отменено' as message;
    -- Если назначение уже выполнено
    ELSEIF v_current_status = 'выполнено' THEN
        SELECT 0 as success, 'Нельзя отменить выполненное назначение' as message;
    ELSE
        -- Отменяем назначение
        UPDATE appointments
        SET status = 'отменено'
        WHERE id_appointment = p_appointment_id;

        SET v_rows_affected = ROW_COUNT();

        IF v_rows_affected > 0 THEN
            -- Для администратора просто отменяем, без записи в лог (если таблицы нет)
            SELECT 1 as success, 'Назначение успешно отменено администратором' as message;
        ELSE
            SELECT 0 as success, 'Не удалось отменить назначение' as message;
        END IF;
    END IF;
END$$

-- 25. Отмена назначения главным врачом
CREATE PROCEDURE `cancel_appointment_head_doctor`(
    IN p_appointment_id INT UNSIGNED,
    IN p_head_doctor_id INT UNSIGNED
)
BEGIN
    DECLARE v_current_status VARCHAR(20);
    DECLARE v_patient_passport INT UNSIGNED;
    DECLARE v_patient_department_id INT UNSIGNED;
    DECLARE v_head_department_id INT UNSIGNED;
    DECLARE v_rows_affected INT;

    -- Получаем информацию о назначении
    SELECT a.status, a.patient_passport, p.id_otdelenia
    INTO v_current_status, v_patient_passport, v_patient_department_id
    FROM appointments a
    JOIN patient p ON a.patient_passport = p.pasportnie_dannie_pac
    WHERE a.id_appointment = p_appointment_id;

    -- Если назначение не найдено
    IF v_current_status IS NULL THEN
        SELECT 0 as success, 'Назначение не найдено' as message;
    -- Если назначение уже отменено
    ELSEIF v_current_status = 'отменено' THEN
        SELECT 0 as success, 'Назначение уже отменено' as message;
    -- Если назначение уже выполнено
    ELSEIF v_current_status = 'выполнено' THEN
        SELECT 0 as success, 'Нельзя отменить выполненное назначение' as message;
    ELSE
        -- Проверяем, что главный врач является главным в отделении пациента
        SELECT id_otdelenie INTO v_head_department_id
        FROM glav_doctor
        WHERE id_doctor = p_head_doctor_id
            AND is_head = 1;

        IF v_head_department_id IS NULL THEN
            SELECT 0 as success, 'Вы не являетесь главным врачом' as message;
        ELSEIF v_patient_department_id != v_head_department_id THEN
            SELECT 0 as success, 'Пациент не находится в вашем отделении' as message;
        ELSE
            -- Отменяем назначение
            UPDATE appointments
            SET status = 'отменено'
            WHERE id_appointment = p_appointment_id;

            SET v_rows_affected = ROW_COUNT();

            IF v_rows_affected > 0 THEN
                SELECT 1 as success, 'Назначение успешно отменено главным врачом' as message;
            ELSE
                SELECT 0 as success, 'Не удалось отменить назначение' as message;
            END IF;
        END IF;
    END IF;
END$$

-- 26. Отмена назначения обычным врачом
CREATE PROCEDURE `cancel_appointment_doctor`(
    IN p_appointment_id INT UNSIGNED,
    IN p_doctor_id INT UNSIGNED
)
BEGIN
    DECLARE v_current_status VARCHAR(20);
    DECLARE v_appointment_doctor_id INT UNSIGNED;
    DECLARE v_rows_affected INT;

    -- Получаем информацию о назначении
    SELECT status, doctor_id INTO v_current_status, v_appointment_doctor_id
    FROM appointments
    WHERE id_appointment = p_appointment_id;

    -- Если назначение не найдено
    IF v_current_status IS NULL THEN
        SELECT 0 as success, 'Назначение не найдено' as message;
    -- Если назначение уже отменено
    ELSEIF v_current_status = 'отменено' THEN
        SELECT 0 as success, 'Назначение уже отменено' as message;
    -- Если назначение уже выполнено
    ELSEIF v_current_status = 'выполнено' THEN
        SELECT 0 as success, 'Нельзя отменить выполненное назначение' as message;
    -- Проверяем, что врач отменяет свое назначение
    ELSEIF v_appointment_doctor_id != p_doctor_id THEN
        SELECT 0 as success, 'Вы можете отменять только свои назначения' as message;
    ELSE
        -- Отменяем назначение
        UPDATE appointments
        SET status = 'отменено'
        WHERE id_appointment = p_appointment_id;

        SET v_rows_affected = ROW_COUNT();

        IF v_rows_affected > 0 THEN
            SELECT 1 as success, 'Ваше назначение успешно отменено' as message;
        ELSE
            SELECT 0 as success, 'Не удалось отменить назначение' as message;
        END IF;
    END IF;
END$$

-- 27. Универсальная процедура отмены назначения
CREATE PROCEDURE `cancel_appointment_proc`(
    IN p_appointment_id INT UNSIGNED,
    IN p_user_id INT UNSIGNED,
    IN p_user_role VARCHAR(20)
)
BEGIN
    -- В зависимости от роли вызываем соответствующую процедуру
    IF p_user_role = 'admin' THEN
        CALL cancel_appointment_admin(p_appointment_id, p_user_id);
    ELSEIF p_user_role = 'head' THEN
        CALL cancel_appointment_head_doctor(p_appointment_id, p_user_id);
    ELSEIF p_user_role = 'doctor' THEN
        CALL cancel_appointment_doctor(p_appointment_id, p_user_id);
    ELSE
        SELECT 0 as success, 'Неизвестная роль пользователя' as message;
    END IF;
END$$

-- 28. Процедура для добавления нескольких элементов назначения
CREATE PROCEDURE `create_appointment_with_items`(
    IN p_patient_passport INT UNSIGNED,
    IN p_doctor_id INT UNSIGNED,
    IN p_notes TEXT,
    IN p_urgency ENUM('обычная','срочная','очень_срочная'),
    IN p_items_json TEXT
)
BEGIN
    DECLARE v_appointment_id INT UNSIGNED;
    DECLARE v_doctor_id INT UNSIGNED;
    DECLARE v_item_count INT DEFAULT 0;
    
    -- Если doctor_id = 0, устанавливаем NULL (для администратора)
    IF p_doctor_id = 0 THEN
        SET v_doctor_id = NULL;
    ELSE
        SET v_doctor_id = p_doctor_id;
    END IF;
    
    START TRANSACTION;
    
    -- Создаем назначение
    INSERT INTO appointments 
        (patient_passport, doctor_id, notes, urgency, status, appointment_date)
    VALUES 
        (p_patient_passport, v_doctor_id, p_notes, p_urgency, 'назначено', NOW());
    
    SET v_appointment_id = LAST_INSERT_ID();
    
    -- Добавляем элементы (если передан JSON)
    IF p_items_json IS NOT NULL AND p_items_json != '' THEN
        -- Здесь можно добавить парсинг JSON и вставку элементов
        -- Пока просто возвращаем ID назначения
        SET v_item_count = 1;
    END IF;
    
    COMMIT;
    
    SELECT v_appointment_id as appointment_id, v_item_count as items_added;
END$$

DELIMITER ;

-- =============================================
-- СОЗДАНИЕ ТАБЛИЦ ЕСЛИ ОНИ ОТСУТСТВУЮТ
-- =============================================

CREATE TABLE IF NOT EXISTS `analyses` (
  `id_analysis` int unsigned NOT NULL AUTO_INCREMENT,
  `analysis_name` varchar(200) NOT NULL COMMENT 'Название анализа',
  `analysis_code` varchar(50) NOT NULL COMMENT 'Код анализа',
  `category` varchar(100) NOT NULL COMMENT 'Категория анализа',
  `is_active` tinyint(1) DEFAULT '1' COMMENT 'Активен ли анализ',
  `created_at` timestamp DEFAULT CURRENT_TIMESTAMP COMMENT 'Дата создания',
  PRIMARY KEY (`id_analysis`),
  UNIQUE KEY `analysis_code_UNIQUE` (`analysis_code`),
  KEY `idx_category` (`category`),
  KEY `idx_is_active` (`is_active`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Таблица анализов';

CREATE TABLE IF NOT EXISTS `appointments` (
  `id_appointment` int unsigned NOT NULL AUTO_INCREMENT,
  `patient_passport` int unsigned NOT NULL COMMENT 'Паспортные данные пациента',
  `doctor_id` int unsigned DEFAULT NULL COMMENT 'ID врача (NULL для администратора)',
  `appointment_date` timestamp DEFAULT CURRENT_TIMESTAMP COMMENT 'Дата назначения',
  `status` enum('черновик','назначено','в_процессе','выполнено','отменено') DEFAULT 'назначено' COMMENT 'Статус назначения',
  `notes` text COMMENT 'Примечания',
  `urgency` enum('обычная','срочная','очень_срочная') DEFAULT 'обычная' COMMENT 'Срочность',
  `created_at` timestamp DEFAULT CURRENT_TIMESTAMP COMMENT 'Дата создания запии',
  PRIMARY KEY (`id_appointment`),
  KEY `fk_appointment_patient` (`patient_passport`),
  KEY `fk_appointment_doctor` (`doctor_id`),
  KEY `idx_status` (`status`),
  KEY `idx_appointment_date` (`appointment_date`),
  CONSTRAINT `fk_appointment_doctor` FOREIGN KEY (`doctor_id`) REFERENCES `doctor` (`id_doctor`) ON DELETE SET NULL,
  CONSTRAINT `fk_appointment_patient` FOREIGN KEY (`patient_passport`) REFERENCES `patient` (`pasportnie_dannie_pac`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Таблица назначений анализов';

CREATE TABLE IF NOT EXISTS `appointment_items` (
  `id_item` int unsigned NOT NULL AUTO_INCREMENT,
  `appointment_id` int unsigned NOT NULL COMMENT 'ID назначения',
  `analysis_id` int unsigned NOT NULL COMMENT 'ID анализа',
  `quantity` int DEFAULT '1' COMMENT 'Количество',
  `created_at` timestamp DEFAULT CURRENT_TIMESTAMP COMMENT 'Дата создания',
  PRIMARY KEY (`id_item`),
  KEY `fk_item_appointment` (`appointment_id`),
  KEY `fk_item_analysis` (`analysis_id`),
  KEY `idx_appointment_id` (`appointment_id`),
  CONSTRAINT `fk_item_appointment` FOREIGN KEY (`appointment_id`) REFERENCES `appointments` (`id_appointment`) ON DELETE CASCADE,
  CONSTRAINT `fk_item_analysis` FOREIGN KEY (`analysis_id`) REFERENCES `analyses` (`id_analysis`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Таблица элементов назначения';

CREATE TABLE IF NOT EXISTS `admin_actions` (
  `id_action` int unsigned NOT NULL AUTO_INCREMENT,
  `admin_id` int unsigned NOT NULL COMMENT 'ID администратора',
  `action_type` varchar(50) NOT NULL COMMENT 'Тип действия',
  `appointment_id` int unsigned DEFAULT NULL COMMENT 'ID назначения (если применимо)',
  `action_date` timestamp DEFAULT CURRENT_TIMESTAMP COMMENT 'Дата действия',
  `details` text COMMENT 'Дополнительные детали',
  PRIMARY KEY (`id_action`),
  KEY `idx_admin_id` (`admin_id`),
  KEY `idx_action_date` (`action_date`),
  KEY `fk_admin_action_appointment` (`appointment_id`),
  CONSTRAINT `fk_admin_action_appointment` FOREIGN KEY (`appointment_id`) REFERENCES `appointments` (`id_appointment`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Логи действий администраторов';

-- =============================================
-- ЗАПОЛНЕНИЕ ТЕСТОВЫМИ ДАННЫМИ
-- =============================================

-- Заполняем таблицу анализов тестовыми данными
INSERT INTO analyses (analysis_name, analysis_code, category) 
SELECT * FROM (SELECT 'Общий анализ крови', 'CBC', 'Гематология') AS tmp
WHERE NOT EXISTS (SELECT 1 FROM analyses WHERE analysis_code = 'CBC') LIMIT 1;

INSERT INTO analyses (analysis_name, analysis_code, category) 
SELECT * FROM (SELECT 'Биохимический анализ крови', 'BCH', 'Биохимия') AS tmp
WHERE NOT EXISTS (SELECT 1 FROM analyses WHERE analysis_code = 'BCH') LIMIT 1;

INSERT INTO analyses (analysis_name, analysis_code, category) 
SELECT * FROM (SELECT 'Общий анализ мочи', 'URINE', 'Общий') AS tmp
WHERE NOT EXISTS (SELECT 1 FROM analyses WHERE analysis_code = 'URINE') LIMIT 1;

INSERT INTO analyses (analysis_name, analysis_code, category) 
SELECT * FROM (SELECT 'Анализ крови на глюкозу', 'GLUCOSE', 'Биохимия') AS tmp
WHERE NOT EXISTS (SELECT 1 FROM analyses WHERE analysis_code = 'GLUCOSE') LIMIT 1;

INSERT INTO analyses (analysis_name, analysis_code, category) 
SELECT * FROM (SELECT 'Анализ на холестерин', 'CHOLESTEROL', 'Биохимия') AS tmp
WHERE NOT EXISTS (SELECT 1 FROM analyses WHERE analysis_code = 'CHOLESTEROL') LIMIT 1;

INSERT INTO analyses (analysis_name, analysis_code, category) 
SELECT * FROM (SELECT 'Анализ на гормоны щитовидной железы', 'THYROID', 'Эндокринология') AS tmp
WHERE NOT EXISTS (SELECT 1 FROM analyses WHERE analysis_code = 'THYROID') LIMIT 1;

INSERT INTO analyses (analysis_name, analysis_code, category) 
SELECT * FROM (SELECT 'Анализ на ВИЧ', 'HIV', 'Инфектология') AS tmp
WHERE NOT EXISTS (SELECT 1 FROM analyses WHERE analysis_code = 'HIV') LIMIT 1;

INSERT INTO analyses (analysis_name, analysis_code, category) 
SELECT * FROM (SELECT 'Анализ на гепатит', 'HEPATITIS', 'Инфектология') AS tmp
WHERE NOT EXISTS (SELECT 1 FROM analyses WHERE analysis_code = 'HEPATITIS') LIMIT 1;

SELECT 'Все процедуры и таблицы успешно созданы!' as message;

-- Дополнительные процедуры для работы с корзиной
DELIMITER $$

-- Процедура для массового создания назначений
CREATE PROCEDURE `create_appointment_with_items_proc`(
    IN p_patient_passport INT UNSIGNED,
    IN p_doctor_id INT UNSIGNED,
    IN p_notes TEXT,
    IN p_urgency ENUM('обычная','срочная','очень_срочная'),
    IN p_items_json TEXT
)
BEGIN
    DECLARE v_appointment_id INT UNSIGNED;
    DECLARE v_items_count INT DEFAULT 0;
    DECLARE v_index INT DEFAULT 0;
    DECLARE v_analysis_id INT UNSIGNED;
    DECLARE v_quantity INT;
    
    -- Создаем назначение
    CALL create_appointment_proc(p_patient_passport, p_doctor_id, p_notes, p_urgency);
    
    -- Получаем ID созданного назначения
    SELECT LAST_INSERT_ID() INTO v_appointment_id;
    
    -- Если передан JSON с элементами, добавляем их
    IF p_items_json IS NOT NULL AND p_items_json != '' THEN
        -- Здесь нужно реализовать парсинг JSON и добавление элементов
        -- Пока просто возвращаем ID назначения
        SET v_items_count = 1;
    END IF;
    
    SELECT v_appointment_id as appointment_id, v_items_count as items_added;
END$$

-- Процедура для обновления статуса назначения
CREATE PROCEDURE `update_appointment_status`(
    IN p_appointment_id INT UNSIGNED,
    IN p_new_status VARCHAR(20),
    IN p_user_id INT UNSIGNED,
    IN p_user_role VARCHAR(20)
)
BEGIN
    DECLARE v_current_status VARCHAR(20);
    DECLARE v_appointment_doctor_id INT UNSIGNED;
    
    -- Получаем текущий статус и doctor_id назначения
    SELECT status, doctor_id INTO v_current_status, v_appointment_doctor_id
    FROM appointments
    WHERE id_appointment = p_appointment_id;
    
    -- Проверяем существование назначения
    IF v_current_status IS NULL THEN
        SELECT 0 as success, 'Назначение не найдено' as message;
    ELSEIF v_current_status = 'выполнено' THEN
        SELECT 0 as success, 'Нельзя изменить статус выполненного назначения' as message;
    ELSEIF v_current_status = 'отменено' THEN
        SELECT 0 as success, 'Нельзя изменить статус отмененного назначения' as message;
    ELSE
        -- Проверяем права доступа
        IF p_user_role = 'admin' OR 
           (p_user_role = 'head' AND EXISTS (
                SELECT 1 FROM glav_doctor gd 
                JOIN patient p ON gd.id_otdelenie = p.id_otdelenia
                JOIN appointments a ON p.pasportnie_dannie_pac = a.patient_passport
                WHERE a.id_appointment = p_appointment_id 
                    AND gd.id_doctor = p_user_id 
                    AND gd.is_head = 1
           )) OR 
           (p_user_role = 'doctor' AND v_appointment_doctor_id = p_user_id) THEN
            
            -- Обновляем статус
            UPDATE appointments
            SET status = p_new_status
            WHERE id_appointment = p_appointment_id;
            
            IF ROW_COUNT() > 0 THEN
                SELECT 1 as success, 'Статус успешно обновлен' as message;
            ELSE
                SELECT 0 as success, 'Не удалось обновить статус' as message;
            END IF;
        ELSE
            SELECT 0 as success, 'Недостаточно прав для изменения статуса' as message;
        END IF;
    END IF;
END$$

-- Процедура для получения статистики по категориям анализов
CREATE PROCEDURE `get_analysis_statistics_by_doctor`(
    IN p_doctor_id INT UNSIGNED,
    IN p_start_date DATE,
    IN p_end_date DATE
)
BEGIN
    SELECT 
        a.category,
        COUNT(ai.id_item) as analysis_count,
        SUM(ai.quantity) as total_quantity,
        COUNT(DISTINCT ap.id_appointment) as appointment_count
    FROM appointment_items ai
    JOIN analyses a ON ai.analysis_id = a.id_analysis
    JOIN appointments ap ON ai.appointment_id = ap.id_appointment
    WHERE ap.doctor_id = p_doctor_id
        AND DATE(ap.appointment_date) BETWEEN p_start_date AND p_end_date
        AND ap.status != 'отменено'
    GROUP BY a.category
    ORDER BY analysis_count DESC;
END$$

DELIMITER ;
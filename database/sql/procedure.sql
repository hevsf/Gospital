/* Разработайте процедуру, которая сформирует и сохринит в отдельной таблице БД отчет по форме:
год
Мeсяц
Nº врача
Фамилия врача
количество пациентов врача за этот период!
В отчет выбираются все врачи, которме были назначены лечашими для паджентов, воступивших в госпиталь в указанный период.
Отчет составляется для перноля, год и месяц которого передаются в процедуру в качестве входных парамстров. */
Drop table if exists doctor_patient_report;
DELIMITER //
CREATE TABLE IF NOT EXISTS doctor_patient_report (
    report_id INT AUTO_INCREMENT PRIMARY KEY,
    year INT,
    month INT,
    doctor_id INT,
    doctor_name VARCHAR(45),
    patient_count INT,
    UNIQUE KEY (year, month, doctor_id)
)//

CREATE PROCEDURE IF NOT EXISTS GenerateReport (
    IN input_year INT,
    IN input_month INT
)
BEGIN
    DECLARE start_date DATE;
    DECLARE end_date DATE;
    DECLARE doctor_id_cursor INT;
    DECLARE doctor_name_cursor VARCHAR(45);
    DECLARE patient_count INT;
    DECLARE done INT DEFAULT FALSE;

    DECLARE doctor_cursor CURSOR FOR
        SELECT d.id_doctor, d.FIO FROM Doctor d;

    DECLARE EXIT HANDLER FOR SQLSTATE '02000' SET done = TRUE;

    SET start_date = DATE(CONCAT(input_year, '-', LPAD(input_month, 2, '0'), '-01'));
    SET end_date = LAST_DAY(start_date);

    OPEN doctor_cursor;

    WHILE NOT done DO
        FETCH doctor_cursor INTO doctor_id_cursor, doctor_name_cursor;

        SELECT COUNT(DISTINCT p.pasportnie_dannie_pac) INTO patient_count
        FROM Patient p
        JOIN Istoria_bolezni ib ON p.pasportnie_dannie_pac = ib.pasportnie_dannie_pacienta
        WHERE p.id_doctor = doctor_id_cursor
          AND ib.data_postuplenia >= start_date
          AND ib.data_postuplenia <= end_date;

        IF patient_count > 0 THEN
          INSERT INTO doctor_patient_report (year, month, doctor_id, doctor_name, patient_count)
          VALUES (input_year, input_month, doctor_id_cursor, doctor_name_cursor, patient_count)
          ON DUPLICATE KEY UPDATE patient_count = VALUES(patient_count);
        END IF;


    END WHILE;

    CLOSE doctor_cursor;

END //

DELIMITER ;


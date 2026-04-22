/*Разработайте триггер, который будет срабатывать при добавлений новой записи о пациенте. 
В триггере реализовать увеличение количества пациентов для соответствующего врача за текущий период.*/
CREATE TABLE IF NOT EXISTS doctor_patient_report (
    report_id INT AUTO_INCREMENT PRIMARY KEY,
    year INT,
    month INT,
    doctor_id INT,
    doctor_name VARCHAR(45),
    patient_count INT,
    UNIQUE KEY (year, month, doctor_id)
);
DELIMITER //

DROP TRIGGER IF EXISTS IstoriaBolezniInsertTrigger //

CREATE TRIGGER IstoriaBolezniInsertTrigger
AFTER INSERT ON Istoria_bolezni
FOR EACH ROW
BEGIN
    DECLARE current_year INT;
    DECLARE current_month INT;
    DECLARE doctor_id INT;
    DECLARE doctor_name VARCHAR(45);

    SET current_year = YEAR(NEW.data_postuplenia);
    SET current_month = MONTH(NEW.data_postuplenia);

    SELECT id_doctor INTO doctor_id
    FROM Patient
    WHERE pasportnie_dannie_pac = NEW.pasportnie_dannie_pacienta;

    SELECT FIO INTO doctor_name
    FROM Doctor
    WHERE id_doctor = doctor_id;

    UPDATE doctor_patient_report
    SET patient_count = patient_count + 1
    WHERE year = current_year
      AND month = current_month
      AND doctor_id = doctor_id;

    IF ROW_COUNT() = 0 THEN
        INSERT INTO doctor_patient_report (year, month, doctor_id, doctor_name, patient_count)
        VALUES (current_year, current_month, doctor_id, doctor_name, 1);
    END IF;
END //

DELIMITER ;

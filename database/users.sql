SET FOREIGN_KEY_CHECKS = 0;

-- Добавляем столбцы к существующим таблицам
ALTER TABLE internal_users 
ADD COLUMN doctor_id INT UNSIGNED DEFAULT NULL,
ADD CONSTRAINT fk_internal_doctor FOREIGN KEY(doctor_id) REFERENCES doctor(id_doctor);

ALTER TABLE external_users 
ADD COLUMN patient_passport INT UNSIGNED DEFAULT NULL,
ADD CONSTRAINT fk_external_patient FOREIGN KEY(patient_passport) REFERENCES patient(pasportnie_dannie_pac);

-- Обновляем существующие записи или вставляем новые
INSERT INTO internal_users (login, password, role, doctor_id) VALUES
('sys_admin', 'admin123', 'admin', NULL),
('head', 'head', 'head', 1),
('doc', 'doc', 'phys', 2),
('helpdoc', 'helpdoc', 'helpphys', 4)
ON DUPLICATE KEY UPDATE doctor_id = VALUES(doctor_id);

INSERT INTO external_users (login, password, role, patient_passport) VALUES
('patient001', 'patient123', 'patient', 111111),
('patient002', 'patient456', 'patient', 222222)
ON DUPLICATE KEY UPDATE patient_passport = VALUES(patient_passport);

SET FOREIGN_KEY_CHECKS = 1;
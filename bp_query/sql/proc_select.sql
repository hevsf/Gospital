DELIMITER //

DROP PROCEDURE IF EXISTS universal_query;

CREATE PROCEDURE universal_query(
    IN query_type VARCHAR(50),
    IN diagnosis_param INT,
    IN doctor_id_param INT,
    IN start_date_param DATE,
    IN end_date_param DATE,
    IN department_id_param INT,
    IN specialty_param VARCHAR(255),
    IN start_year INT,
    IN start_month INT,
    IN end_year INT,
    IN end_month INT,
    IN days_count INT
)
BEGIN
    -- 1. Поиск пациентов по диагнозу (исправлен для работы с числовыми кодами)
    IF query_type = 'find_patients_by_diagnosis' THEN
        SELECT DISTINCT
            P.pasportnie_dannie_pac AS passport,
            P.data_rojdenia AS birth_date,
            P.adres_pac AS address,
            IB.main_diagnoz AS diagnosis_code,
            IB.data_postuplenia AS admission_date,
            COALESCE(IB.data_vipiski, 'нет данных') AS discharge_date,
            D.FIO AS doctor_name
        FROM Patient P
        JOIN Istoria_bolezni IB ON P.pasportnie_dannie_pac = IB.pasportnie_dannie_pacienta
        JOIN Doctor D ON P.id_doctor = D.id_doctor
        WHERE IB.main_diagnoz = CAST(diagnosis_param AS UNSIGNED)
        ORDER BY IB.data_postuplenia DESC;


    -- 2. Статистика работы врача за период
    ELSEIF query_type = 'get_doctor_statistics' THEN
        SELECT
            D.FIO AS doctor_name,
            D.specializacia AS specialty,
            COUNT(DISTINCT IB.id_idistoria_bolezni) AS history_count,
            COUNT(DISTINCT C.id_consultacia) AS consultation_count,
            COUNT(DISTINCT P.pasportnie_dannie_pac) AS patient_count,
            COALESCE(AVG(TIMESTAMPDIFF(DAY, IB.data_postuplenia, IB.data_vipiski)), 0) AS avg_treatment_days
        FROM Doctor D
        LEFT JOIN Patient P ON D.id_doctor = P.id_doctor
        LEFT JOIN Istoria_bolezni IB ON P.pasportnie_dannie_pac = IB.pasportnie_dannie_pacienta
            AND IB.data_postuplenia BETWEEN start_date_param AND end_date_param
        LEFT JOIN Consultacia C ON D.id_doctor = C.doctor_id
        WHERE D.id_doctor = doctor_id_param
        GROUP BY D.id_doctor, D.FIO, D.specializacia;

    -- 3. Общая статистика больницы за период
    ELSEIF query_type = 'get_hospital_statistics' THEN
        SELECT
            COUNT(DISTINCT IB.id_idistoria_bolezni) AS total_histories,
            COUNT(DISTINCT IB.pasportnie_dannie_pacienta) AS total_patients,
            COUNT(DISTINCT C.id_consultacia) AS total_consultations,
            COUNT(DISTINCT P.id_doctor) AS active_doctors,
            COALESCE(AVG(TIMESTAMPDIFF(YEAR, P.data_rojdenia, CURDATE())), 0) AS avg_patient_age,
            COALESCE(AVG(TIMESTAMPDIFF(DAY, IB.data_postuplenia, IB.data_vipiski)), 0) AS avg_hospital_stay
        FROM Istoria_bolezni IB
        LEFT JOIN Patient P ON IB.pasportnie_dannie_pacienta = P.pasportnie_dannie_pac
        LEFT JOIN Consultacia C ON C.idistoria_bolezni_id = IB.id_idistoria_bolezni
        WHERE IB.data_postuplenia BETWEEN start_date_param AND end_date_param;

    -- 4. Получение пациентов отделения
    ELSEIF query_type = 'get_patients_by_department' THEN
        SELECT
            P.pasportnie_dannie_pac AS passport,
            P.data_rojdenia AS birth_date,
            P.adres_pac AS address,
            O.name_otd AS department_name,
            D.FIO AS doctor_name,
            IB.main_diagnoz AS current_diagnosis,
            IB.data_postuplenia AS admission_date
        FROM Patient P
        JOIN Otdelenie O ON P.id_otdelenia = O.id_otdelenie
        LEFT JOIN Doctor D ON P.id_doctor = D.id_doctor
        LEFT JOIN Istoria_bolezni IB ON P.pasportnie_dannie_pac = IB.pasportnie_dannie_pacienta
            AND IB.data_vipiski IS NULL
        WHERE P.id_otdelenia = department_id_param
        ORDER BY P.pasportnie_dannie_pac;

    -- 5. Получение врачей по специальности
    ELSEIF query_type = 'get_doctors_by_specialty' THEN
        SELECT
            id_doctor AS doctor_id,
            FIO AS full_name,
            specializacia AS specialty,
            adres AS address,
            date_start_work AS start_date,
            TIMESTAMPDIFF(YEAR, date_start_work, CURDATE()) AS years_of_service
        FROM Doctor
        WHERE specializacia LIKE CONCAT('%', COALESCE(specialty_param, ''), '%')
        ORDER BY years_of_service DESC, FIO;

    -- 6. Поиск врачей, принятых в определенный период
    ELSEIF query_type = 'find_doctors_by_hire_date' THEN
        SELECT
            id_doctor AS doctor_id,
            FIO AS full_name,
            specializacia AS specialty,
            date_start_work AS hire_date,
            TIMESTAMPDIFF(YEAR, date_start_work, CURDATE()) AS experience_years
        FROM Doctor
        WHERE YEAR(date_start_work) BETWEEN COALESCE(start_year, YEAR(CURDATE())) AND COALESCE(end_year, YEAR(CURDATE()))
            AND MONTH(date_start_work) BETWEEN COALESCE(start_month, 1) AND COALESCE(end_month, 12)
        ORDER BY date_start_work DESC;

    -- 7. Поиск недавно выписанных пациентов
    ELSEIF query_type = 'find_recently_discharged_patients' THEN
        SELECT
            P.pasportnie_dannie_pac AS passport,
            P.data_rojdenia AS birth_date,
            P.adres_pac AS address,
            IB.main_diagnoz AS diagnosis,
            IB.data_postuplenia AS admission_date,
            IB.data_vipiski AS discharge_date,
            D.FIO AS treating_doctor,
            TIMESTAMPDIFF(DAY, IB.data_postuplenia, IB.data_vipiski) AS treatment_days
        FROM Patient P
        JOIN Istoria_bolezni IB ON P.pasportnie_dannie_pac = IB.pasportnie_dannie_pacienta
        JOIN Doctor D ON P.id_doctor = D.id_doctor
        WHERE IB.data_vipiski >= DATE_SUB(CURDATE(), INTERVAL COALESCE(days_count, 30) DAY)
            AND IB.data_vipiski IS NOT NULL
        ORDER BY IB.data_vipiski DESC;

    -- 8. Статистика по отделениям
    ELSEIF query_type = 'get_department_statistics' THEN
        SELECT
            O.id_otdelenie AS department_id,
            O.name_otd AS department_name,
            COUNT(DISTINCT P.pasportnie_dannie_pac) AS patient_count,
            COUNT(DISTINCT IB.id_idistoria_bolezni) AS active_histories,
            COALESCE(SUM(Pa.chislo_mest), 0) AS total_beds,
            COALESCE(AVG(TIMESTAMPDIFF(YEAR, P.data_rojdenia, CURDATE())), 0) AS avg_patient_age
        FROM Otdelenie O
        LEFT JOIN Patient P ON O.id_otdelenie = P.id_otdelenia
        LEFT JOIN Istoria_bolezni IB ON P.pasportnie_dannie_pac = IB.pasportnie_dannie_pacienta
            AND IB.data_vipiski IS NULL
        LEFT JOIN Palata Pa ON O.id_otdelenie = Pa.id_otdelenia
        GROUP BY O.id_otdelenie, O.name_otd
        ORDER BY patient_count DESC;

    -- 9. Поиск консультаций по врачу
    ELSEIF query_type = 'get_consultations_by_doctor' THEN
        SELECT
            C.id_consultacia AS consultation_id,
            C.naznachenia AS prescriptions,
            C.nabludenia AS observations,
            IB.main_diagnoz AS diagnosis,
            P.pasportnie_dannie_pac AS patient_passport,
            D.FIO AS doctor_name
        FROM Consultacia C
        JOIN Istoria_bolezni IB ON C.idistoria_bolezni_id = IB.id_idistoria_bolezni
        JOIN Patient P ON IB.pasportnie_dannie_pacienta = P.pasportnie_dannie_pac
        JOIN Doctor D ON C.doctor_id = D.id_doctor
        WHERE C.doctor_id = doctor_id_param
        ORDER BY C.id_consultacia DESC;

    -- 10. Анализ загруженности палат
    ELSEIF query_type = 'get_room_occupancy' THEN
        SELECT
            O.name_otd AS department_name,
            Pa.nomer_palati AS room_number,
            Pa.type_palati AS room_type,
            Pa.chislo_mest AS total_beds,
            COUNT(P.pasportnie_dannie_pac) AS occupied_beds,
            (Pa.chislo_mest - COUNT(P.pasportnie_dannie_pac)) AS available_beds,
            ROUND((COUNT(P.pasportnie_dannie_pac) / NULLIF(Pa.chislo_mest, 0)) * 100, 2) AS occupancy_rate
        FROM Palata Pa
        JOIN Otdelenie O ON Pa.id_otdelenia = O.id_otdelenie
        LEFT JOIN Patient P ON Pa.id_palati = P.id_palati
        GROUP BY O.name_otd, Pa.nomer_palati, Pa.type_palati, Pa.chislo_mest
        ORDER BY O.name_otd, occupancy_rate DESC;

    -- 11. Получение врачей без пациентов
    ELSEIF query_type = 'get_doctors_without_patients' THEN
        SELECT
            D.id_doctor,
            D.FIO,
            D.specializacia,
            D.adres
        FROM Doctor D
        LEFT JOIN Patient P ON D.id_doctor = P.id_doctor
        WHERE P.pasportnie_dannie_pac IS NULL;

    -- 12. Получение самого опытного врача
    ELSEIF query_type = 'get_most_experienced_doctor' THEN
        SELECT
            id_doctor,
            FIO,
            specializacia,
            date_start_work,
            TIMESTAMPDIFF(YEAR, date_start_work, CURDATE()) AS experience_years
        FROM Doctor
        ORDER BY experience_years DESC
        LIMIT 1;

    ELSE
        SELECT 'Неизвестный тип запроса' AS error;
    END IF;
END //
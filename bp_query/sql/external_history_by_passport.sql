SELECT
    P.pasportnie_dannie_pac AS passport,
    P.data_rojdenia AS birth_date,
    P.adres_pac AS address,
    IB.main_diagnoz AS diagnosis_code,
    IB.data_postuplenia AS admission_date,
    IB.data_vipiski AS discharge_date,
    D.FIO AS doctor_name
FROM Patient P
JOIN Istoria_bolezni IB ON P.pasportnie_dannie_pac = IB.pasportnie_dannie_pacienta
JOIN Doctor D ON P.id_doctor = D.id_doctor
WHERE IB.main_diagnoz = %s
ORDER BY IB.data_postuplenia DESC;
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
WHERE C.doctor_id = %s
ORDER BY C.id_consultacia DESC;
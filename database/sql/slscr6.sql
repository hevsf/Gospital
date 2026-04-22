DROP VIEW IF EXISTS DoctorPatientCounts;
    
CREATE VIEW DoctorPatientCounts AS
SELECT id_doctor, COUNT(*) AS patient_count
FROM Patient
GROUP BY id_doctor
ORDER BY patient_count DESC 
LIMIT 1;

SELECT D.*
FROM Doctor D
JOIN DoctorPatientCounts dpc ON D.id_doctor = dpc.id_doctor
WHERE dpc.id_doctor = dpc.id_doctor


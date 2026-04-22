SELECT D.id_doctor, D.FIO, count(*) as chislo_pac
FROM Doctor D
JOIN Patient P on D.id_doctor = P.id_doctor
GROUP BY D.id_doctor
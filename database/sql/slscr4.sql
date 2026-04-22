SELECT D.*
FROM Doctor D
LEFT JOIN Patient P on P.id_doctor = D.id_doctor
WHERE P.pasportnie_dannie_pac is NULL

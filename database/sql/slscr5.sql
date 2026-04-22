SELECT D.*
FROM Doctor D
LEFT JOIN Patient P on P.id_doctor = D.id_doctor
LEFT JOIN Istoria_bolezni IB on IB.pasportnie_dannie_pacienta = P.pasportnie_dannie_pac
WHERE P.pasportnie_dannie_pac is NULL OR (YEAR(IB.data_postuplenia) != 2020 AND MONTH(IB.data_postuplenia) != 3)

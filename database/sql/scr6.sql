SELECT ist.id_idistoria_bolezni, count(*) as chislo_conslutacii
FROM Istoria_bolezni ist
JOIN Consultacia c on c.idistoria_bolezni_id = ist.id_idistoria_bolezni
GROUP BY ist.id_idistoria_bolezni
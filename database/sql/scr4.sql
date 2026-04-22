   SELECT O.name_otd, AVG(TIMESTAMPDIFF(YEAR, P.data_rojdenia, CURDATE())) AS sr_voz
   FROM Otdelenie O
   JOIN Patient P ON O.id_otdelenie = P.id_otdelenia
   GROUP BY O.name_otd;
   
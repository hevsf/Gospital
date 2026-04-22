SELECT O.id_otdelenie, O.name_otd, O.FIO, sum(P.chislo_mest)
FROM Otdelenie O
left join Palata P on O.id_otdelenie = P.id_otdelenia
group by O.id_otdelenie;
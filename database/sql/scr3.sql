select O.name_otd, P.type_palati, sum(P.chislo_mest)
from Otdelenie O
left join Palata P on O.id_otdelenie = P.id_otdelenia
group by O.id_otdelenie, P.type_palati;
select P.* 
from Patient P
join Istoria_bolezni IB on P.pasportnie_dannie_pac = IB.pasportnie_dannie_pacienta
where date(NOW() - INTERVAL 20 DAY) <= date(IB.data_vipiski)
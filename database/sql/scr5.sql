   SELECT count(*) as iz_Moscow
   FROM Patient P
   left join Istoria_bolezni IB on P.pasportnie_dannie_pac = IB.pasportnie_dannie_pacienta
   WHERE LOWER(SUBSTRING_INDEX(P.adres_pac, ', ', -1)) in ('moscow') and IB.data_vipiski is NULL
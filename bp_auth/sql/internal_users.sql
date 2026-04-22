SELECT login, password, role, doctor_id
FROM internal_users
WHERE login=%s AND password=%s;

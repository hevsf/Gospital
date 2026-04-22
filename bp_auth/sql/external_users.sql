SELECT login, password, role, patient_passport
FROM external_users
WHERE login=%s AND password=%s;

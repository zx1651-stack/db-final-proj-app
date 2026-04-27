USE milestone3_db;

DROP USER IF EXISTS 'finance_developer'@'%';
DROP USER IF EXISTS 'finance_app'@'%';
DROP USER IF EXISTS 'finance_readonly'@'%';

CREATE USER 'finance_developer'@'%' IDENTIFIED BY 'developer_password_123';
CREATE USER 'finance_app'@'%' IDENTIFIED BY 'app_password_123';
CREATE USER 'finance_readonly'@'%' IDENTIFIED BY 'readonly_password_123';

GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, DROP, INDEX, TRIGGER, EXECUTE
ON milestone3_db.*
TO 'finance_developer'@'%';

GRANT SELECT, INSERT, UPDATE, DELETE, EXECUTE
ON milestone3_db.*
TO 'finance_app'@'%';

GRANT SELECT
ON milestone3_db.*
TO 'finance_readonly'@'%';

REVOKE CREATE, ALTER, DROP, INDEX, TRIGGER
ON milestone3_db.*
FROM 'finance_app'@'%';

REVOKE INSERT, UPDATE, DELETE, CREATE, ALTER, DROP, INDEX, TRIGGER, EXECUTE
ON milestone3_db.*
FROM 'finance_readonly'@'%';

USE milestone3_db;

DROP TRIGGER IF EXISTS trg_accounts_before_insert;
DROP TRIGGER IF EXISTS trg_accounts_before_update;

DELIMITER $$

CREATE TRIGGER trg_accounts_before_insert
BEFORE INSERT ON Accounts
FOR EACH ROW
BEGIN
    IF NEW.user_id IS NULL AND NEW.owner_group_id IS NULL THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Account must belong to either a user or a group.';
    END IF;

    IF NEW.user_id IS NOT NULL AND NEW.owner_group_id IS NOT NULL THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Account cannot belong to both a user and a group.';
    END IF;

    IF NEW.balance < 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Account balance cannot be negative.';
    END IF;
END$$

CREATE TRIGGER trg_accounts_before_update
BEFORE UPDATE ON Accounts
FOR EACH ROW
BEGIN
    IF NEW.user_id IS NULL AND NEW.owner_group_id IS NULL THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Account must belong to either a user or a group.';
    END IF;

    IF NEW.user_id IS NOT NULL AND NEW.owner_group_id IS NOT NULL THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Account cannot belong to both a user and a group.';
    END IF;

    IF NEW.balance < 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Account balance cannot be negative.';
    END IF;
END$$

DELIMITER ;
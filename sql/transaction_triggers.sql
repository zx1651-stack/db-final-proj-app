USE milestone3_db;

DROP TRIGGER IF EXISTS trg_transactions_before_insert;
DROP TRIGGER IF EXISTS trg_transactions_after_insert;

DELIMITER $$

CREATE TRIGGER trg_transactions_before_insert
BEFORE INSERT ON Transactions
FOR EACH ROW
BEGIN
    DECLARE v_sender_user_id INT;
    DECLARE v_sender_group_id INT;
    DECLARE v_sender_currency_code VARCHAR(20);
    DECLARE v_sender_country_name VARCHAR(100);
    DECLARE v_sender_balance DECIMAL(18, 2);

    DECLARE v_receiver_user_id INT;
    DECLARE v_receiver_group_id INT;
    DECLARE v_receiver_currency_code VARCHAR(20);
    DECLARE v_receiver_country_name VARCHAR(100);

    DECLARE v_currency_type VARCHAR(30);
    DECLARE v_exchange_rate_to_base DECIMAL(10, 6);

    DECLARE v_sender_current_volume DECIMAL(18, 2);
    DECLARE v_sender_new_volume DECIMAL(18, 2);

    DECLARE v_geo_fixed_fee_in_base DECIMAL(18, 2) DEFAULT 0.00;
    DECLARE v_geo_fixed_fee_in_currency DECIMAL(18, 2) DEFAULT 0.00;
    DECLARE v_volume_fee_rate DECIMAL(10, 6) DEFAULT 0.000000;
    DECLARE v_volume_fee_amount DECIMAL(18, 2) DEFAULT 0.00;
    DECLARE v_outgoing_tax_rate DECIMAL(10, 6) DEFAULT 0.000000;
    DECLARE v_outgoing_tax_amount DECIMAL(18, 2) DEFAULT 0.00;
    DECLARE v_incoming_tax_rate DECIMAL(10, 6) DEFAULT 0.000000;
    DECLARE v_incoming_tax_amount DECIMAL(18, 2) DEFAULT 0.00;
    DECLARE v_total_tax_deduction DECIMAL(18, 2) DEFAULT 0.00;
    DECLARE v_total_fee_deduction DECIMAL(18, 2) DEFAULT 0.00;

    DECLARE v_amount_in_base DECIMAL(18, 2);

    DECLARE v_rule_count INT DEFAULT 0;
    DECLARE v_issuing_group_id INT DEFAULT NULL;
    DECLARE v_stock_group_id INT DEFAULT NULL;

    DECLARE v_sender_member_share DECIMAL(18, 2) DEFAULT 0.00;
    DECLARE v_group_total_share DECIMAL(18, 2) DEFAULT 0.00;
    DECLARE v_sender_required_amount DECIMAL(18, 2) DEFAULT 0.00;

    IF NEW.amount <= 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Transaction amount must be greater than zero.';
    END IF;

    SELECT currency_type, exchange_rate_to_base
    INTO v_currency_type, v_exchange_rate_to_base
    FROM Currencies
    WHERE currency_code = NEW.currency_code;

    IF v_currency_type IS NULL THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Currency does not exist.';
    END IF;

    SET NEW.exchange_rate_to_base_at_tx = v_exchange_rate_to_base;

    IF NEW.tx_type = 'TRANSFER' THEN

        IF NEW.sender_account_id IS NULL OR NEW.receiver_account_id IS NULL THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Sender and receiver accounts are required for TRANSFER.';
        END IF;

        IF NEW.sender_account_id = NEW.receiver_account_id THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Sender and receiver accounts must be different.';
        END IF;

        SELECT COUNT(*)
        INTO v_rule_count
        FROM Accounts
        WHERE account_id = NEW.sender_account_id;

        IF v_rule_count = 0 THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Sender account does not exist.';
        END IF;

        SELECT user_id, owner_group_id, currency_code, country_name, balance
        INTO v_sender_user_id, v_sender_group_id, v_sender_currency_code, v_sender_country_name, v_sender_balance
        FROM Accounts
        WHERE account_id = NEW.sender_account_id;

        SELECT COUNT(*)
        INTO v_rule_count
        FROM Accounts
        WHERE account_id = NEW.receiver_account_id;

        IF v_rule_count = 0 THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Receiver account does not exist.';
        END IF;

        SELECT user_id, owner_group_id, currency_code, country_name
        INTO v_receiver_user_id, v_receiver_group_id, v_receiver_currency_code, v_receiver_country_name
        FROM Accounts
        WHERE account_id = NEW.receiver_account_id;

        IF v_sender_currency_code <> NEW.currency_code THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Sender account currency does not match transaction currency.';
        END IF;

        IF v_receiver_currency_code <> NEW.currency_code THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Receiver account currency does not match transaction currency.';
        END IF;

        SET NEW.sender_country_name = v_sender_country_name;
        SET NEW.receiver_country_name = v_receiver_country_name;

        IF v_sender_country_name <> v_receiver_country_name THEN
            SELECT outgoing_tax_rate
            INTO v_outgoing_tax_rate
            FROM Countries
            WHERE country_name = v_sender_country_name;

            SELECT incoming_tax_rate
            INTO v_incoming_tax_rate
            FROM Countries
            WHERE country_name = v_receiver_country_name;
        ELSE
            SET v_outgoing_tax_rate = 0.000000;
            SET v_incoming_tax_rate = 0.000000;
        END IF;

        IF v_currency_type = 'NORMAL' THEN

            SET v_outgoing_tax_amount = ROUND(NEW.amount * v_outgoing_tax_rate, 2);
            SET v_incoming_tax_amount = ROUND(NEW.amount * v_incoming_tax_rate, 2);
            SET v_total_tax_deduction = v_outgoing_tax_amount + v_incoming_tax_amount;

            IF v_exchange_rate_to_base <= 0 THEN
                SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Currency exchange rate must be greater than zero.';
            END IF;

            SET v_amount_in_base = ROUND(NEW.amount * v_exchange_rate_to_base, 2);

            SELECT COUNT(*)
            INTO v_rule_count
            FROM Geo_Fee_Rules
            WHERE sender_country_name = v_sender_country_name
              AND receiver_country_name = v_receiver_country_name;

            IF v_rule_count > 0 THEN
                SELECT fixed_fee_in_base
                INTO v_geo_fixed_fee_in_base
                FROM Geo_Fee_Rules
                WHERE sender_country_name = v_sender_country_name
                  AND receiver_country_name = v_receiver_country_name;
            ELSE
                SET v_geo_fixed_fee_in_base = 0.00;
            END IF;

            IF v_sender_user_id IS NOT NULL THEN
                SELECT total_transaction_volume_in_base
                INTO v_sender_current_volume
                FROM Users
                WHERE user_id = v_sender_user_id;
            ELSE
                SELECT total_transaction_volume_in_base
                INTO v_sender_current_volume
                FROM Owner_Groups
                WHERE owner_group_id = v_sender_group_id;
            END IF;

            SET v_sender_new_volume = v_sender_current_volume + v_amount_in_base;

            SELECT percentage_fee_rate
            INTO v_volume_fee_rate
            FROM Volume_Tiers
            WHERE threshold_in_base >= v_sender_new_volume
            ORDER BY threshold_in_base ASC
            LIMIT 1;

            IF v_volume_fee_rate IS NULL THEN
                SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'No matching volume tier was found.';
            END IF;

            SET v_volume_fee_amount = ROUND(NEW.amount * v_volume_fee_rate, 2);
            SET v_geo_fixed_fee_in_currency = ROUND(v_geo_fixed_fee_in_base / v_exchange_rate_to_base, 2);
            SET v_total_fee_deduction = v_volume_fee_amount + v_geo_fixed_fee_in_currency;
            SET v_sender_required_amount = NEW.amount + v_total_tax_deduction + v_total_fee_deduction;

            IF v_sender_balance < v_sender_required_amount THEN
                SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Sender balance is insufficient.';
            END IF;

            SET NEW.geo_fixed_fee_in_base = v_geo_fixed_fee_in_base;
            SET NEW.volume_fee_rate = v_volume_fee_rate;
            SET NEW.outgoing_tax_rate = v_outgoing_tax_rate;
            SET NEW.incoming_tax_rate = v_incoming_tax_rate;
            SET NEW.total_tax_deduction = v_total_tax_deduction;
            SET NEW.total_fee_deduction = v_total_fee_deduction;

        ELSEIF v_currency_type = 'GROUP_SHARE' THEN

            SET v_outgoing_tax_amount = CEIL(NEW.amount * v_outgoing_tax_rate);
            SET v_incoming_tax_amount = CEIL(NEW.amount * v_incoming_tax_rate);
            SET v_total_tax_deduction = v_outgoing_tax_amount + v_incoming_tax_amount;

            SELECT owner_group_id
            INTO v_stock_group_id
            FROM Owner_Groups
            WHERE stock_currency_code = NEW.currency_code
            LIMIT 1;

            IF v_stock_group_id IS NULL THEN
                SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'No group matches the stock currency.';
            END IF;

            IF v_sender_user_id IS NOT NULL THEN
                SELECT COUNT(*)
                INTO v_rule_count
                FROM Owner_Group_User_Members
                WHERE owner_group_id = v_stock_group_id
                  AND user_id = v_sender_user_id;

                IF v_rule_count = 0 THEN
                    SIGNAL SQLSTATE '45000'
                    SET MESSAGE_TEXT = 'Sender user has no ownership record for this stock.';
                END IF;

                SELECT share_count
                INTO v_sender_member_share
                FROM Owner_Group_User_Members
                WHERE owner_group_id = v_stock_group_id
                  AND user_id = v_sender_user_id;
            ELSE
                SELECT COUNT(*)
                INTO v_rule_count
                FROM Owner_Group_Group_Members
                WHERE parent_group_id = v_stock_group_id
                  AND member_group_id = v_sender_group_id;

                IF v_rule_count = 0 THEN
                    SIGNAL SQLSTATE '45000'
                    SET MESSAGE_TEXT = 'Sender group has no ownership record for this stock.';
                END IF;

                SELECT share_count
                INTO v_sender_member_share
                FROM Owner_Group_Group_Members
                WHERE parent_group_id = v_stock_group_id
                  AND member_group_id = v_sender_group_id;
            END IF;

            SET v_sender_required_amount = NEW.amount + v_total_tax_deduction;

            IF v_sender_balance < v_sender_required_amount THEN
                SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Sender stock balance is insufficient.';
            END IF;

            IF v_sender_member_share < v_sender_required_amount THEN
                SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Sender ownership share is insufficient.';
            END IF;

            SET NEW.geo_fixed_fee_in_base = 0.00;
            SET NEW.volume_fee_rate = 0.000000;
            SET NEW.outgoing_tax_rate = v_outgoing_tax_rate;
            SET NEW.incoming_tax_rate = v_incoming_tax_rate;
            SET NEW.total_tax_deduction = v_total_tax_deduction;
            SET NEW.total_fee_deduction = 0.00;

        ELSE
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Unsupported currency type.';
        END IF;

    ELSEIF NEW.tx_type = 'ISSUANCE' THEN

        IF NEW.sender_account_id IS NOT NULL THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Sender account must be NULL for ISSUANCE.';
        END IF;

        IF NEW.receiver_account_id IS NULL THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Receiver account is required for ISSUANCE.';
        END IF;

        SELECT COUNT(*)
        INTO v_rule_count
        FROM Accounts
        WHERE account_id = NEW.receiver_account_id;

        IF v_rule_count = 0 THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Receiver account does not exist.';
        END IF;

        SELECT user_id, owner_group_id, currency_code, country_name
        INTO v_receiver_user_id, v_receiver_group_id, v_receiver_currency_code, v_receiver_country_name
        FROM Accounts
        WHERE account_id = NEW.receiver_account_id;

        IF v_receiver_currency_code <> NEW.currency_code THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Receiver account currency does not match issuance currency.';
        END IF;

        IF v_currency_type <> 'GROUP_SHARE' THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'ISSUANCE only supports GROUP_SHARE currency.';
        END IF;

        SELECT owner_group_id
        INTO v_issuing_group_id
        FROM Owner_Groups
        WHERE stock_currency_code = NEW.currency_code
        LIMIT 1;

        IF v_issuing_group_id IS NULL THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'No group matches the issued stock currency.';
        END IF;

        IF v_receiver_group_id IS NOT NULL AND v_receiver_group_id = v_issuing_group_id THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'A group cannot issue stock to itself.';
        END IF;

        SET NEW.sender_country_name = NULL;
        SET NEW.receiver_country_name = v_receiver_country_name;
        SET NEW.geo_fixed_fee_in_base = 0.00;
        SET NEW.volume_fee_rate = 0.000000;
        SET NEW.outgoing_tax_rate = 0.000000;
        SET NEW.incoming_tax_rate = 0.000000;
        SET NEW.total_tax_deduction = 0.00;
        SET NEW.total_fee_deduction = 0.00;

    ELSEIF NEW.tx_type = 'BURN' THEN

        IF NEW.sender_account_id IS NULL THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Sender account is required for BURN.';
        END IF;

        IF NEW.receiver_account_id IS NOT NULL THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Receiver account must be NULL for BURN.';
        END IF;

        SELECT COUNT(*)
        INTO v_rule_count
        FROM Accounts
        WHERE account_id = NEW.sender_account_id;

        IF v_rule_count = 0 THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Sender account does not exist.';
        END IF;

        SELECT user_id, owner_group_id, currency_code, country_name, balance
        INTO v_sender_user_id, v_sender_group_id, v_sender_currency_code, v_sender_country_name, v_sender_balance
        FROM Accounts
        WHERE account_id = NEW.sender_account_id;

        IF v_sender_currency_code <> NEW.currency_code THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Sender account currency does not match burn currency.';
        END IF;

        IF v_currency_type <> 'GROUP_SHARE' THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'BURN only supports GROUP_SHARE currency.';
        END IF;

        SELECT owner_group_id, total_share
        INTO v_stock_group_id, v_group_total_share
        FROM Owner_Groups
        WHERE stock_currency_code = NEW.currency_code
        LIMIT 1;

        IF v_stock_group_id IS NULL THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'No group matches the burned stock currency.';
        END IF;

        IF v_sender_balance < NEW.amount THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Sender stock balance is insufficient.';
        END IF;

        IF v_group_total_share < NEW.amount THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Group total share is insufficient for burn.';
        END IF;

        IF v_sender_user_id IS NOT NULL THEN
            SELECT COUNT(*)
            INTO v_rule_count
            FROM Owner_Group_User_Members
            WHERE owner_group_id = v_stock_group_id
              AND user_id = v_sender_user_id;

            IF v_rule_count = 0 THEN
                SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Sender user has no ownership record for this stock.';
            END IF;

            SELECT share_count
            INTO v_sender_member_share
            FROM Owner_Group_User_Members
            WHERE owner_group_id = v_stock_group_id
              AND user_id = v_sender_user_id;
        ELSE
            SELECT COUNT(*)
            INTO v_rule_count
            FROM Owner_Group_Group_Members
            WHERE parent_group_id = v_stock_group_id
              AND member_group_id = v_sender_group_id;

            IF v_rule_count = 0 THEN
                SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Sender group has no ownership record for this stock.';
            END IF;

            SELECT share_count
            INTO v_sender_member_share
            FROM Owner_Group_Group_Members
            WHERE parent_group_id = v_stock_group_id
              AND member_group_id = v_sender_group_id;
        END IF;

        IF v_sender_member_share < NEW.amount THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Sender ownership share is insufficient for burn.';
        END IF;

        SET NEW.sender_country_name = v_sender_country_name;
        SET NEW.receiver_country_name = NULL;
        SET NEW.geo_fixed_fee_in_base = 0.00;
        SET NEW.volume_fee_rate = 0.000000;
        SET NEW.outgoing_tax_rate = 0.000000;
        SET NEW.incoming_tax_rate = 0.000000;
        SET NEW.total_tax_deduction = 0.00;
        SET NEW.total_fee_deduction = 0.00;

    ELSE
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Unsupported transaction type.';
    END IF;
END$$

CREATE TRIGGER trg_transactions_after_insert
AFTER INSERT ON Transactions
FOR EACH ROW
BEGIN
    DECLARE v_amount_in_base DECIMAL(18, 2);
    DECLARE v_sender_total_deduction DECIMAL(18, 2);

    DECLARE v_sender_user_id INT;
    DECLARE v_sender_group_id INT;
    DECLARE v_receiver_user_id INT;
    DECLARE v_receiver_group_id INT;

    DECLARE v_issuing_group_id INT;
    DECLARE v_stock_group_id INT;
    DECLARE v_currency_type_after_insert VARCHAR(30);

    SELECT currency_type
    INTO v_currency_type_after_insert
    FROM Currencies
    WHERE currency_code = NEW.currency_code;

    IF NEW.tx_type = 'TRANSFER' THEN

        SELECT user_id, owner_group_id
        INTO v_sender_user_id, v_sender_group_id
        FROM Accounts
        WHERE account_id = NEW.sender_account_id;

        SELECT user_id, owner_group_id
        INTO v_receiver_user_id, v_receiver_group_id
        FROM Accounts
        WHERE account_id = NEW.receiver_account_id;

        SET v_sender_total_deduction = NEW.amount + NEW.total_tax_deduction + NEW.total_fee_deduction;

        UPDATE Accounts
        SET balance = balance - v_sender_total_deduction
        WHERE account_id = NEW.sender_account_id;

        UPDATE Accounts
        SET balance = balance + NEW.amount
        WHERE account_id = NEW.receiver_account_id;

        IF v_currency_type_after_insert = 'NORMAL' THEN
            SET v_amount_in_base = ROUND(NEW.amount * NEW.exchange_rate_to_base_at_tx, 2);

            IF v_sender_user_id IS NOT NULL THEN
                UPDATE Users
                SET total_transaction_volume_in_base = total_transaction_volume_in_base + v_amount_in_base
                WHERE user_id = v_sender_user_id;
            ELSE
                UPDATE Owner_Groups
                SET total_transaction_volume_in_base = total_transaction_volume_in_base + v_amount_in_base
                WHERE owner_group_id = v_sender_group_id;
            END IF;

            IF v_receiver_user_id IS NOT NULL THEN
                UPDATE Users
                SET total_transaction_volume_in_base = total_transaction_volume_in_base + v_amount_in_base
                WHERE user_id = v_receiver_user_id;
            ELSE
                UPDATE Owner_Groups
                SET total_transaction_volume_in_base = total_transaction_volume_in_base + v_amount_in_base
                WHERE owner_group_id = v_receiver_group_id;
            END IF;

        ELSE
            SELECT owner_group_id
            INTO v_stock_group_id
            FROM Owner_Groups
            WHERE stock_currency_code = NEW.currency_code;

            IF v_sender_user_id IS NOT NULL THEN
                UPDATE Owner_Group_User_Members
                SET share_count = share_count - v_sender_total_deduction
                WHERE owner_group_id = v_stock_group_id
                  AND user_id = v_sender_user_id;

                DELETE FROM Owner_Group_User_Members
                WHERE owner_group_id = v_stock_group_id
                  AND user_id = v_sender_user_id
                  AND share_count = 0;
            ELSE
                UPDATE Owner_Group_Group_Members
                SET share_count = share_count - v_sender_total_deduction
                WHERE parent_group_id = v_stock_group_id
                  AND member_group_id = v_sender_group_id;

                DELETE FROM Owner_Group_Group_Members
                WHERE parent_group_id = v_stock_group_id
                  AND member_group_id = v_sender_group_id
                  AND share_count = 0;
            END IF;

            IF v_receiver_user_id IS NOT NULL THEN
                INSERT INTO Owner_Group_User_Members (
                    owner_group_id,
                    user_id,
                    share_count
                )
                VALUES (
                    v_stock_group_id,
                    v_receiver_user_id,
                    NEW.amount
                )
                ON DUPLICATE KEY UPDATE
                    share_count = share_count + VALUES(share_count);
            ELSE
                INSERT INTO Owner_Group_Group_Members (
                    parent_group_id,
                    member_group_id,
                    share_count
                )
                VALUES (
                    v_stock_group_id,
                    v_receiver_group_id,
                    NEW.amount
                )
                ON DUPLICATE KEY UPDATE
                    share_count = share_count + VALUES(share_count);
            END IF;

            IF NEW.total_tax_deduction > 0 THEN
                UPDATE Owner_Groups
                SET total_share = total_share - NEW.total_tax_deduction
                WHERE owner_group_id = v_stock_group_id;
            END IF;
        END IF;

    ELSEIF NEW.tx_type = 'ISSUANCE' THEN

        UPDATE Accounts
        SET balance = balance + NEW.amount
        WHERE account_id = NEW.receiver_account_id;

        SELECT owner_group_id
        INTO v_issuing_group_id
        FROM Owner_Groups
        WHERE stock_currency_code = NEW.currency_code;

        UPDATE Owner_Groups
        SET total_share = total_share + NEW.amount
        WHERE owner_group_id = v_issuing_group_id;

        SELECT user_id, owner_group_id
        INTO v_receiver_user_id, v_receiver_group_id
        FROM Accounts
        WHERE account_id = NEW.receiver_account_id;

        IF v_receiver_user_id IS NOT NULL THEN
            INSERT INTO Owner_Group_User_Members (
                owner_group_id,
                user_id,
                share_count
            )
            VALUES (
                v_issuing_group_id,
                v_receiver_user_id,
                NEW.amount
            )
            ON DUPLICATE KEY UPDATE
                share_count = share_count + VALUES(share_count);
        ELSE
            INSERT INTO Owner_Group_Group_Members (
                parent_group_id,
                member_group_id,
                share_count
            )
            VALUES (
                v_issuing_group_id,
                v_receiver_group_id,
                NEW.amount
            )
            ON DUPLICATE KEY UPDATE
                share_count = share_count + VALUES(share_count);
        END IF;

    ELSEIF NEW.tx_type = 'BURN' THEN

        UPDATE Accounts
        SET balance = balance - NEW.amount
        WHERE account_id = NEW.sender_account_id;

        SELECT owner_group_id
        INTO v_stock_group_id
        FROM Owner_Groups
        WHERE stock_currency_code = NEW.currency_code;

        UPDATE Owner_Groups
        SET total_share = total_share - NEW.amount
        WHERE owner_group_id = v_stock_group_id;

        SELECT user_id, owner_group_id
        INTO v_sender_user_id, v_sender_group_id
        FROM Accounts
        WHERE account_id = NEW.sender_account_id;

        IF v_sender_user_id IS NOT NULL THEN
            UPDATE Owner_Group_User_Members
            SET share_count = share_count - NEW.amount
            WHERE owner_group_id = v_stock_group_id
              AND user_id = v_sender_user_id;

            DELETE FROM Owner_Group_User_Members
            WHERE owner_group_id = v_stock_group_id
              AND user_id = v_sender_user_id
              AND share_count = 0;
        ELSE
            UPDATE Owner_Group_Group_Members
            SET share_count = share_count - NEW.amount
            WHERE parent_group_id = v_stock_group_id
              AND member_group_id = v_sender_group_id;

            DELETE FROM Owner_Group_Group_Members
            WHERE parent_group_id = v_stock_group_id
              AND member_group_id = v_sender_group_id
              AND share_count = 0;
        END IF;

    END IF;
END$$

DELIMITER ;

USE milestone3_db;

DROP PROCEDURE IF EXISTS sp_create_group;

DELIMITER $$

CREATE PROCEDURE sp_create_group(
    IN p_group_name VARCHAR(100),
    IN p_representative_user_id INT
)
BEGIN
    DECLARE v_group_id INT;
    DECLARE v_existing_group_id INT DEFAULT NULL;
    DECLARE v_existing_user_id INT DEFAULT NULL;
    DECLARE v_stock_currency_code VARCHAR(20);
    DECLARE v_stock_currency_name VARCHAR(100);

    SELECT user_id
    INTO v_existing_user_id
    FROM Users
    WHERE user_id = p_representative_user_id
    LIMIT 1;

    IF v_existing_user_id IS NULL THEN
        SELECT NULL AS result_group_id, 'REPRESENTATIVE_USER_NOT_FOUND' AS result_status;
    ELSE
        SELECT owner_group_id
        INTO v_existing_group_id
        FROM Owner_Groups
        WHERE group_name = p_group_name
        LIMIT 1;

        IF v_existing_group_id IS NOT NULL THEN
            SELECT v_existing_group_id AS result_group_id, 'GROUP_ALREADY_EXISTS' AS result_status;
        ELSE
            SELECT COALESCE(MAX(owner_group_id), 0) + 1
            INTO v_group_id
            FROM Owner_Groups;

            SET v_stock_currency_code = CONCAT('G', v_group_id);
            SET v_stock_currency_name = CONCAT(p_group_name, ' Share');

            INSERT INTO Currencies (
                currency_code,
                currency_name,
                exchange_rate_to_base,
                currency_type
            )
            VALUES (
                v_stock_currency_code,
                v_stock_currency_name,
                0.00,
                'GROUP_SHARE'
            );

            INSERT INTO Owner_Groups (
                owner_group_id,
                group_name,
                stock_currency_code,
                representative_user_id,
                total_share,
                total_transaction_volume_in_base
            )
            VALUES (
                v_group_id,
                p_group_name,
                v_stock_currency_code,
                p_representative_user_id,
                0,
                0.00
            );

            SELECT v_group_id AS result_group_id, 'GROUP_CREATED' AS result_status;
        END IF;
    END IF;
END$$

DELIMITER ;
